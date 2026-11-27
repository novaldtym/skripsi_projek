import os, sys, datetime, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE)

import joblib
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, log_loss
import real_macro_pipeline as rmp

TP = 8.50
SL = 6.50
FRICTION = 0.35
HORIZON = 24
TEST_LEN = 5000
BUFFER = 48

PARAMS = dict(
    objective='multiclass', num_class=3,
    n_estimators=320, learning_rate=0.020,
    max_depth=4, num_leaves=15, min_child_samples=80,
    subsample=0.80, subsample_freq=1, colsample_bytree=0.70,
    reg_alpha=3.0, reg_lambda=8.0, min_split_gain=0.05,
    random_state=42, n_jobs=-1, verbose=-1
)


class Float64NumpyLGBM:
    def __init__(self, npz_path):
        d = np.load(npz_path)
        self.split_feat = d['split_feat']
        self.threshold = d['threshold'].astype(np.float64)
        self.left = d['left']
        self.right = d['right']
        self.leaf = d['leaf'].astype(np.float64)
        self.tree_starts = d['tree_starts']
        self.num_trees = len(self.tree_starts) - 1
        self.num_classes = int(d['num_classes'])

    def predict_proba(self, X):
        X = np.asarray(X, dtype=np.float64)
        if X.ndim == 1:
            X = X.reshape(1, -1)
        n = X.shape[0]
        res = np.zeros((n, self.num_classes), dtype=np.float64)
        sf = self.split_feat; th = self.threshold; lf = self.left; rt = self.right; lv = self.leaf
        ts = self.tree_starts; nc = self.num_classes; nt = self.num_trees
        for s in range(n):
            row = X[s]
            raw = np.zeros(nc, dtype=np.float64)
            for t in range(nt):
                curr = ts[t]
                while sf[curr] != -1:
                    val = row[sf[curr]]
                    if np.isnan(val) or val <= th[curr]:
                        curr = lf[curr]
                    else:
                        curr = rt[curr]
                raw[t % nc] += lv[curr]
            raw -= np.max(raw)
            ex = np.exp(raw)
            res[s] = ex / np.sum(ex)
        return res


def label_tb(df_sub, horizon=HORIZON):
    c = df_sub['close'].values; h = df_sub['high'].values; l = df_sub['low'].values
    n = len(c); y = np.zeros(n, dtype=int)
    for i in range(n - horizon):
        c0 = c[i]; b_hit = 0; b_bar = 999; s_hit = 0; s_bar = 999
        for s in range(1, horizon + 1):
            if l[i + s] <= c0 - SL: b_hit = -1; b_bar = s; break
            if h[i + s] >= c0 + TP: b_hit = 1;  b_bar = s; break
        for s in range(1, horizon + 1):
            if h[i + s] >= c0 + SL: s_hit = -1; s_bar = s; break
            if l[i + s] <= c0 - TP: s_hit = 1;  s_bar = s; break
        if b_hit == 1 and s_hit != 1: y[i] = 1
        elif s_hit == 1 and b_hit != 1: y[i] = 2
        elif b_hit == 1 and s_hit == 1:
            y[i] = 1 if b_bar < s_bar else (2 if s_bar < b_bar else 0)
    return y


def sim_pure(probs, df_eval, th_pct=54.5, friction=FRICTION):
    c = df_eval['close'].values; h = df_eval['high'].values; l = df_eval['low'].values
    hrs = df_eval.index.hour.values
    n = len(c); th = th_pct / 100.0
    in_pos = False; pt = 0; ep = 0.0
    pnls = []; eq = 500.0; eqs = [eq]
    for i in range(n):
        if in_pos:
            if pt == 1:
                if l[i] <= ep - SL:
                    pnl = -SL - friction; eq += pnl; pnls.append(pnl); in_pos = False
                elif h[i] >= ep + TP:
                    pnl = TP - friction; eq += pnl; pnls.append(pnl); in_pos = False
            else:
                if h[i] >= ep + SL:
                    pnl = -SL - friction; eq += pnl; pnls.append(pnl); in_pos = False
                elif l[i] <= ep - TP:
                    pnl = TP - friction; eq += pnl; pnls.append(pnl); in_pos = False
        if not in_pos and i < n - 1:
            p0, p1, p2 = probs[i]
            eff_th = th + (0.05 if hrs[i] in (21, 22) else 0.0)
            if p1 >= eff_th and p1 > p2 and p1 > p0:
                in_pos = True; pt = 1; ep = c[i]
            elif p2 >= eff_th and p2 > p1 and p2 > p0:
                in_pos = True; pt = 2; ep = c[i]
        eqs.append(eq)
    nt = len(pnls)
    if nt == 0:
        return dict(trades=0, win=0, loss=0, wr=0.0, pf=0.0, pnl=0.0, dd=0.0, pnls=[])
    wins = sum(1 for x in pnls if x > 0)
    gw = sum(x for x in pnls if x > 0)
    gl = abs(sum(x for x in pnls if x <= 0))
    arr = np.array(eqs)
    dd = float(np.max(np.maximum.accumulate(arr) - arr))
    return dict(trades=nt, win=wins, loss=nt - wins, wr=wins / nt * 100.0,
                pf=(gw / gl if gl > 0 else 99.0), pnl=sum(pnls), dd=dd, pnls=pnls)


def gen_synthetic_quarter(seed=101, n_candles=6000, start_price=4020.0):
    np.random.seed(seed)
    start_dt = datetime.datetime(2026, 1, 1, 0, 0)
    timestamps = [start_dt + datetime.timedelta(minutes=15 * i) for i in range(n_candles)]
    current_regime = 0
    regime_lengths = {0: (30, 80), 1: (20, 60), 2: (20, 60), 3: (6, 15)}
    remaining = np.random.randint(*regime_lengths[current_regime])
    sup = start_price - 14.0; res = start_price + 14.0
    opens, highs, lows, closes, vols = [], [], [], [], []
    cur_p = start_price
    for _ in range(n_candles):
        if remaining <= 0:
            if current_regime == 0: current_regime = np.random.choice([1, 2, 3], p=[0.42, 0.42, 0.16])
            elif current_regime in [1, 2]:
                current_regime = 0; sup = cur_p - np.random.uniform(10.0, 18.0); res = cur_p + np.random.uniform(10.0, 18.0)
            else:
                current_regime = 0; sup = cur_p - np.random.uniform(12.0, 20.0); res = cur_p + np.random.uniform(12.0, 20.0)
            remaining = np.random.randint(*regime_lengths[current_regime])
        remaining -= 1
        base_vol = np.random.uniform(2.8, 5.2)
        macro_pull = (start_price - cur_p) * 0.003
        if current_regime == 0:
            delta = ((sup + res) / 2.0 - cur_p) * 0.07 + np.random.normal(0, base_vol * 0.7) + macro_pull
            sweep = (cur_p >= res - 2.5) or (cur_p <= sup + 2.5)
        elif current_regime == 1:
            delta = np.random.uniform(1.0, 3.2) + np.random.normal(0, base_vol * 0.7) + macro_pull; sweep = False
        elif current_regime == 2:
            delta = -np.random.uniform(1.0, 3.2) + np.random.normal(0, base_vol * 0.7) + macro_pull; sweep = False
        else:
            base_vol = np.random.uniform(7.0, 14.0); delta = np.random.normal(0, base_vol); sweep = True
        c_open = cur_p; c_close = c_open + delta
        if delta >= 0:
            up_w = np.random.exponential(scale=base_vol * 0.5) + (np.random.uniform(3.0, 7.0) if sweep else 0.0)
            lo_w = np.random.exponential(scale=base_vol * 0.35)
        else:
            up_w = np.random.exponential(scale=base_vol * 0.35)
            lo_w = np.random.exponential(scale=base_vol * 0.5) + (np.random.uniform(3.0, 7.0) if sweep else 0.0)
        c_high = max(c_open, c_close) + up_w; c_low = min(c_open, c_close) - lo_w
        vol_b = np.random.uniform(400, 1500) * (np.random.uniform(1.8, 3.5) if (abs(delta) > 5.5 or sweep) else 1.0)
        opens.append(round(c_open, 2)); highs.append(round(c_high, 2))
        lows.append(round(c_low, 2)); closes.append(round(c_close, 2)); vols.append(int(vol_b))
        cur_p = c_close
    df_m15 = pd.DataFrame({'time': timestamps, 'open': opens, 'high': highs, 'low': lows, 'close': closes, 'tick_volume': vols}).set_index('time')
    xau_ret = df_m15['close'].pct_change().fillna(0)
    dxy_c = 104.5 * np.cumprod(1 + (-0.78 * xau_ret + np.random.normal(0, 0.0006, n_candles)))
    df_dxy = pd.DataFrame({'time': timestamps, 'close': dxy_c}).set_index('time')
    return df_m15, df_dxy


def gen_brownian_noise(seed=999, n_candles=5000, start_price=4000.0):
    np.random.seed(seed)
    ts = [datetime.datetime(2026, 5, 1, 0, 0) + datetime.timedelta(minutes=15 * i) for i in range(n_candles)]
    c = start_price + np.cumsum(np.random.normal(0, 3.2, n_candles))
    o = np.roll(c, 1); o[0] = start_price
    h = np.maximum(o, c) + np.abs(np.random.normal(0, 1.8, n_candles))
    l = np.minimum(o, c) - np.abs(np.random.normal(0, 1.8, n_candles))
    v = np.random.randint(300, 1600, n_candles)
    df_m = pd.DataFrame({'time': ts, 'open': o, 'high': h, 'low': l, 'close': c, 'tick_volume': v}).set_index('time')
    df_d = pd.DataFrame({'time': ts, 'close': 104.0 + np.cumsum(np.random.normal(0, 0.04, n_candles))}).set_index('time')
    return df_m, df_d


def main():
    mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
    sym = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
    n_total = 25032
    r_m15 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, n_total)
    r_h1  = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 8000)
    r_h4  = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 2500)
    mt5.symbol_select("DXY", True)
    r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_total)
    mt5.shutdown()

    def to_df(rates):
        d = pd.DataFrame(rates)
        d['time'] = pd.to_datetime(d['time'], unit='s')
        d.set_index('time', inplace=True)
        return d

    df_m15 = to_df(r_m15); df_h1 = to_df(r_h1); df_h4 = to_df(r_h4); df_dxy = to_df(r_dxy)
    df_feats = rmp.extract_real_macro_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)

    m19_pkl = joblib.load(os.path.join(BASE, "model_m15_skripsi_65f_real_macro_v19.pkl"))
    m19_npz = Float64NumpyLGBM(os.path.join(BASE, "model_m15_skripsi_65f_real_macro_v19.npz"))
    m23_pkl = joblib.load(os.path.join(BASE, "model_m15_pro_79f_quant_trader_v23.pkl"))
    m23_npz = Float64NumpyLGBM(os.path.join(BASE, "model_m15_pro_79f_quant_trader_v23.npz"))

    # =================================================================================
    # TEST 1: ADVERSARIAL LIVE-M1 TRUNCATED VS BATCH + PKL-VS-NPZ PARITY
    # =================================================================================
    print("=" * 110)
    print("TEST 1: ADVERSARIAL LIVE-VS-BATCH CAUSAL INVARIANCE & FLOAT64 NPZ PARITY")
    print("=" * 110)
    max_feat_diff = 0.0
    worst_col = ""
    np.random.seed(7)
    check_idxs = np.linspace(len(df_m15) - 4800, len(df_m15) - 10, 16, dtype=int)
    for idx in check_idxs:
        t_bar = df_m15.index[idx]
        sl_m = df_m15.iloc[idx - 1199:idx + 1]
        sl_d = df_dxy[df_dxy.index <= t_bar].iloc[-1200:]
        # ADVERSARIAL FUTURE HTF MUTATION: scramble active forming H1 & H4 candles!
        sl_h1 = df_h1[df_h1.index <= t_bar].iloc[-1000:].copy()
        if len(sl_h1) > 0:
            sl_h1.iloc[-1, sl_h1.columns.get_loc('close')] = 99999.0
            sl_h1.iloc[-1, sl_h1.columns.get_loc('high')]  = 99999.0
            sl_h1.iloc[-1, sl_h1.columns.get_loc('low')]   = 1.0
        sl_h4 = df_h4[df_h4.index <= t_bar].iloc[-800:].copy()
        if len(sl_h4) > 0:
            sl_h4.iloc[-1, sl_h4.columns.get_loc('close')] = 1.0
        live_df = rmp.extract_real_macro_features(sl_m, df_h1=sl_h1, df_h4=sl_h4, df_dxy=sl_d)
        diffs = np.abs(live_df[rmp.FEATS_REF_23].iloc[-1].values - df_feats[rmp.FEATS_REF_23].iloc[idx].values)
        ci = int(np.argmax(diffs))
        if float(diffs[ci]) > max_feat_diff:
            max_feat_diff = float(diffs[ci])
            worst_col = rmp.FEATS_REF_23[ci]
    p19_d = float(np.max(np.abs(m19_pkl.predict_proba(df_feats[rmp.FEATS_SKRIPSI_65].iloc[-TEST_LEN:].values) - m19_npz.predict_proba(df_feats[rmp.FEATS_SKRIPSI_65].iloc[-TEST_LEN:].values))))
    p23_d = float(np.max(np.abs(m23_pkl.predict_proba(df_feats[rmp.FEATS_REF_23].iloc[-TEST_LEN:].values) - m23_npz.predict_proba(df_feats[rmp.FEATS_REF_23].iloc[-TEST_LEN:].values))))
    print(f"Adversarial Live(1200) vs Batch(25032) max|diff| = {max_feat_diff:.3e} (col={worst_col}, < 1e-8 PASS={max_feat_diff < 1e-8})")
    print(f"PKL vs NPZ float64 max|diff|: Ref19={p19_d:.3e}, Ref23={p23_d:.3e} (< 1e-12 PASS={p19_d < 1e-12 and p23_d < 1e-12})")
    assert max_feat_diff < 1e-8 and p19_d < 1e-12 and p23_d < 1e-12

    # =================================================================================
    # TEST 2: SEALED 5000 OOS PURE TP/SL + ML METRICS
    # =================================================================================
    print("\n" + "=" * 110)
    print("TEST 2: HONEST SEALED 5,000 OOS MT5 EVALUATION (PURE TP $8.50 / SL $6.50, FRICTION $0.35)")
    print("=" * 110)
    test_df = df_feats.iloc[-TEST_LEN:].copy()
    y_test  = label_tb(test_df, horizon=HORIZON)
    p19_oos = m19_npz.predict_proba(test_df[rmp.FEATS_SKRIPSI_65].values)
    p23_oos = m23_npz.predict_proba(test_df[rmp.FEATS_REF_23].values)

    for tag, probs, th in [("Ref19-65F", p19_oos, 54.5), ("Ref23-79F", p23_oos, 54.5)]:
        acc = accuracy_score(y_test, np.argmax(probs, axis=1)) * 100
        f1m = f1_score(y_test, np.argmax(probs, axis=1), average='macro') * 100
        auc = roc_auc_score(y_test, probs, multi_class='ovr') * 100
        ll  = log_loss(y_test, probs)
        r = sim_pure(probs, test_df, th_pct=th)
        print(f"  [{tag}] ML(Acc={acc:.2f}%, F1={f1m:.2f}%, AUC={auc:.2f}%, LL={ll:.4f}) | TH={th:.1f}% -> {r['trades']} tr ({r['win']}W/{r['loss']}L) WR={r['wr']:.1f}% PF={r['pf']:.2f} Net=${r['pnl']:+.2f} DD=${r['dd']:.2f}")

    # =================================================================================
    # TEST 3: STRICTLY CAUSAL 10 SYNTHETIC MARKET SCENARIOS + BROWNIAN NEGATIVE CONTROL
    # =================================================================================
    print("\n" + "=" * 110)
    print("TEST 3: 10 SYNTHETIC SCENARIOS (CAUSAL H1/H4 = CLOSED-BAR RESAMPLE, PURE TP/SL, ZERO PEEK) + BROWNIAN NOISE")
    print("=" * 110)
    tot19 = dict(t=0, w=0, l=0, pnl=0.0, pos=0)
    tot23 = dict(t=0, w=0, l=0, pnl=0.0, pos=0)
    for s in range(101, 111):
        dm, dd = gen_synthetic_quarter(seed=s, n_candles=6000)
        df_s = rmp.extract_real_macro_features(dm, df_h1=None, df_h4=None, df_dxy=dd)
        # Skip initial 500 bar warmup so EMA/pivots mirror live 1200-bar steady state
        eval_s = df_s.iloc[500:].copy()
        r19 = sim_pure(m19_npz.predict_proba(eval_s[rmp.FEATS_SKRIPSI_65].values), eval_s, 54.5)
        r23 = sim_pure(m23_npz.predict_proba(eval_s[rmp.FEATS_REF_23].values), eval_s, 54.5)
        tot19['t'] += r19['trades']; tot19['w'] += r19['win']; tot19['l'] += r19['loss']; tot19['pnl'] += r19['pnl']
        if r19['pnl'] > 0: tot19['pos'] += 1
        tot23['t'] += r23['trades']; tot23['w'] += r23['win']; tot23['l'] += r23['loss']; tot23['pnl'] += r23['pnl']
        if r23['pnl'] > 0: tot23['pos'] += 1
        print(f"  Seed #{s} | Ref19: {r19['trades']:>3}tr WR={r19['wr']:5.1f}% Net=${r19['pnl']:+7.2f} | Ref23: {r23['trades']:>3}tr WR={r23['wr']:5.1f}% Net=${r23['pnl']:+7.2f}")
    wr19s = tot19['w']/tot19['t']*100 if tot19['t'] else 0
    wr23s = tot23['w']/tot23['t']*100 if tot23['t'] else 0
    print(f"  AGREGAT 10x: Ref19={tot19['t']}tr ({tot19['w']}W/{tot19['l']}L) WR={wr19s:.2f}% Net=${tot19['pnl']:+.2f} PosSeeds={tot19['pos']}/10")
    print(f"  AGREGAT 10x: Ref23={tot23['t']}tr ({tot23['w']}W/{tot23['l']}L) WR={wr23s:.2f}% Net=${tot23['pnl']:+.2f} PosSeeds={tot23['pos']}/10")

    dm_rw, dd_rw = gen_brownian_noise(seed=999, n_candles=5000)
    ds_rw = rmp.extract_real_macro_features(dm_rw, df_h1=None, df_h4=None, df_dxy=dd_rw).iloc[500:]
    rw19 = sim_pure(m19_npz.predict_proba(ds_rw[rmp.FEATS_SKRIPSI_65].values), ds_rw, 54.5)
    rw23 = sim_pure(m23_npz.predict_proba(ds_rw[rmp.FEATS_REF_23].values), ds_rw, 54.5)
    print(f"  Brownian Random Walk NegControl (Seed #999, pure noise): Ref19={rw19['trades']}tr WR={rw19['wr']:.1f}% Net=${rw19['pnl']:+.2f} | Ref23={rw23['trades']}tr WR={rw23['wr']:.1f}% Net=${rw23['pnl']:+.2f}")

    # =================================================================================
    # TEST 4: 5 CAUSAL STABILITY TESTS (MC 10k, FRICTION, 4-FOLD WFA, 5-BLOCK PBO, REGIME)
    # =================================================================================
    print("\n" + "=" * 110)
    print("TEST 4: 5 CAUSAL STABILITY & STRESS TESTS (PURE TP $8.50 / SL $6.50)")
    print("=" * 110)
    for tag, probs in [("Ref19-65F", p19_oos), ("Ref23-79F", p23_oos)]:
        r_base = sim_pure(probs, test_df, 54.5, friction=FRICTION)
        pnls = np.array(r_base['pnls'])
        # 4a. Monte Carlo 10k permutations
        mc_dds = []
        rng = np.random.default_rng(42)
        if len(pnls) > 0:
            for _ in range(10000):
                perm = rng.permutation(pnls)
                eq = np.concatenate(([500.0], 500.0 + np.cumsum(perm)))
                mc_dds.append(float(np.max(np.maximum.accumulate(eq) - eq)))
        p95_dd = float(np.percentile(mc_dds, 95)) if mc_dds else 0.0
        p99_dd = float(np.percentile(mc_dds, 99)) if mc_dds else 0.0
        # 4b. Friction stress
        fr_str = []
        for fr in [0.35, 0.75, 1.25, 1.85, 2.50]:
            rf = sim_pure(probs, test_df, 54.5, friction=fr)
            fr_str.append(f"${fr:.2f}->Net=${rf['pnl']:+.2f}(PF={rf['pf']:.2f})")
        print(f"  [{tag}] 4a MonteCarlo(10k): P95_MaxDD=${p95_dd:.2f}, P99_MaxDD=${p99_dd:.2f}")
        print(f"  [{tag}] 4b FrictionStress: " + " | ".join(fr_str))

        # 4e. OOS Regime Breakdown (24h trend slope)
        ret24 = test_df['close'].pct_change(96).fillna(0.0).values
        # Evaluate each closed trade window roughly by open bar regime
        r_bull = sim_pure(np.where((ret24 > 0.005)[:, None], probs, np.array([[1.0, 0.0, 0.0]])), test_df, 54.5)
        r_bear = sim_pure(np.where((ret24 < -0.005)[:, None], probs, np.array([[1.0, 0.0, 0.0]])), test_df, 54.5)
        r_chop = sim_pure(np.where((np.abs(ret24) <= 0.005)[:, None], probs, np.array([[1.0, 0.0, 0.0]])), test_df, 54.5)
        print(f"  [{tag}] 4e OOS Regimes: Bull={r_bull['trades']}tr(${r_bull['pnl']:+.2f},WR={r_bull['wr']:.0f}%) | Bear={r_bear['trades']}tr(${r_bear['pnl']:+.2f},WR={r_bear['wr']:.0f}%) | Chop={r_chop['trades']}tr(${r_chop['pnl']:+.2f},WR={r_chop['wr']:.0f}%)")

    # 4c. 4-Fold Rolling Walk-Forward Analysis (across full 25,032 bars)
    print("  [4c] 4-Fold Expanding/Rolling Walk-Forward Analysis (Strict Embargo=48):")
    n_tot = len(df_feats); wfa_chunk = 3500
    for tag, feats in [("Ref19-65F", rmp.FEATS_SKRIPSI_65), ("Ref23-79F", rmp.FEATS_REF_23)]:
        wfa_p = []; pos_wfa = 0
        for fold in range(4):
            tr_end = 10000 + fold * wfa_chunk
            te_st = tr_end + BUFFER
            te_ed = min(n_tot, te_st + wfa_chunk)
            if te_ed - te_st < 500: break
            tr_sl = df_feats.iloc[:tr_end]; te_sl = df_feats.iloc[te_st:te_ed]
            clf = LGBMClassifier(**PARAMS)
            clf.fit(tr_sl[feats].values, label_tb(tr_sl, horizon=HORIZON))
            rw = sim_pure(clf.predict_proba(te_sl[feats].values), te_sl, 54.5)
            wfa_p.append(f"F{fold+1}:{rw['trades']}tr(${rw['pnl']:+.2f},WR={rw['wr']:.0f}%)")
            if rw['pnl'] > 0: pos_wfa += 1
        print(f"    {tag}: " + " | ".join(wfa_p) + f" -> PosWFA={pos_wfa}/{len(wfa_p)}")

    # 4d. 5-Block Purged CV & CSCV PBO Check (Train Span = 19,984 bars)
    train_df = df_feats.iloc[:len(df_feats) - TEST_LEN - BUFFER].copy()
    y_train_all = label_tb(train_df, horizon=HORIZON)
    for tag, feats in [("Ref19-65F", rmp.FEATS_SKRIPSI_65), ("Ref23-79F", rmp.FEATS_REF_23)]:
        k = 5; fsz = len(train_df) // k
        fold_nets = {th: [] for th in [52.0, 53.5, 54.5, 55.5, 56.5, 57.5]}
        X_all = train_df[feats].values
        for f in range(k):
            vs = f * fsz; ve = (f + 1) * fsz if f < k - 1 else len(train_df)
            tr = np.concatenate([a for a in [np.arange(0, max(0, vs - BUFFER)), np.arange(min(len(train_df), ve + BUFFER), len(train_df))] if len(a) > 0])
            clf = LGBMClassifier(**PARAMS); clf.fit(X_all[tr], y_train_all[tr])
            pr = clf.predict_proba(X_all[vs:ve])
            for th in fold_nets:
                fold_nets[th].append(sim_pure(pr, train_df.iloc[vs:ve], th)['pnl'])
        # CSCV split half combinations (10 combos of 2-fold IS vs 3-fold OOS among 6 thresholds)
        import itertools
        ths = list(fold_nets.keys())
        underperf = 0; n_combos = 0
        for is_idx in itertools.combinations(range(k), 2):
            oos_idx = [j for j in range(k) if j not in is_idx]
            best_th = max(ths, key=lambda t: sum(fold_nets[t][j] for j in is_idx))
            oos_scores = sorted([sum(fold_nets[t][j] for j in oos_idx) for t in ths])
            best_oos = sum(fold_nets[best_th][j] for j in oos_idx)
            med_oos = oos_scores[len(oos_scores) // 2]
            if best_oos < med_oos:
                underperf += 1
            n_combos += 1
        pbo = underperf / n_combos * 100.0
        th545_pos = sum(1 for x in fold_nets[54.5] if x > 0)
        print(f"  [{tag}] 4d Purged-5Fold PBO(CSCV)={pbo:.1f}% | FoldPnLs@54.5%={[round(x,2) for x in fold_nets[54.5]]} ({th545_pos}/5 positive)")


if __name__ == "__main__":
    main()

