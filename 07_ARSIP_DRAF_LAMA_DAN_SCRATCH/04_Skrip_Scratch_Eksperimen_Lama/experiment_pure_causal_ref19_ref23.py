import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, log_loss
import real_macro_pipeline as rmp

TP = 8.50
SL = 6.50
FRICTION = 0.35

print("=" * 115)
print("EKSPERIMEN MURNI ZERO-LEAKAGE CAUSAL (REF 19 - 65F & REF 23 - 79F)")
print("=" * 115)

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

df_m15 = to_df(r_m15)
df_h1  = to_df(r_h1)
df_h4  = to_df(r_h4)
df_dxy = to_df(r_dxy)

print("Extracting strict causal features across 25,032 bars...")
df_feats = rmp.extract_real_macro_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)

TEST_LEN = 5000
BUFFER = 48  # > horizon max (24) & lookback embargo
TRAIN_LEN = len(df_feats) - TEST_LEN - BUFFER

train_df = df_feats.iloc[:TRAIN_LEN].copy()
test_df  = df_feats.iloc[-TEST_LEN:].copy()
print(f"Split: Train={len(train_df)} ({train_df.index[0]} -> {train_df.index[-1]}) | Buffer={BUFFER} | OOS={len(test_df)} ({test_df.index[0]} -> {test_df.index[-1]})")


def label_triple_barrier(df_sub, horizon=16, structural_weighting=True):
    c = df_sub['close'].values
    h = df_sub['high'].values
    l = df_sub['low'].values
    n = len(c)
    y = np.zeros(n, dtype=int)
    w = np.ones(n, dtype=np.float64)

    piv_sup = df_sub['Pivot_Sup_Dist_ATR'].values
    piv_res = df_sub['Pivot_Res_Dist_ATR'].values
    fvg_b   = df_sub['Dist_Active_FVG_Bull'].values
    fvg_s   = df_sub['Dist_Active_FVG_Bear'].values
    ob_b    = df_sub['Dist_Active_OB_Bull'].values
    ob_s    = df_sub['Dist_Active_OB_Bear'].values
    sw_b    = df_sub['Sweep_Rej_Bull_Score'].values
    sw_s    = df_sub['Sweep_Rej_Bear_Score'].values
    proj_l  = df_sub['Dist_Projected_Lower'].values
    proj_u  = df_sub['Dist_Projected_Upper'].values
    pd_rat  = df_sub['PD_Array_Ratio'].values
    lo_abs  = df_sub['Wick_Absorption_Bull'].values
    hi_abs  = df_sub['Wick_Absorption_Bear'].values
    rsi     = df_sub['RSI_14'].values

    for i in range(n - horizon):
        c0 = c[i]
        b_hit = 0
        s_hit = 0
        for s in range(1, horizon + 1):
            # Conservative intra-bar order: SL checked before TP
            if l[i + s] <= c0 - SL:
                b_hit = -1
                break
            if h[i + s] >= c0 + TP:
                b_hit = 1
                break
        for s in range(1, horizon + 1):
            if h[i + s] >= c0 + SL:
                s_hit = -1
                break
            if l[i + s] <= c0 - TP:
                s_hit = 1
                break

        buy_ok = (b_hit == 1 and s_hit != 1)
        sell_ok = (s_hit == 1 and b_hit != 1)

        if not structural_weighting:
            if buy_ok: y[i] = 1
            elif sell_ok: y[i] = 2
            continue

        # Structural quality assessment (Strictly Past Features Only!)
        # Bullish structural zone proximity: near pivot support, FVG/OB bull, lower channel, or sweep
        near_bull_struct = (
            (piv_sup[i] <= 0.75) or (0.0 <= ob_b[i] <= 0.6) or (0.0 <= fvg_b[i] <= 0.6)
            or (abs(proj_l[i]) <= 0.75) or (sw_b[i] > 0.25) or (lo_abs[i] > 0.45 and pd_rat[i] < 0.45)
        )
        near_bear_struct = (
            (piv_res[i] <= 0.75) or (0.0 <= ob_s[i] <= 0.6) or (0.0 <= fvg_s[i] <= 0.6)
            or (abs(proj_u[i]) <= 0.75) or (sw_s[i] > 0.25) or (hi_abs[i] > 0.45 and pd_rat[i] > 0.55)
        )

        # Open-air trap detection: buying when falling knife > 1.2 ATR above support or slamming directly under resistance
        mid_air_buy_trap = (piv_sup[i] > 1.25 and proj_l[i] > 1.15 and ob_b[i] > 1.0 and fvg_b[i] > 1.0 and sw_b[i] < 0.1)
        ceiling_buy_trap = (piv_res[i] < 0.35 or pd_rat[i] > 0.85 or rsi[i] > 72.0)

        mid_air_sell_trap = (piv_res[i] > 1.25 and proj_u[i] > 1.15 and ob_s[i] > 1.0 and fvg_s[i] > 1.0 and sw_s[i] < 0.1)
        floor_sell_trap   = (piv_sup[i] < 0.35 or pd_rat[i] < 0.15 or rsi[i] < 28.0)

        if buy_ok:
            if near_bull_struct and not ceiling_buy_trap:
                y[i] = 1
                w[i] = 2.5 if (sw_b[i] > 0.2 or lo_abs[i] > 0.5) else 2.0
            elif ceiling_buy_trap or mid_air_buy_trap:
                y[i] = 0
                w[i] = 1.6  # Suppress mid-air chasing & buying ceiling
            else:
                y[i] = 1
                w[i] = 0.75
        elif sell_ok:
            if near_bear_struct and not floor_sell_trap:
                y[i] = 2
                w[i] = 2.5 if (sw_s[i] > 0.2 or hi_abs[i] > 0.5) else 2.0
            elif floor_sell_trap or mid_air_sell_trap:
                y[i] = 0
                w[i] = 1.6  # Suppress selling floor or chasing open air
            else:
                y[i] = 2
                w[i] = 0.75
        else:
            y[i] = 0
            # Penalize losses slightly stronger when structural risk was bad
            w[i] = 1.5 if (b_hit == -1 and s_hit == -1) else 1.1
    return y, w


def sim_pure_tpsl(probs, df_eval, th_pct=55.0):
    """Exact replica of live bot execution: Pure TP $8.50 / SL $6.50 ONLY (max_pos=1, conservative SL-first)."""
    c = df_eval['close'].values
    h = df_eval['high'].values
    l = df_eval['low'].values
    hrs = df_eval.index.hour.values
    n = len(c)

    th = th_pct / 100.0
    in_pos = False
    pt = 0
    ep = 0.0
    trades = []
    eq = 500.0
    eq_curve = [eq]

    for i in range(n):
        if in_pos:
            if pt == 1:
                if l[i] <= ep - SL:
                    pnl = -SL - FRICTION; eq += pnl; trades.append(('BUY', -1, pnl)); in_pos = False
                elif h[i] >= ep + TP:
                    pnl = TP - FRICTION; eq += pnl; trades.append(('BUY', 1, pnl)); in_pos = False
            else:
                if h[i] >= ep + SL:
                    pnl = -SL - FRICTION; eq += pnl; trades.append(('SELL', -1, pnl)); in_pos = False
                elif l[i] <= ep - TP:
                    pnl = TP - FRICTION; eq += pnl; trades.append(('SELL', 1, pnl)); in_pos = False
        if not in_pos and i < n - 1:
            p0, p1, p2 = probs[i]
            eff_th = th + (0.05 if hrs[i] in (21, 22) else 0.0)
            if p1 >= eff_th and p1 > p2 and p1 > p0:
                in_pos = True; pt = 1; ep = c[i]
            elif p2 >= eff_th and p2 > p1 and p2 > p0:
                in_pos = True; pt = 2; ep = c[i]
        eq_curve.append(eq)

    nt = len(trades)
    if nt == 0:
        return dict(trades=0, win=0, loss=0, wr=0.0, pf=0.0, pnl=0.0, dd=0.0)
    wins = sum(1 for t in trades if t[1] == 1)
    losses = sum(1 for t in trades if t[1] == -1)
    wr = wins / nt * 100.0
    gw = sum(t[2] for t in trades if t[2] > 0)
    gl = abs(sum(t[2] for t in trades if t[2] <= 0))
    pf = gw / gl if gl > 0 else 99.0
    arr = np.array(eq_curve)
    dd = float(np.max(np.maximum.accumulate(arr) - arr))
    return dict(trades=nt, win=wins, loss=losses, wr=wr, pf=pf, pnl=sum(t[2] for t in trades), dd=dd)


# Compare label horizon & weighting honestly on 5000 OOS
for mode_name, hz, sw in [
    ("Unweighted Pure TB H=8", 8, False),
    ("Structural Weighted TB H=12", 12, True),
    ("Structural Weighted TB H=16", 16, True),
]:
    print(f"\n--- {mode_name} ---")
    y_tr, w_tr = label_triple_barrier(train_df, horizon=hz, structural_weighting=sw)
    y_te, _    = label_triple_barrier(test_df, horizon=hz, structural_weighting=False)  # True unweighted OOS outcome!
    print(f"Train dist: HOLD={np.sum(y_tr==0)} | BUY={np.sum(y_tr==1)} | SELL={np.sum(y_tr==2)}")

    for tag, feats in [("Ref19-65F", rmp.FEATS_SKRIPSI_65), ("Ref23-79F", rmp.FEATS_REF_23)]:
        clf = LGBMClassifier(
            objective='multiclass', num_class=3,
            n_estimators=260, learning_rate=0.025,
            max_depth=5, num_leaves=23, min_child_samples=60,
            subsample=0.80, subsample_freq=1, colsample_bytree=0.75,
            reg_alpha=1.5, reg_lambda=4.0,
            random_state=42, n_jobs=-1, verbose=-1
        )
        clf.fit(train_df[feats].values, y_tr, sample_weight=w_tr)
        p_oos = clf.predict_proba(test_df[feats].values)
        pred_cls = np.argmax(p_oos, axis=1)
        acc = accuracy_score(y_te, pred_cls) * 100
        f1m = f1_score(y_te, pred_cls, average='macro') * 100
        auc = roc_auc_score(y_te, p_oos, multi_class='ovr') * 100
        ll  = log_loss(y_te, p_oos)
        print(f"  [{tag}] ML OOS -> Acc={acc:.2f}% | MacroF1={f1m:.2f}% | ROC-AUC={auc:.2f}% | LogLoss={ll:.4f}")
        for th in [40.0, 45.0, 50.0, 54.5, 58.0, 60.0]:
            r = sim_pure_tpsl(p_oos, test_df, th_pct=th)
            print(f"      TH={th:>4.1f}% -> {r['trades']:>4} trades ({r['win']:>3}W/{r['loss']:>3}L) | WR={r['wr']:>5.1f}% | PF={r['pf']:>4.2f} | Net=${r['pnl']:>+8.2f} | MaxDD=${r['dd']:>6.2f}")

        # Show bottom 5 & top 5 split counts
        sp = clf.booster_.feature_importance(importance_type='split')
        pairs = sorted(zip(sp, feats))
        zero_cnt = sum(1 for s, _ in pairs if s == 0)
        print(f"      Splits: total={sp.sum()} | zero_split_feats={zero_cnt} | bottom3={[(f, int(s)) for s,f in pairs[:3]]} | top3={[(f, int(s)) for s,f in pairs[-3:]]}")

