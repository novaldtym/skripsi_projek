"""
Eksperimen Empiris Q2 & Q4:
1. Mencetak tanggal kalender persis dari setiap Fold WFA pada M15_75k_3Year (untuk menjawab 'berapa lama +$2.653').
2. Menguji usulan cerdas User di Q4: Mulai data latih dari Mid-2024 vs Early-2025 vs 3-Tahun (2023),
   plus memperbaiki 2 lubang di ZoneLGBM_DynRR (EV berbasis rasio ATR, bukan $0.80 statis + filter anti-LowVol Chop)!
"""
import os, sys, time, itertools, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE)
sys.path.insert(0, os.path.join(BASE, "scratch"))

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import real_macro_pipeline as rmp
import pov_and_dl_module as pdl

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
FRICTION = 0.35
t0 = time.time()

ok = mt5.initialize(path=MT5_PATH)
assert ok, f"MT5 init failed: {mt5.last_error()}"
sym = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15 = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 80000))
df_h1  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 45000))
df_h4  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 13000))
df_dxy = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 80000))
mt5.shutdown()

oos_start_ts = df_m15.index[-5000]
df_m15 = df_m15[df_m15.index <= df_m15.index[-2]].copy()
m15_s = max(df_m15.index[0], df_dxy.index[0])
df_m15 = df_m15[df_m15.index >= m15_s]

dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

base = rmp.extract_real_macro_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=dxy_al).copy()
if "Macro_Volatility_Regime" in base.columns:
    base["Macro_Volatility_Regime"] = base["Macro_Volatility_Regime"].ffill().fillna(1.0)
c = base["close"].astype(float); o = base["open"].astype(float); h = base["high"].astype(float); l = base["low"].astype(float)
v = np.maximum(base["tick_volume"].astype(float), 1.0); idx = base.index
atr_val = np.maximum(base["ATR_Pct"].astype(float) * c, 1e-6)
r1 = np.log(np.maximum(c / c.shift(1).fillna(c), 1e-6))
r4 = np.log(np.maximum(c / c.shift(4).fillna(c), 1e-6))
base["VarRatio_4_16"] = np.clip(r4.rolling(64, min_periods=16).var().fillna(4e-8) / (4.0 * np.maximum(r1.rolling(64, min_periods=16).var().fillna(1e-8), 1e-11)), 0.1, 4.0)
log_hl = np.log(np.maximum(h / np.maximum(l, 1e-6), 1.0 + 1e-9))
log_co = np.log(np.maximum(c / np.maximum(o, 1e-6), 1e-6))
gk_bar = np.maximum(0.5 * (log_hl ** 2) - (2.0 * np.log(2.0) - 1.0) * (log_co ** 2), 1e-12)
base["GK_Vol_Ratio"] = np.clip(np.sqrt(gk_bar.rolling(16, min_periods=4).mean().fillna(gk_bar)) / (np.sqrt(gk_bar.rolling(96, min_periods=16).mean().fillna(gk_bar)) + 1e-9), 0.1, 6.0)
base["MTF_Trend_Align"] = np.clip(base["H1_Trend_Strength"] * base["Trend_H4_Bull"], -6.0, 6.0)
tp_p = (h + l + c) / 3.0
vwap = pd.Series(tp_p * v, index=idx).groupby(idx.date).cumsum() / np.maximum(pd.Series(v, index=idx).groupby(idx.date).cumsum(), 1e-6)
base["VWAP_Session_Z"] = np.clip((c - vwap) / atr_val, -8.0, 8.0)
abs_chg1 = c.diff().abs().fillna(0.0)
base["Kaufman_ER_12"] = np.clip((c - c.shift(12).fillna(c)).abs() / (abs_chg1.rolling(12, min_periods=2).sum() + 1e-9), 0.0, 1.0)
base["ATR_14_Abs"] = atr_val
base["ATR_Rel_Med200"] = atr_val / np.maximum(atr_val.rolling(200, min_periods=20).median(), 1e-6)

sw_lo8 = l.rolling(8, min_periods=1).min(); sw_hi8 = h.rolling(8, min_periods=1).max()
sw_lo20 = l.rolling(20, min_periods=1).min(); sw_hi20 = h.rolling(20, min_periods=1).max()
# Zone SL skalanya 100% mengikuti ATR lokal (bukan batas minimal $3.50 keras yang kebesaran buat era 2023!)
zone_sl_buy  = np.clip((c - sw_lo8) + 0.30 * atr_val, 0.80 * atr_val, 2.2 * atr_val)
zone_sl_sell = np.clip((sw_hi8 - c) + 0.30 * atr_val, 0.80 * atr_val, 2.2 * atr_val)
base["Zone_SL_Buy"] = zone_sl_buy; base["Zone_SL_Sell"] = zone_sl_sell
base["Zone_Clearance_Buy"]  = np.clip((sw_hi20 - c) / np.maximum(zone_sl_buy, 0.5), 0.0, 6.0)
base["Zone_Clearance_Sell"] = np.clip((c - sw_lo20) / np.maximum(zone_sl_sell, 0.5), 0.0, 6.0)

prev5_lo = l.shift(1).rolling(6, min_periods=2).min(); prev5_hi = h.shift(1).rolling(6, min_periods=2).max()
prev20_lo = l.shift(1).rolling(20, min_periods=5).min(); prev20_hi = h.shift(1).rolling(20, min_periods=5).max()
base["Bull_Sweep_Rec6"] = np.clip((prev5_lo - l) / atr_val, -2.0, 4.0) * (c > prev5_lo).astype(float)
base["Bear_Sweep_Rec6"] = np.clip((h - prev5_hi) / atr_val, -2.0, 4.0) * (c < prev5_hi).astype(float)
base["Bull_Sweep_Rec20"] = np.clip((prev20_lo - l) / atr_val, -2.0, 4.0) * (c > prev20_lo).astype(float)
base["Bear_Sweep_Rec20"] = np.clip((h - prev20_hi) / atr_val, -2.0, 4.0) * (c < prev20_hi).astype(float)
base["Body_ATR_Signed"] = np.clip((c - o) / atr_val, -4.0, 4.0)
base["LoWick_ATR"] = np.clip((np.minimum(o, c) - l) / atr_val, 0.0, 4.0)
base["UpWick_ATR"] = np.clip((h - np.maximum(o, c)) / atr_val, 0.0, 4.0)
spread_pts = base["spread"].astype(float) if "spread" in base.columns else pd.Series(20.0, index=idx)
base["Spread_ATR_Ratio"] = np.clip((spread_pts * 0.01) / atr_val, 0.0, 1.0)
base = pdl.add_human_trader_pov_features(base)
base["DXY_XAU_BetaDiverg"] = np.clip((base["XAU_Return_1"] + base["DXY_Return_1"]) * 100.0, -3.0, 3.0) if "DXY_Return_1" in base.columns else 0.0

JUNK_7 = {"Session_Asia", "ATR_14", "Macro_Post_Event_Decay", "Struct_Trend_Score", "H1_EMA50_Slope", "BB_Bandwidth", "Overextension_EMA9", "BB_Pos"}
FEATS_61 = [col for col in rmp.FEATS_SKRIPSI_65 if col not in JUNK_7] + ["VarRatio_4_16", "GK_Vol_Ratio", "MTF_Trend_Align", "VWAP_Session_Z", "Kaufman_ER_12"]
FEATS = [col for col in list(dict.fromkeys(
    FEATS_61 + list(rmp.PRO_INSTITUTIONAL_8) + pdl.POV_EXTRA_COLS +
    ["ATR_Pct", "ATR_Rel_Med200", "Spread_ATR_Ratio", "DXY_XAU_BetaDiverg", "Zone_SL_Buy", "Zone_SL_Sell",
     "Zone_Clearance_Buy", "Zone_Clearance_Sell", "Bull_Sweep_Rec6", "Bear_Sweep_Rec6", "Bull_Sweep_Rec20",
     "Bear_Sweep_Rec20", "Body_ATR_Signed", "LoWick_ATR", "UpWick_ATR", "Dist_Projected_Upper", "Dist_Projected_Lower", "Slanted_Position"]
)) if col in base.columns]
for col in FEATS:
    base[col] = base[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)

oo_i = base.index.get_indexer([oos_start_ts], method="bfill")[0]
X_all = base[FEATS].values.astype(float)
cl = base["close"].values.astype(float); hi = base["high"].values.astype(float); lo = base["low"].values.astype(float)
atr_arr = base["ATR_14_Abs"].values.astype(float); gk_arr = base["GK_Vol_Ratio"].values.astype(float); er_arr = base["Kaufman_ER_12"].values.astype(float)

rr_list = [1.0, 1.5, 2.0]
y3_map = {}; bw_map = {}; sw_map = {}; bar_map = {}
for rr in rr_list:
    sb = base["Zone_SL_Buy"].values; ss = base["Zone_SL_Sell"].values
    tb = np.maximum(sb * rr, 1.0 * atr_arr); ts = np.maximum(ss * rr, 1.0 * atr_arr)
    n = len(cl); y3 = np.zeros(n, dtype=int); bw = np.zeros(n, dtype=bool); sw = np.zeros(n, dtype=bool)
    for i in range(n - 48):
        c0 = cl[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, 49):
            if lo[i + k] <= c0 - sb[i]: bh = -1; bk = k; break
            if hi[i + k] >= c0 + tb[i]: bh =  1; bk = k; break
        for k in range(1, 49):
            if hi[i + k] >= c0 + ss[i]: sh = -1; sk = k; break
            if lo[i + k] <= c0 - ts[i]: sh =  1; sk = k; break
        bw[i] = (bh == 1) if bh != 0 else ((cl[i + 48] - c0 - FRICTION) > 0.0)
        sw[i] = (sh == 1) if sh != 0 else ((c0 - cl[i + 48] - FRICTION) > 0.0)
        if bh == 1 and sh != 1: y3[i] = 1
        elif sh == 1 and bh != 1: y3[i] = 2
        elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2
    y3_map[rr] = y3; bw_map[rr] = bw; sw_map[rr] = sw; bar_map[rr] = (tb, sb, ts, ss)

def eval_exec(df_s, sig, tb, sb, ts, ss, h=48, friction=FRICTION):
    c_ = df_s["close"].values; h_ = df_s["high"].values; l_ = df_s["low"].values
    pnls = []; i = 0; n = len(c_)
    while i < n - 1:
        s = sig[i]
        if s == 0: i += 1; continue
        en = c_[i]; td = tb[i] if s == 1 else ts[i]; sd = sb[i] if s == 1 else ss[i]
        end = min(n - 1, i + h); ex = end; rp = (c_[end] - en) if s == 1 else (en - c_[end])
        for j in range(i + 1, end + 1):
            if s == 1:
                if l_[j] <= en - sd: rp = -sd; ex = j; break
                if h_[j] >= en + td: rp =  td; ex = j; break
            else:
                if h_[j] >= en + sd: rp = -sd; ex = j; break
                if l_[j] <= en - td: rp =  td; ex = j; break
        pnls.append(rp - friction); i = ex + 1
    if not pnls: return dict(trades=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0)
    a = np.array(pnls); eq = np.cumsum(a); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    w_s = float(a[a > 0].sum()); l_s = float(-a[a <= 0].sum())
    return dict(trades=len(a), wr=100.0 * float((a > 0).mean()), pnl=float(a.sum()),
                pf=(w_s / l_s if l_s > 1e-9 else 99.0), dd=float(np.max(np.maximum(0.0, pk - eq))))

P_M = dict(objective="multiclass", num_class=3, n_estimators=320, learning_rate=0.025,
           max_depth=5, num_leaves=20, min_child_samples=65, subsample=0.8, subsample_freq=1,
           colsample_bytree=0.6, reg_alpha=1.5, reg_lambda=6.0, min_split_gain=0.02, n_jobs=4, verbose=-1)
P_B = dict(objective="binary", n_estimators=280, learning_rate=0.025,
           max_depth=4, num_leaves=15, min_child_samples=60, subsample=0.8, subsample_freq=1,
           colsample_bytree=0.6, reg_alpha=1.5, reg_lambda=6.0, min_split_gain=0.02, n_jobs=4, verbose=-1)

def run_block(tr_idx, te_idx):
    Xtr = X_all[tr_idx]; Xte = X_all[te_idx]; y15 = y3_map[1.5][tr_idx]
    ntr = len(tr_idx); fs = ntr // 5; oof = np.zeros((ntr, 3))
    for k in range(5):
        s, e = k * fs, (k + 1) * fs if k < 4 else ntr
        ti = [j for j in range(ntr) if j < max(0, s - 96) or j >= min(ntr, e + 96)]
        oof[s:e] = LGBMClassifier(**P_M, random_state=42).fit(Xtr[ti], y15[ti]).predict_proba(Xtr[s:e])
    p_te = sum(LGBMClassifier(**P_M, random_state=sd).fit(Xtr, y15).predict_proba(Xte) for sd in (11, 42)) / 2.0
    d_tr = np.where(oof[:, 1] - oof[:, 2] >= 0.08, 1, np.where(oof[:, 2] - oof[:, 1] >= 0.08, -1, 0))
    d_te = np.where(p_te[:, 1] - p_te[:, 2] >= 0.08, 1, np.where(p_te[:, 2] - p_te[:, 1] >= 0.08, -1, 0))
    Xmtr = np.column_stack([Xtr, oof, (d_tr == 1).astype(float)]); Xmte = np.column_stack([Xte, p_te, (d_te == 1).astype(float)])
    act = np.where(d_tr != 0)[0]
    ev_mat = np.zeros((len(te_idx), 3)); tp_s = {}; sl_s = {}
    for ri, rr in enumerate(rr_list):
        ym = np.where(d_tr == 1, bw_map[rr][tr_idx].astype(int), np.where(d_tr == -1, sw_map[rr][tr_idx].astype(int), 0))
        pm = sum(LGBMClassifier(**P_B, random_state=sd).fit(Xmtr[act], ym[act]).predict_proba(Xmte)[:, 1] for sd in (11, 42)) / 2.0
        tb_e, sb_e, ts_e, ss_e = [arr[te_idx] for arr in bar_map[rr]]
        tpa = np.where(d_te == 1, tb_e, ts_e); sla = np.where(d_te == 1, sb_e, ss_e)
        tp_s[ri] = tpa; sl_s[ri] = sla
        ev_mat[:, ri] = pm * tpa - (1.0 - pm) * sla - FRICTION
    bri = np.argmax(ev_mat, axis=1); bev = np.max(ev_mat, axis=1)
    # Normalisasi EV ke kelipatan ATR + Filter Anti-LowVol Chop (GK_Vol_Ratio >= 0.65)
    ev_atr = bev / np.maximum(atr_arr[te_idx], 0.5)
    return d_te, bev, ev_atr, np.choose(bri, [tp_s[r] for r in range(3)]), np.choose(bri, [sl_s[r] for r in range(3)])

print("=" * 105)
print("PERBANDINGAN JENDELA LATIH: 3-TAHUN (2023) vs PERTENGAHAN 2024 vs AWAL 2025 + ATR-EV & ANTI-CHOP")
print("=" * 105)
windows = [
    ("3Year_2023", 0),
    ("Mid_2024",   base.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]),
    ("Early_2025", base.index.get_indexer([pd.Timestamp("2025-01-01")], method="bfill")[0]),
]

for wtag, start_i in windows:
    n_span = oo_i - start_i
    cuts = [start_i + int(n_span * r) for r in (0.45, 0.62, 0.79)] + [oo_i]
    print(f"\n[{wtag}] Train+Val Span: {base.index[start_i].date()} .. {base.index[oo_i-1].date()} ({n_span} bars)")
    print(f"  WFA Fold Dates: F1={base.index[cuts[0]].date()}..{base.index[cuts[1]].date()} | F2=..{base.index[cuts[2]].date()} | F3=..{base.index[cuts[3]].date()} | F4(OOS)={base.index[oo_i].date()}..{base.index[-1].date()}")
    wfa_days = (base.index[-1] - base.index[cuts[0]]).total_seconds() / 86400.0
    print(f"  Total rentang waktu WFA (F1..F4) = {wfa_days:.0f} hari (~{wfa_days/30.4:.1f} bulan)")

    res_wfa = {k: [] for k in ("EV_USD>=0.80", "EV_ATR>=0.12_NoChop")}
    for fi, ci in enumerate(cuts):
        ei = cuts[fi + 1] if fi + 1 < len(cuts) else len(base)
        tr_i = np.arange(start_i, ci - 96); te_i = np.arange(ci, ei)
        d_te, bev, ev_atr, tpd, sld = run_block(tr_i, te_i)
        sub_df = base.iloc[te_i]
        s_usd = np.where((d_te != 0) & (bev >= 0.80), d_te, 0)
        s_atr = np.where((d_te != 0) & (ev_atr >= 0.12) & (gk_arr[te_i] >= 0.65) & (atr_arr[te_i] >= 2.0), d_te, 0)
        res_wfa["EV_USD>=0.80"].append(eval_exec(sub_df, s_usd, tpd, sld, tpd, sld))
        res_wfa["EV_ATR>=0.12_NoChop"].append(eval_exec(sub_df, s_atr, tpd, sld, tpd, sld))

    for mode, lst in res_wfa.items():
        pnls = [round(r["pnl"], 1) for r in lst]
        pos = sum(x > 0 for x in pnls); agg_tr = sum(r["trades"] for r in lst); agg_net = sum(r["pnl"] for r in lst)
        oos_r = lst[-1]
        print(f"  WFA {mode:22s}: {pos}/4+ {pnls} | Agg={agg_tr:4d}tr Net=${agg_net:+7.2f} (${agg_net/(wfa_days/30.4):+5.1f}/mo) | OOS={oos_r['trades']}tr WR={oos_r['wr']:.1f}% Net=${oos_r['pnl']:+.2f} PF={oos_r['pf']:.2f} DD=${oos_r['dd']:.1f}")

    # 15-Path CPCV hanya untuk mode ATR+NoChop vs EV_USD
    g_sz = (oo_i - start_i) // 6
    groups = [(start_i + g * g_sz, start_i + (g + 1) * g_sz if g < 5 else oo_i) for g in range(6)]
    cp_usd = []; cp_atr = []
    for c1, c2 in itertools.combinations(range(6), 2):
        g1s, g1e = groups[c1]; g2s, g2e = groups[c2]
        tr_mask = np.zeros(len(base), dtype=bool); tr_mask[start_i:oo_i] = True
        tr_mask[max(start_i, g1s - 96):min(oo_i, g1e + 96)] = False
        tr_mask[max(start_i, g2s - 96):min(oo_i, g2e + 96)] = False
        te_mask = np.zeros(len(base), dtype=bool); te_mask[g1s:g1e] = True; te_mask[g2s:g2e] = True
        tr_i = np.where(tr_mask)[0]; te_i_all = np.where(te_mask)[0]
        d_te, bev, ev_atr, tpd, sld = run_block(tr_i, te_i_all)
        pm = {ix: k for k, ix in enumerate(te_i_all)}
        su = 0.0; sa = 0.0
        for gs, ge in (groups[c1], groups[c2]):
            sl_i = [pm[ix] for ix in range(gs, ge)]; te_g = np.arange(gs, ge)
            su += eval_exec(base.iloc[gs:ge], np.where((d_te[sl_i] != 0) & (bev[sl_i] >= 0.80), d_te[sl_i], 0), tpd[sl_i], sld[sl_i], tpd[sl_i], sld[sl_i])["pnl"]
            sa += eval_exec(base.iloc[gs:ge], np.where((d_te[sl_i] != 0) & (ev_atr[sl_i] >= 0.12) & (gk_arr[te_g] >= 0.65) & (atr_arr[te_g] >= 2.0), d_te[sl_i], 0), tpd[sl_i], sld[sl_i], tpd[sl_i], sld[sl_i])["pnl"]
        cp_usd.append(su); cp_atr.append(sa)
    for tag_c, arr in [("CPCV EV_USD>=0.80     ", np.array(cp_usd)), ("CPCV EV_ATR>=0.12+NoChp", np.array(cp_atr))]:
        np_ = int((arr > 0).sum())
        print(f"  {tag_c}: {np_:2d}/15+ (PBO={(15-np_)/15*100:4.1f}%) | Mean=${arr.mean():+6.1f} Min=${arr.min():+6.1f} Max=${arr.max():+6.1f}")

print(f"\nCompleted in {time.time() - t0:.1f}s.")

