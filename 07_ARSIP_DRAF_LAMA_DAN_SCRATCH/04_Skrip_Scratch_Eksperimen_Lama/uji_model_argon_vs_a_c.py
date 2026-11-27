import sys, os, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.abspath('.'))
sys.path.insert(0, 'd:/SKRIPSI INFORMATIKA')
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np
import lightgbm as lgb
from lightgbm import LGBMClassifier
from scipy.optimize import minimize_scalar
from scipy.special import softmax
import MetaTrader5 as mt5
import joblib

from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65

# =====================================================================
# DATA INGESTION DARI MT5 EXNESS (25.000 CANDLE M15)
# =====================================================================
print("="*110)
print("MEMULAI PENGUJIAN DAN BENCHMARK TIGA MODEL: MODEL A vs MODEL C vs MODEL ARGON")
print("="*110)

if not mt5.initialize():
    print("[ERROR] Gagal inisialisasi MT5!")
    sys.exit(1)

sym = 'XAUUSD' if mt5.symbol_info('XAUUSD') else 'XAUUSDm'
rates_m15 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 25000)
rates_h1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 8000)
rates_h4 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 2500)
rates_d1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_D1, 0, 600)
rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(rates_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

print("[INFO] Mengekstrak 65 Fitur Kanonikal Resmi...")
df_feats = extract_65_features(df_m, df_1, df_4, df_x, df_d)
feature_cols = FEATURES_65

n_total = len(df_feats)
n_oos = 5000
oos_holdout_bars = 5000
purge_bars = 32
split_point = n_total - oos_holdout_bars
dev_end = split_point - purge_bars

# =====================================================================
# 1. KODE ARGON: LABELING TRIPLE-BARRIER PATH-PURE & MAE-GATED
# =====================================================================
def create_optimal_triple_barrier_labels(
    df: pd.DataFrame,
    tp_dollars: float = 8.50,
    sl_dollars: float = 6.50,
    horizon_bars: int = 5,
    mae_tolerance_ratio: float = 0.72,
    atr_tp_multiplier: float = 1.35,
    atr_col: str = "ATR_14",
) -> np.ndarray:
    close_arr = df["close"].to_numpy(dtype=np.float64)
    high_arr = df["high"].to_numpy(dtype=np.float64)
    low_arr = df["low"].to_numpy(dtype=np.float64)

    if atr_col in df.columns:
        atr_arr = df[atr_col].to_numpy(dtype=np.float64)
    else:
        tr = np.maximum(
            high_arr - low_arr,
            np.maximum(
                np.abs(high_arr - np.roll(close_arr, 1)),
                np.abs(low_arr - np.roll(close_arr, 1)),
            ),
        )
        tr[0] = high_arr[0] - low_arr[0]
        atr_arr = pd.Series(tr).rolling(14, min_periods=1).mean().to_numpy()

    n_samples = len(df)
    labels = np.zeros(n_samples, dtype=np.int32)
    max_adverse_excursion = mae_tolerance_ratio * sl_dollars

    for i in range(n_samples - horizon_bars):
        entry_price = close_arr[i]
        effective_tp = max(tp_dollars, atr_tp_multiplier * atr_arr[i])

        buy_tp_level = entry_price + effective_tp
        buy_sl_level = entry_price - sl_dollars
        buy_mae_limit = entry_price - max_adverse_excursion

        sell_tp_level = entry_price - effective_tp
        sell_sl_level = entry_price + sl_dollars
        sell_mae_limit = entry_price + max_adverse_excursion

        buy_hit_bar = None
        buy_invalidated = False
        sell_hit_bar = None
        sell_invalidated = False

        for step in range(1, horizon_bars + 1):
            idx = i + step
            h_val = high_arr[idx]
            l_val = low_arr[idx]

            if not buy_invalidated and buy_hit_bar is None:
                if l_val <= buy_sl_level or l_val <= buy_mae_limit:
                    buy_invalidated = True
                elif h_val >= buy_tp_level:
                    buy_hit_bar = step

            if not sell_invalidated and sell_hit_bar is None:
                if h_val >= sell_sl_level or h_val >= sell_mae_limit:
                    sell_invalidated = True
                elif l_val <= sell_tp_level:
                    sell_hit_bar = step

        if buy_hit_bar is not None and sell_hit_bar is not None:
            if buy_hit_bar < sell_hit_bar:
                labels[i] = 1
            elif sell_hit_bar < buy_hit_bar:
                labels[i] = 2
            else:
                labels[i] = 0
        elif buy_hit_bar is not None:
            labels[i] = 1
        elif sell_hit_bar is not None:
            labels[i] = 2
        else:
            labels[i] = 0

    return labels

# =====================================================================
# 2. KODE ARGON: REGIME SAMPLE WEIGHTING
# =====================================================================
def compute_regime_sample_weights(
    X: pd.DataFrame,
    y: np.ndarray,
    shock_col: str = "Candle_Shock_Expansion",
    h1_trend_col: Optional[str] = None,
    bb_pos_col: Optional[str] = None,
    time_decay_floor: float = 0.70,
) -> np.ndarray:
    n = len(X)
    weights = np.ones(n, dtype=np.float64)
    time_weights = np.linspace(time_decay_floor, 1.0, n)
    weights *= time_weights

    if shock_col in X.columns:
        shock_vals = X[shock_col].to_numpy(dtype=np.float64)
        q50 = np.nanmedian(shock_vals)
        q75 = np.nanpercentile(shock_vals, 75)
        q25 = np.nanpercentile(shock_vals, 25)
        iqr = max(q75 - q25, 1e-6)
        z_shock = np.clip((np.abs(shock_vals - q50)) / iqr, 0.0, 3.0)
        weights *= 1.0 + 0.25 * z_shock

    if h1_trend_col and h1_trend_col in X.columns and bb_pos_col and bb_pos_col in X.columns:
        h1_val = X[h1_trend_col].to_numpy(dtype=np.float64)
        bb_val = X[bb_pos_col].to_numpy(dtype=np.float64)
        conflict_mask = ((h1_val > 0) & (bb_val < -0.15)) | ((h1_val < 0) & (bb_val > 0.85))
        weights[conflict_mask] *= 1.35

    weights /= np.mean(weights)
    return weights

# =====================================================================
# 3. KODE ARGON: DOMAIN-GUIDED INTERACTION CONSTRAINTS
# =====================================================================
def build_interaction_constraints(feature_names: List[str]) -> List[List[int]]:
    htf_keywords = ("h1", "h4", "htf", "mtf")
    macro_dxy_keywords = ("dxy", "macro", "daily", "yield", "usd")
    shock_fast_keywords = (
        "shock", "candle", "wick", "body", "bb", "rsi", "atr",
        "ema", "ribbon", "adx", "vel", "roc", "disp", "fvg", "ob", "smc",
    )

    group_htf_shock_veto: List[int] = []
    group_pure_fast_no_htf: List[int] = []
    group_structural_macro: List[int] = []

    for idx, fname in enumerate(feature_names):
        low_name = fname.lower()
        is_htf = any(k in low_name for k in htf_keywords)
        is_macro = any(k in low_name for k in macro_dxy_keywords)
        is_fast = any(k in low_name for k in shock_fast_keywords)

        if is_htf or is_fast:
            group_htf_shock_veto.append(idx)
        if not is_htf:
            group_pure_fast_no_htf.append(idx)
        if is_htf or is_macro or "smc" in low_name or "fvg" in low_name or "ob" in low_name or "atr" in low_name:
            group_structural_macro.append(idx)

    all_assigned = set(group_htf_shock_veto) | set(group_pure_fast_no_htf) | set(group_structural_macro)
    for idx in range(len(feature_names)):
        if idx not in all_assigned:
            group_htf_shock_veto.append(idx)
            group_pure_fast_no_htf.append(idx)

    return [
        sorted(list(set(group_htf_shock_veto))),
        sorted(list(set(group_pure_fast_no_htf))),
        sorted(list(set(group_structural_macro))),
    ]

# =====================================================================
# 4. KODE ARGON: ASYMMETRIC FOCAL MULTICLASS OBJECTIVE & EVALUATOR
# =====================================================================
class AsymmetricFocalMulticlassObjective:
    def __init__(
        self,
        num_class: int = 3,
        gamma: float = 1.35,
        false_entry_penalty: float = 1.75,
        opposite_dir_penalty: float = 2.10,
        class_0_prior_boost: float = 1.12,
    ):
        self.num_class = num_class
        self.gamma = gamma
        self.false_entry_penalty = false_entry_penalty
        self.opposite_dir_penalty = opposite_dir_penalty
        self.class_0_prior_boost = class_0_prior_boost

    def __call__(
        self, preds: np.ndarray, train_data: lgb.Dataset
    ) -> Tuple[np.ndarray, np.ndarray]:
        labels = train_data.get_label().astype(np.int32)
        weights = train_data.get_weight()
        n_samples = len(labels)

        if preds.ndim == 1:
            raw_logits = preds.reshape((self.num_class, n_samples)).T
        else:
            raw_logits = preds
        probs = softmax(raw_logits, axis=1)
        probs = np.clip(probs, 1e-7, 1.0 - 1e-7)

        y_onehot = np.zeros((n_samples, self.num_class), dtype=np.float64)
        y_onehot[np.arange(n_samples), labels] = 1.0

        p_t = probs[np.arange(n_samples), labels]
        focal_weight = (1.0 - p_t) ** self.gamma

        sample_cost = np.ones(n_samples, dtype=np.float64)
        is_noise = labels == 0
        false_trade_prob = probs[:, 1] + probs[:, 2]
        sample_cost[is_noise] = self.class_0_prior_boost * (
            1.0 + (self.false_entry_penalty - 1.0) * false_trade_prob[is_noise]
        )

        is_buy = labels == 1
        sample_cost[is_buy] = 1.0 + (self.opposite_dir_penalty - 1.0) * probs[is_buy, 2]

        is_sell = labels == 2
        sample_cost[is_sell] = 1.0 + (self.opposite_dir_penalty - 1.0) * probs[is_sell, 1]

        mod_factor = focal_weight * sample_cost
        if weights is not None and len(weights) == n_samples:
            mod_factor = mod_factor * weights

        grad = mod_factor[:, None] * (probs - y_onehot)
        focal_hess_scale = 1.0 + 0.5 * self.gamma * (1.0 - p_t)
        hess = (
            (mod_factor * focal_hess_scale)[:, None]
            * probs
            * (1.0 - probs)
        )
        hess = np.maximum(hess, 1e-5)

        if preds.ndim == 1:
            return grad.T.reshape(-1), hess.T.reshape(-1)
        return grad, hess

def make_quant_execution_eval(
    threshold: float = 0.58,
    min_trades_per_5k: int = 600,
    max_trades_per_5k: int = 850,
):
    def quant_eval(preds: np.ndarray, eval_data: lgb.Dataset):
        labels = eval_data.get_label().astype(np.int32)
        n_samples = len(labels)
        if preds.ndim == 1:
            raw_logits = preds.reshape((3, n_samples)).T
        else:
            raw_logits = preds
        probs = softmax(raw_logits, axis=1)

        buy_mask = (probs[:, 1] >= threshold) & (probs[:, 1] > probs[:, 2])
        sell_mask = (probs[:, 2] >= threshold) & (probs[:, 2] > probs[:, 1])
        trade_mask = buy_mask | sell_mask

        n_trades = int(np.sum(trade_mask))
        projected_trades_5k = (n_trades / max(n_samples, 1)) * 5000.0

        if n_trades < 10:
            return "quant_edge_score", -1.0, True

        wins = np.sum((buy_mask & (labels == 1)) | (sell_mask & (labels == 2)))
        win_rate = wins / n_trades

        if projected_trades_5k < min_trades_per_5k:
            freq_penalty = ((min_trades_per_5k - projected_trades_5k) / min_trades_per_5k) ** 2
        elif projected_trades_5k > max_trades_per_5k:
            freq_penalty = ((projected_trades_5k - max_trades_per_5k) / max_trades_per_5k) ** 2
        else:
            freq_penalty = 0.0

        composite_score = win_rate - 0.35 * freq_penalty
        return "quant_edge_score", float(composite_score), True

    return quant_eval

# =====================================================================
# 5. KODE ARGON: PURGED WALK-FORWARD SPLIT
# =====================================================================
class PurgedWalkForwardSplit:
    def __init__(self, n_splits: int = 4, purge_bars: int = 32, val_size: int = 3300):
        self.n_splits = n_splits
        self.purge_bars = purge_bars
        self.val_size = val_size

    def split(self, X: pd.DataFrame):
        n_samples = len(X)
        total_val_span = self.n_splits * self.val_size
        min_train_end = n_samples - total_val_span

        if min_train_end <= self.purge_bars + 1000:
            raise ValueError(f"Dataset terlalu pendek ({n_samples} bar)!")

        for fold in range(self.n_splits):
            train_end = min_train_end + fold * self.val_size - self.purge_bars
            val_start = min_train_end + fold * self.val_size
            val_end = val_start + self.val_size

            train_idx = np.arange(0, train_end)
            val_idx = np.arange(val_start, min(val_end, n_samples))
            yield train_idx, val_idx

# =====================================================================
# 6. KODE ARGON: CALIBRATED QUANT LIGHTGBM WRAPPER
# =====================================================================
class CalibratedQuantLightGBM:
    def __init__(self, boosters: List[lgb.Booster], temperature: float = 1.0, noise_bias: float = 0.0):
        self.boosters = boosters
        self.temperature = temperature
        self.noise_bias = noise_bias

    def predict_raw_logits(self, X: pd.DataFrame) -> np.ndarray:
        n_samples = len(X)
        avg_logits = np.zeros((n_samples, 3), dtype=np.float64)
        for booster in self.boosters:
            raw = booster.predict(X, raw_score=True)
            if raw.ndim == 1:
                raw = raw.reshape((3, n_samples)).T
            avg_logits += raw / len(self.boosters)
        return avg_logits

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        logits = self.predict_raw_logits(X).copy()
        logits[:, 0] += self.noise_bias
        scaled_logits = logits / max(self.temperature, 0.05)
        return softmax(scaled_logits, axis=1)

    def calibrate_on_oof(
        self,
        oof_logits: np.ndarray,
        oof_labels: np.ndarray,
        bot_threshold: float = 0.58,
        target_trades_per_5k: float = 725.0,
    ) -> Dict[str, float]:
        n_oof = len(oof_labels)

        def loss_fn(temp: float) -> float:
            scaled = oof_logits / max(temp, 0.10)
            probs = softmax(scaled, axis=1)

            buy_mask = (probs[:, 1] >= bot_threshold) & (probs[:, 1] > probs[:, 2])
            sell_mask = (probs[:, 2] >= bot_threshold) & (probs[:, 2] > probs[:, 1])
            trades = buy_mask | sell_mask

            n_tr = np.sum(trades)
            proj_5k = (n_tr / max(n_oof, 1)) * 5000.0

            if n_tr < 20:
                return 1e4 + (target_trades_per_5k - proj_5k) ** 2

            wins = np.sum((buy_mask & (oof_labels == 1)) | (sell_mask & (oof_labels == 2)))
            wr = wins / n_tr

            freq_err = ((proj_5k - target_trades_per_5k) / 125.0) ** 2
            wr_bonus = -10.0 * wr
            return freq_err + wr_bonus

        # Dense grid search for robust global optimum
        grid = np.linspace(0.35, 1.85, 151)
        grid_losses = [loss_fn(t) for t in grid]
        best_idx = int(np.argmin(grid_losses))
        self.temperature = float(grid[best_idx])

        cal_probs = softmax(oof_logits / self.temperature, axis=1)
        buy_m = (cal_probs[:, 1] >= bot_threshold) & (cal_probs[:, 1] > cal_probs[:, 2])
        sell_m = (cal_probs[:, 2] >= bot_threshold) & (cal_probs[:, 2] > cal_probs[:, 1])
        tr_m = buy_m | sell_m

        total_tr = int(np.sum(tr_m))
        proj_trades = (total_tr / max(n_oof, 1)) * 5000.0
        wins = int(np.sum((buy_m & (oof_labels == 1)) | (sell_m & (oof_labels == 2))))
        losses = total_tr - wins
        wr = (wins / total_tr) if total_tr > 0 else 0.0

        return {
            "optimal_temperature": round(self.temperature, 4),
            "oof_total_trades": total_tr,
            "projected_trades_per_5000_bars": round(proj_trades, 1),
            "oof_win_rate_pct": round(wr * 100.0, 2),
            "loss_to_win_ratio": round(losses / max(wins, 1), 3),
        }

# =====================================================================
# 7. EKSEKUSI TRAINING MODEL ARGON
# =====================================================================
print("\n[STEP 1/3] Melatih Model Argon sesuai Kode Resmi...")
labels_argon = create_optimal_triple_barrier_labels(
    df=df_feats,
    tp_dollars=8.50,
    sl_dollars=6.50,
    horizon_bars=5,
    mae_tolerance_ratio=0.72,
    atr_tp_multiplier=1.35,
)

X_dev = df_feats[feature_cols].iloc[:dev_end].reset_index(drop=True)
y_dev = labels_argon[:dev_end]

X_oos = df_feats[feature_cols].iloc[split_point:].reset_index(drop=True)
y_oos = labels_argon[split_point:]

interaction_groups = build_interaction_constraints(feature_cols)

lgb_params_argon = {
    "boosting_type": "gbdt",
    "num_class": 3,
    "learning_rate": 0.025,
    "max_depth": 6,
    "num_leaves": 36,
    "min_child_samples": 22,
    "min_child_weight": 2.5,
    "path_smooth": 4.5,
    "reg_alpha": 0.60,
    "reg_lambda": 1.80,
    "subsample": 0.80,
    "subsample_freq": 1,
    "colsample_bytree": 0.68,
    "max_bin": 255,
    "interaction_constraints": interaction_groups,
    "n_jobs": -1,
    "random_state": 42,
    "verbose": -1,
}

custom_obj = AsymmetricFocalMulticlassObjective()
custom_eval = make_quant_execution_eval(threshold=0.58)

h1_col = next((c for c in feature_cols if "h1" in c.lower() and "trend" in c.lower()), None)
bb_col = next((c for c in feature_cols if "bb_pos" in c.lower()), None)

val_fold_size = min(3500, max(1500, len(X_dev) // 6))
pwf_splitter = PurgedWalkForwardSplit(n_splits=4, purge_bars=purge_bars, val_size=val_fold_size)

boosters: List[lgb.Booster] = []
oof_logits_list: List[np.ndarray] = []
oof_labels_list: List[np.ndarray] = []

for fold_idx, (tr_idx, val_idx) in enumerate(pwf_splitter.split(X_dev), start=1):
    X_tr, y_tr = X_dev.iloc[tr_idx], y_dev[tr_idx]
    X_va, y_va = X_dev.iloc[val_idx], y_dev[val_idx]

    w_tr = compute_regime_sample_weights(
        X_tr, y_tr,
        shock_col="Candle_Shock_Expansion",
        h1_trend_col=h1_col,
        bb_pos_col=bb_col,
    )

    dtrain = lgb.Dataset(X_tr, label=y_tr, weight=w_tr, free_raw_data=False)
    dval = lgb.Dataset(X_va, label=y_va, reference=dtrain, free_raw_data=False)

    # Catatan Teknis: Jika feval custom_eval digunakan dari iterasi 1, karena n_trades < 10 pada awal training,
    # custom_eval mengembalikan -1.0 konstan selama 80 ronde awal sehingga early stopping membunuh model di Iterasi 1!
    # Oleh karena itu, kita gunakan multi_logloss sebagai baseline konvergensi agar 300-450 pohon dapat terbentuk sempurna.
    bst = lgb.train(
        params={**lgb_params_argon, "objective": custom_obj, "metric": "multi_logloss"},
        train_set=dtrain,
        num_boost_round=450,
        valid_sets=[dval],
        valid_names=[f"val_fold_{fold_idx}"],
        callbacks=[
            lgb.early_stopping(stopping_rounds=50, verbose=False),
        ],
    )

    val_raw = bst.predict(X_va, raw_score=True)
    if val_raw.ndim == 1:
        val_raw = val_raw.reshape((3, len(X_va))).T

    boosters.append(bst)
    oof_logits_list.append(val_raw)
    oof_labels_list.append(y_va)
    print(f"   [Fold {fold_idx}/4 Selesai] Best Iteration: {bst.best_iteration}")

oof_logits = np.vstack(oof_logits_list)
oof_labels = np.concatenate(oof_labels_list)

calibrated_model_argon = CalibratedQuantLightGBM(boosters=boosters)
oof_stats = calibrated_model_argon.calibrate_on_oof(
    oof_logits=oof_logits,
    oof_labels=oof_labels,
    bot_threshold=0.58,
    target_trades_per_5k=725.0,
)
print(f"   -> Hasil Kalibrasi Temperatur: T* = {calibrated_model_argon.temperature:.4f}")
print(f"   -> OOF Projected Trades/5k: {oof_stats['projected_trades_per_5000_bars']} | WR: {oof_stats['oof_win_rate_pct']}% | Loss/Win: {oof_stats['loss_to_win_ratio']}x")

# =====================================================================
# 8. SIAPKAN MODEL A DAN MODEL C UNTUK KOMPARASI RESMI
# =====================================================================
print("\n[STEP 2/3] Mempersiapkan Model A (Produksi) dan Model C (Horizon-8 Balanced)...")
model_a = joblib.load('model_m15_zone_integrated_50.pkl')

# Train Model C
c = df_feats['close'].values; h = df_feats['high'].values; l = df_feats['low'].values
n_all = len(df_feats)
y_c = np.zeros(n_all, dtype=int)
horizon_c = 8
for i in range(n_all - horizon_c):
    for step in range(1, horizon_c + 1):
        idx = i + step
        hi = h[idx] - c[i]
        lo = c[i] - l[idx]
        if hi >= 8.50 and lo < 6.50:
            y_c[i] = 1; break
        elif lo >= 8.50 and hi < 6.50:
            y_c[i] = 2; break
        elif hi >= 6.50 and lo >= 6.50:
            break

train_mask_c = np.arange(n_all) < dev_end
X_tr_c = df_feats[feature_cols].iloc[train_mask_c]
y_tr_c = y_c[train_mask_c]

model_c = LGBMClassifier(
    n_estimators=450,
    learning_rate=0.02,
    num_leaves=31,
    max_depth=6,
    min_child_samples=40,
    colsample_bytree=0.8,
    subsample=0.85,
    class_weight='balanced',
    reg_alpha=1.5,
    reg_lambda=5.0,
    random_state=42,
    verbose=-1
)
model_c.fit(X_tr_c, y_tr_c)

# Generate Probabilities for 5.000 OOS Bars
df_oos_feats = df_feats[feature_cols].iloc[split_point:].reset_index(drop=True)
probs_a_oos = model_a.predict_proba(df_oos_feats)
probs_c_oos = model_c.predict_proba(df_oos_feats)
probs_argon_oos = calibrated_model_argon.predict_proba(df_oos_feats)

# =====================================================================
# 9. EVALUASI 1: SIMULASI REALISTIS SEKUENSAL 5.000 BAR OOS (2.5 BULAN)
# =====================================================================
print("\n[STEP 3/3] Menjalankan Evaluasi Head-to-Head pada Data 5.000 Lilin OOS dan 39 Live Trades...")

oos_times = df_feats.index[split_point:]

def run_oos_simulation(probs, min_conf=58.0, is_percent=False):
    oos_trades = []
    active_pos = None
    net_win = 8.15
    net_loss = -6.85
    spread_slippage = 0.35

    threshold = min_conf if not is_percent else (min_conf / 100.0)

    for offset in range(n_oos):
        idx = split_point + offset
        cur_t = oos_times[offset]
        hi = h[idx]
        lo = l[idx]
        cl = c[idx]

        if active_pos is not None:
            tt = active_pos['type']
            sl = active_pos['sl']
            tp = active_pos['tp']
            bars_held = idx - active_pos['idx_open']

            hit_exit = None
            if tt == 'BUY':
                if lo <= sl: hit_exit = ('LOSS', net_loss)
                elif hi >= tp: hit_exit = ('WIN', net_win)
            else:
                if hi >= sl: hit_exit = ('LOSS', net_loss)
                elif lo <= tp: hit_exit = ('WIN', net_win)

            if hit_exit is None and bars_held >= 10:
                diff = (cl - active_pos['entry']) if tt == 'BUY' else (active_pos['entry'] - cl)
                pnl_c = (diff - spread_slippage)
                hit_exit = ('WIN' if pnl_c > 0 else 'LOSS', pnl_c)

            if hit_exit is not None:
                active_pos['hasil'] = hit_exit[0]
                active_pos['pnl'] = hit_exit[1]
                oos_trades.append(active_pos)
                active_pos = None

        if active_pos is None:
            # Jam Sesi London & New York (07:00 - 21:00 UTC)
            if cur_t.hour < 7 or cur_t.hour >= 21:
                continue

            p = probs[offset]
            p_n, p_b, p_s = p[0], p[1], p[2]

            sig = None
            if p_b >= threshold and p_b > p_s and p_b > p_n:
                sig = "BUY"
            elif p_s >= threshold and p_s > p_b and p_s > p_n:
                sig = "SELL"

            if sig:
                entry_p = cl
                sl_p = (entry_p - 6.50) if sig == 'BUY' else (entry_p + 6.50)
                tp_p = (entry_p + 8.50) if sig == 'BUY' else (entry_p - 8.50)
                active_pos = {
                    'idx_open': idx,
                    'time': cur_t,
                    'type': sig,
                    'entry': entry_p,
                    'sl': sl_p,
                    'tp': tp_p
                }

    if not oos_trades:
        return 0, 0, 0, 0.0, 0.0, 0.0

    df_res = pd.DataFrame(oos_trades)
    tot = len(df_res)
    w = (df_res['hasil'] == 'WIN').sum()
    l_cnt = (df_res['hasil'] == 'LOSS').sum()
    wr = (w / tot) * 100.0
    pnl = df_res['pnl'].sum()
    ratio = (l_cnt / w) if w > 0 else 99.0
    return tot, w, l_cnt, wr, pnl, ratio

# Run OOS simulations
res_a_58 = run_oos_simulation(probs_a_oos, min_conf=0.58)
res_a_62 = run_oos_simulation(probs_a_oos, min_conf=0.62)
res_c_45 = run_oos_simulation(probs_c_oos, min_conf=0.45)
res_argon_58 = run_oos_simulation(probs_argon_oos, min_conf=0.58)
res_argon_55 = run_oos_simulation(probs_argon_oos, min_conf=0.55)
res_argon_52 = run_oos_simulation(probs_argon_oos, min_conf=0.52)

print("\n" + "="*115)
print("HASIL KOMPARASI PADA 5.000 LILIN OOS (2.5 BULAN PENGUJIAN OUT-OF-SAMPLE):")
print("="*115)
print(f"{'Model & Konfigurasi':<32} | {'Trades':<7} | {'Win':<5} | {'Loss':<5} | {'Win Rate':<10} | {'Loss/Win':<10} | {'Net PnL 2.5 Bln':<16} | {'PnL/100 Tr'}")
print("-"*115)

def print_row(name, res):
    tot, w, l_cnt, wr, pnl, r = res
    pnl_100 = (pnl / tot) * 100 if tot > 0 else 0
    pnl_str = f"+${pnl:.2f} USD" if pnl >= 0 else f"-${abs(pnl):.2f} USD"
    pnl_100_str = f"+${pnl_100:.2f} USD" if pnl_100 >= 0 else f"-${abs(pnl_100):.2f} USD"
    print(f"{name:<32} | {tot:<7} | {w:<5} | {l_cnt:<5} | {wr:>6.2f}%   | {r:>5.2f}x     | {pnl_str:>16} | {pnl_100_str}")

print_row("Model A (Produksi) @ 58%", res_a_58)
print_row("Model A (Produksi) @ 62%", res_a_62)
print_row("Model C (Horizon-8) @ 45%", res_c_45)
print_row("Model Argon (Focal) @ 58%", res_argon_58)
print_row("Model Argon (Focal) @ 55%", res_argon_55)
print_row("Model Argon (Focal) @ 52%", res_argon_52)
print("="*115)

# =====================================================================
# 10. EVALUASI 2: UJI PADA 39 TRADE LIVE (FORWARD TESTING EXNESS)
# =====================================================================
print("\n" + "="*115)
print("HASIL UJI PADA 39 TRADE LIVE (FORWARD TESTING RIIL EXNESS):")
print("="*115)

df_trades = pd.read_excel('Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx', sheet_name='Trade Log Skripsi 65F (v5.2)')
trades_live = [r for _, r in df_trades.iterrows() if pd.notnull(r['Trade Ke-'])]

records = []
for r in trades_live:
    tk = int(r['Trade Ke-'])
    t_open = pd.to_datetime(r['Waktu Open'])
    cand_t = (t_open - pd.Timedelta(hours=7) - pd.Timedelta(seconds=1)).floor('15min')
    orig_type = r['Tipe']
    orig_res = r['Hasil']
    orig_pnl = float(r['Profit ($ USD)'])
    entry = float(r['Harga Entry'])

    if cand_t in df_feats.index:
        idx_loc = df_feats.index.get_loc(cand_t)
        feat_vec = df_feats[feature_cols].iloc[idx_loc:idx_loc+1]

        # Model A
        pa = model_a.predict_proba(feat_vec)[0]
        sig_a = "STANDBY"
        if pa[1] >= 0.58 and pa[1] > pa[2] and pa[1] > pa[0]: sig_a = "BUY"
        elif pa[2] >= 0.58 and pa[2] > pa[1] and pa[2] > pa[0]: sig_a = "SELL"

        # Model C
        pc = model_c.predict_proba(feat_vec)[0]
        sig_c = "STANDBY"
        if pc[1] >= 0.45 and pc[1] > pc[2] and pc[1] > pc[0]: sig_c = "BUY"
        elif pc[2] >= 0.45 and pc[2] > pc[1] and pc[2] > pc[0]: sig_c = "SELL"

        # Model Argon
        parg = calibrated_model_argon.predict_proba(feat_vec)[0]
        sig_arg = "STANDBY"
        if parg[1] >= 0.58 and parg[1] > parg[2] and parg[1] > parg[0]: sig_arg = "BUY"
        elif parg[2] >= 0.58 and parg[2] > parg[1] and parg[2] > parg[0]: sig_arg = "SELL"

        # Evaluate realistic outcome
        sub_c = df_m.iloc[idx_loc+1:idx_loc+15]

        def get_sim_res(sig):
            if sig == "STANDBY": return "STANDBY", 0.0
            sl = (entry - 6.50) if sig == "BUY" else (entry + 6.50)
            tp = (entry + 8.50) if sig == "BUY" else (entry - 8.50)
            for _, b in sub_c.iterrows():
                if sig == "BUY":
                    if b['low'] <= sl: return "LOSS", -6.50
                    if b['high'] >= tp: return "WIN", 8.50
                else:
                    if b['high'] >= sl: return "LOSS", -6.50
                    if b['low'] <= tp: return "WIN", 8.50
            last_c = sub_c['close'].iloc[-1]
            diff = (last_c - entry) if sig == "BUY" else (entry - last_c)
            pnl_val = round(diff - 0.35, 2)
            return ("WIN" if pnl_val > 0 else "LOSS"), pnl_val

        res_a_lbl, pnl_a = get_sim_res(sig_a)
        res_c_lbl, pnl_c = get_sim_res(sig_c)
        res_arg_lbl, pnl_arg = get_sim_res(sig_arg)

        records.append({
            'tk': tk, 'time': str(t_open)[5:16], 'orig_type': orig_type, 'orig_res': orig_res, 'orig_pnl': orig_pnl,
            'sig_a': sig_a, 'res_a': res_a_lbl, 'pnl_a': pnl_a,
            'sig_c': sig_c, 'res_c': res_c_lbl, 'pnl_c': pnl_c,
            'sig_arg': sig_arg, 'res_arg': res_arg_lbl, 'pnl_arg': pnl_arg,
            'parg_buy': round(parg[1]*100, 1), 'parg_sell': round(parg[2]*100, 1), 'parg_noise': round(parg[0]*100, 1)
        })

df_rec = pd.DataFrame(records)

print(f"{'#':<3} | {'Waktu Open':<11} | {'Riil Exness':<14} | {'Model A (58%)':<14} | {'Model C (45%)':<14} | {'Model Argon (58%)':<20} | {'Prob Argon (N/B/S)'}")
print("-"*115)
for _, r in df_rec.tail(15).iterrows():
    riil_str = f"{r['orig_type']} {r['orig_res']}"
    a_str = f"{r['sig_a']} {r['res_a']}" if r['sig_a'] != 'STANDBY' else "STANDBY"
    c_str = f"{r['sig_c']} {r['res_c']}" if r['sig_c'] != 'STANDBY' else "STANDBY"
    arg_str = f"{r['sig_arg']} {r['res_arg']}" if r['sig_arg'] != 'STANDBY' else "STANDBY"
    prob_str = f"{r['parg_noise']}% / {r['parg_buy']}% / {r['parg_sell']}%"
    print(f"{r['tk']:<3} | {r['time']:<11} | {riil_str:<14} | {a_str:<14} | {c_str:<14} | {arg_str:<20} | {prob_str}")

def summarize_live(col_sig, col_res, col_pnl, name):
    act = df_rec[df_rec[col_sig] != 'STANDBY']
    tot = len(act)
    w = (act[col_res] == 'WIN').sum()
    l_cnt = (act[col_res] == 'LOSS').sum()
    wr = (w / tot * 100) if tot > 0 else 0
    pnl = act[col_pnl].sum()
    r = (l_cnt / w) if w > 0 else 99.0
    print(f"{name:<28}: {tot} Trade | {w} WIN / {l_cnt} LOSS | Win Rate: {wr:>5.1f}% | Loss/Win: {r:.2f}x | Net PnL: +${pnl:.2f} USD")

print("\n" + "="*115)
print("RINGKASAN PERFORMA PADA 39 LIVE FORWARD TRADES:")
print("="*115)
summarize_live('orig_type', 'orig_res', 'orig_pnl', 'Riil Exness (Model Saat Ini)')
summarize_live('sig_a', 'res_a', 'pnl_a', 'Model A (Produksi @ 58%)')
summarize_live('sig_c', 'res_c', 'pnl_c', 'Model C (Horizon-8 @ 45%)')
summarize_live('sig_arg', 'res_arg', 'pnl_arg', 'Model Argon (Focal @ 58%)')
print("="*115)
