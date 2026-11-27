"""
Follow-up Cepat User Points 2 & 3:
1) Uji Hipotesis Temuan Ablasi:
   Mengapa Plus_RealMacro11 jatuh (PBO 0% -> 40%)? Karena 6 fitur harian YFinance (US10Y, YieldCurve, VIX, TIP) bertindak sebagai fungsi tangga harian (24.6% Gain Stage-1 -> menghafal tahun/bulan).
   Uji sekarang: Stationary_Intraday_5 (HANYA XAU/XAG, USOIL, USTEC/SPX 4H intraday — TANPA daily step function!) + LowVol Chop Gate (GK_Vol_Ratio >= 0.75) + 10-Dummy Zero-Overlap!
2) Uji Lanjutan USTEC (Nasdaq 100):
   Bandingkan Base (+ Intraday Macro) vs With Yahoo Macro, plus 15-Path CPCV & 10-Dummy!
"""
import os, sys, time, itertools, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE); sys.path.insert(0, os.path.join(BASE, "scratch"))

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import real_macro_pipeline as rmp
import pov_and_dl_module as pdl

t0 = time.time()
FRICTION_XAU = 0.35

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")

df_m15 = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 80000))
df_h1  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 45000))
df_h4  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 13000))
df_dxy = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_M15, 0, 80000))

for s in ["XAGUSD", "USOIL", "USTEC", "US500"]:
    mt5.symbol_select(s, True)
h1_xag = to_df(mt5.copy_rates_from_pos("XAGUSD", mt5.TIMEFRAME_H1, 0, 25000))
h1_oil = to_df(mt5.copy_rates_from_pos("USOIL",  mt5.TIMEFRAME_H1, 0, 25000))
h1_nas = to_df(mt5.copy_rates_from_pos("USTEC",  mt5.TIMEFRAME_H1, 0, 25000))
h1_spx = to_df(mt5.copy_rates_from_pos("US500",  mt5.TIMEFRAME_H1, 0, 25000))

nas_m15 = to_df(mt5.copy_rates_from_pos("USTEC", mt5.TIMEFRAME_M15, 0, 56000))
nas_h4  = to_df(mt5.copy_rates_from_pos("USTEC", mt5.TIMEFRAME_H4,  0, 5000))
nas_si  = mt5.symbol_info("USTEC")
nas_hist_sp = float(np.median(nas_m15["spread"].values[-5000:]) * nas_si.point)
mt5.shutdown()

def align_h1_closed(m15_idx, h1_df, col_prefix):
    h = h1_df.copy()
    h["ret_4h"] = h["close"].pct_change(4).fillna(0.0) * 100.0
    h["avail_time"] = h.index + pd.Timedelta(hours=1)
    src = h[["avail_time", "close", "ret_4h"]].rename(columns={"close": f"{col_prefix}_c", "ret_4h": f"{col_prefix}_ret4h"}).sort_values("avail_time")
    al = pd.merge_asof(pd.DataFrame({"time": m15_idx}).sort_values("time"), src, left_on="time", right_on="avail_time", direction="backward").set_index("time")
    return al[[f"{col_prefix}_c", f"{col_prefix}_ret4h"]].ffill().fillna(0.0)

def attach_intraday_macro5(df_m, is_xau=True):
    xag_a = align_h1_closed(df_m.index, h1_xag, "XAG")
    oil_a = align_h1_closed(df_m.index, h1_oil, "OIL")
    nas_a = align_h1_closed(df_m.index, h1_nas, "NAS")
    spx_a = align_h1_closed(df_m.index, h1_spx, "SPX")
    df_m["Macro_USOIL_Ret4H"] = np.clip(oil_a["OIL_ret4h"], -6.0, 6.0)
    df_m["Macro_USTEC_Ret4H"] = np.clip(nas_a["NAS_ret4h"], -6.0, 6.0)
    df_m["Macro_NAS_SPX_Spread4H"] = np.clip(nas_a["NAS_ret4h"] - spx_a["SPX_ret4h"], -4.0, 4.0)
    if is_xau:
        gsr = df_m["close"] / np.maximum(xag_a["XAG_c"], 1e-6)
        gsr_ma = gsr.rolling(192, min_periods=24).mean().bfill()
        gsr_sd = gsr.rolling(192, min_periods=24).std().fillna(1.0) + 1e-6
        df_m["Macro_GoldSilver_Z"] = np.clip((gsr - gsr_ma) / gsr_sd, -4.0, 4.0)
        xau_r4 = df_m["close"].pct_change(16).fillna(0.0) * 100.0
        df_m["Macro_XAU_XAG_Div4H"] = np.clip(xau_r4 - xag_a["XAG_ret4h"], -5.0, 5.0)
    return df_m

INTRA_5 = ["Macro_USOIL_Ret4H", "Macro_USTEC_Ret4H", "Macro_NAS_SPX_Spread4H", "Macro_GoldSilver_Z", "Macro_XAU_XAG_Div4H"]

# --- XAUUSD PIPELINE ---
oos_start_ts = df_m15.index[-5000]
df_m15 = df_m15[df_m15.index <= df_m15.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], df_dxy.index[0])]
dxy_al = pd.merge_asof(pd.DataFrame({"time": df_m15.index}).sort_values("time"),
                       df_dxy.rename_axis("dt").reset_index().sort_values("dt"),
                       left_on="time", right_on="dt", direction="backward").set_index("time")[["open","high","low","close","tick_volume"]]
base = rmp.extract_real_macro_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=dxy_al).copy()
base = attach_intraday_macro5(base, is_xau=True)

c = base["close"].astype(float); o = base["open"].astype(float); h = base["high"].astype(float); l = base["low"].astype(float)
v = np.maximum(base["tick_volume"].astype(float), 1.0); idx = base.index
atr_val = np.maximum(base["ATR_Pct"].astype(float) * c, 1e-6)
r1 = np.log(np.maximum(c / c.shift(1).fillna(c), 1e-6)); r4 = np.log(np.maximum(c / c.shift(4).fillna(c), 1e-6))
base["VarRatio_4_16"] = np.clip(r4.rolling(64, min_periods=16).var().fillna(4e-8) / (4.0 * np.maximum(r1.rolling(64, min_periods=16).var().fillna(1e-8), 1e-11)), 0.1, 4.0)
log_hl = np.log(np.maximum(h / np.maximum(l, 1e-6), 1.0 + 1e-9)); log_co = np.log(np.maximum(c / np.maximum(o, 1e-6), 1e-6))
gk_bar = np.maximum(0.5 * (log_hl ** 2) - (2.0 * np.log(2.0) - 1.0) * (log_co ** 2), 1e-12)
base["GK_Vol_Ratio"] = np.clip(np.sqrt(gk_bar.rolling(16, min_periods=4).mean().fillna(gk_bar)) / (np.sqrt(gk_bar.rolling(96, min_periods=16).mean().fillna(gk_bar)) + 1e-9), 0.1, 6.0)
base["MTF_Trend_Align"] = np.clip(base["H1_Trend_Strength"] * base["Trend_H4_Bull"], -6.0, 6.0)
tp_p = (h + l + c) / 3.0
vwap = pd.Series(tp_p * v, index=idx).groupby(idx.date).cumsum() / np.maximum(pd.Series(v, index=idx).groupby(idx.date).cumsum(), 1e-6)
base["VWAP_Session_Z"] = np.clip((c - vwap) / atr_val, -8.0, 8.0)
abs_chg1 = c.diff().abs().fillna(0.0)
base["Kaufman_ER_12"] = np.clip((c - c.shift(12).fillna(c)).abs() / (abs_chg1.rolling(12, min_periods=2).sum() + 1e-9), 0.0, 1.0)

sw_lo8 = l.rolling(8, min_periods=1).min(); sw_hi8 = h.rolling(8, min_periods=1).max()
sw_lo20 = l.rolling(20, min_periods=1).min(); sw_hi20 = h.rolling(20, min_periods=1).max()
zone_sl_buy  = np.clip((c - sw_lo8) + 0.30 * atr_val, np.maximum(0.80 * atr_val, 2.5), 2.2 * atr_val)
zone_sl_sell = np.clip((sw_hi8 - c) + 0.30 * atr_val, np.maximum(0.80 * atr_val, 2.5), 2.2 * atr_val)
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
base = pdl.add_human_trader_pov_features(base)
base["DXY_XAU_BetaDiverg"] = np.clip((base["XAU_Return_1"] + base["DXY_Return_1"]) * 100.0, -3.0, 3.0) if "DXY_Return_1" in base.columns else 0.0

JUNK_7 = {"Session_Asia", "ATR_14", "Macro_Post_Event_Decay", "Struct_Trend_Score", "H1_EMA50_Slope", "BB_Bandwidth", "Overextension_EMA9", "BB_Pos"}
BASE_FEATS = [col for col in list(dict.fromkeys(
    [col for col in rmp.FEATS_SKRIPSI_65 if col not in JUNK_7] + ["VarRatio_4_16", "GK_Vol_Ratio", "MTF_Trend_Align", "VWAP_Session_Z", "Kaufman_ER_12"] +
    list(rmp.PRO_INSTITUTIONAL_8) + pdl.POV_EXTRA_COLS + ["ATR_Pct", "DXY_XAU_BetaDiverg", "Zone_SL_Buy", "Zone_SL_Sell",
    "Zone_Clearance_Buy", "Zone_Clearance_Sell", "Bull_Sweep_Rec6", "Bear_Sweep_Rec6", "Bull_Sweep_Rec20",
    "Bear_Sweep_Rec20", "Body_ATR_Signed", "LoWick_ATR", "UpWick_ATR", "Dist_Projected_Upper", "Dist_Projected_Lower", "Slanted_Position"]
)) if col in base.columns]
INTRA_FEATS = BASE_FEATS + INTRA_5
for col in INTRA_FEATS:
    base[col] = base[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)

oo_i = base.index.get_indexer([oos_start_ts], method="bfill")[0]
cl = base["close"].values.astype(float); hi = base["high"].values.astype(float); lo = base["low"].values.astype(float)
rr_list = [1.0, 1.5, 2.0]
y3_map = {}; bw_map = {}; sw_map = {}; bar_map = {}
for rr in rr_list:
    sb = base["Zone_SL_Buy"].values; ss = base["Zone_SL_Sell"].values
    tb = np.maximum(sb * rr, 1.0 * atr_val.values); ts = np.maximum(ss * rr, 1.0 * atr_val.values)
    n = len(cl); y3 = np.zeros(n, dtype=int); bw = np.zeros(n, dtype=bool); sw = np.zeros(n, dtype=bool)
    for i in range(n - 48):
        c0 = cl[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, 49):
            if lo[i + k] <= c0 - sb[i]: bh = -1; bk = k; break
            if hi[i + k] >= c0 + tb[i]: bh =  1; bk = k; break
        for k in range(1, 49):
            if hi[i + k] >= c0 + ss[i]: sh = -1; sk = k; break
            if lo[i + k] <= c0 - ts[i]: sh =  1; sk = k; break
        bw[i] = (bh == 1) if bh != 0 else ((cl[i + 48] - c0 - FRICTION_XAU) > 0.0)
        sw[i] = (sh == 1) if sh != 0 else ((c0 - cl[i + 48] - FRICTION_XAU) > 0.0)
        if bh == 1 and sh != 1: y3[i] = 1
        elif sh == 1 and bh != 1: y3[i] = 2
        elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2
    y3_map[rr] = y3; bw_map[rr] = bw; sw_map[rr] = sw; bar_map[rr] = (tb, sb, ts, ss)

def eval_exec(df_s, sig, tb, sb, ts, ss, h=48, friction=FRICTION_XAU, in_r=False):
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
        net = rp - friction
        pnls.append(net / sd if in_r else net); i = ex + 1
    if not pnls: return dict(trades=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0)
    a = np.array(pnls); eq = np.cumsum(a); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    w_s = float(a[a > 0].sum()); l_s = float(-a[a <= 0].sum())
    return dict(trades=len(a), wr=100.0 * float((a > 0).mean()), pnl=float(a.sum()),
                pf=(w_s / l_s if l_s > 1e-9 else 99.0), dd=float(np.max(np.maximum(0.0, pk - eq))))

P_M = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
           max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
           colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)
P_B = dict(objective="binary", n_estimators=200, learning_rate=0.025,
           max_depth=4, num_leaves=14, min_child_samples=60, subsample=0.8, subsample_freq=1,
           colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)

def run_block(Xmat, tr_idx, te_idx, y3m=y3_map, bwm=bw_map, swm=sw_map, bm=bar_map, fric=FRICTION_XAU):
    Xtr = Xmat[tr_idx]; Xte = Xmat[te_idx]; y15 = y3m[1.5][tr_idx]
    ntr = len(tr_idx); fs = ntr // 4; oof = np.zeros((ntr, 3))
    for k in range(4):
        s, e = k * fs, (k + 1) * fs if k < 3 else ntr
        ti = [j for j in range(ntr) if j < max(0, s - 96) or j >= min(ntr, e + 96)]
        oof[s:e] = LGBMClassifier(**P_M, random_state=42).fit(Xtr[ti], y15[ti]).predict_proba(Xtr[s:e])
    m_full = LGBMClassifier(**P_M, random_state=42).fit(Xtr, y15)
    p_te = m_full.predict_proba(Xte)
    d_tr = np.where(oof[:, 1] - oof[:, 2] >= 0.08, 1, np.where(oof[:, 2] - oof[:, 1] >= 0.08, -1, 0))
    d_te = np.where(p_te[:, 1] - p_te[:, 2] >= 0.08, 1, np.where(p_te[:, 2] - p_te[:, 1] >= 0.08, -1, 0))
    Xmtr = np.column_stack([Xtr, oof, (d_tr == 1).astype(float)]); Xmte = np.column_stack([Xte, p_te, (d_te == 1).astype(float)])
    act = np.where(d_tr != 0)[0]
    ev_mat = np.zeros((len(te_idx), 3)); tp_s = {}; sl_s = {}
    for ri, rr in enumerate(rr_list):
        ym = np.where(d_tr == 1, bwm[rr][tr_idx].astype(int), np.where(d_tr == -1, swm[rr][tr_idx].astype(int), 0))
        pm = LGBMClassifier(**P_B, random_state=42).fit(Xmtr[act], ym[act]).predict_proba(Xmte)[:, 1]
        tb_e, sb_e, ts_e, ss_e = [arr[te_idx] for arr in bm[rr]]
        tpa = np.where(d_te == 1, tb_e, ts_e); sla = np.where(d_te == 1, sb_e, ss_e)
        tp_s[ri] = tpa; sl_s[ri] = sla
        ev_mat[:, ri] = pm * tpa - (1.0 - pm) * sla - fric
    bri = np.argmax(ev_mat, axis=1); bev = np.max(ev_mat, axis=1)
    return d_te, bev, np.choose(bri, [tp_s[r] for r in range(3)]), np.choose(bri, [sl_s[r] for r in range(3)])

print("=" * 100)
print("1. XAUUSD: STATIONARY INTRADAY REAL MACRO (5F) + LOWVOL CHOP GATE (GK>=0.75) + 10-DUMMY")
print("=" * 100)
mid24_i = base.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
gk_oos = base["GK_Vol_Ratio"].values[oo_i:]

# A. Stationary_Intra5 di Mid_2024 & 3Year_2023
for wname, st_i in [("3Year_2023", 0), ("Mid_2024", mid24_i)]:
    n_span = oo_i - st_i
    cuts = [st_i + int(n_span * r) for r in (0.45, 0.62, 0.79)] + [oo_i]
    Xmat = base[INTRA_FEATS].values.astype(float)
    r80, r80_chop = [], []
    for fi, ci in enumerate(cuts):
        ei = cuts[fi + 1] if fi + 1 < len(cuts) else len(base)
        d_te, bev, tpd, sld = run_block(Xmat, np.arange(st_i, ci - 96), np.arange(ci, ei))
        gk_f = base["GK_Vol_Ratio"].values[ci:ei]
        r80.append(eval_exec(base.iloc[ci:ei], np.where((d_te != 0) & (bev >= 0.80), d_te, 0), tpd, sld, tpd, sld))
        r80_chop.append(eval_exec(base.iloc[ci:ei], np.where((d_te != 0) & (bev >= 0.80) & (gk_f >= 0.75), d_te, 0), tpd, sld, tpd, sld))
    for lbl, lst in [("StationaryIntra5 EV>=0.80", r80), ("StationaryIntra5 +GK>=0.75", r80_chop)]:
        pnls = [round(r["pnl"], 1) for r in lst]
        o_r = lst[-1]
        print(f"  [{wname:10s} | {lbl:26s}] WFA={sum(x>0 for x in pnls)}/4+ {pnls} Agg={sum(r['trades'] for r in lst)}tr ${sum(r['pnl'] for r in lst):+.2f} | OOS={o_r['trades']}tr WR={o_r['wr']:.1f}% ${o_r['pnl']:+.2f} PF={o_r['pf']:.2f} DD=${o_r['dd']:.1f}")
    # CPCV 15-path EV>=0.80 (tanpa chop vs +GK>=0.75)
    g_sz = (oo_i - st_i) // 6
    groups = [(st_i + g * g_sz, st_i + (g + 1) * g_sz if g < 5 else oo_i) for g in range(6)]
    cp_raw, cp_ch = [], []
    for c1, c2 in itertools.combinations(range(6), 2):
        g1s, g1e = groups[c1]; g2s, g2e = groups[c2]
        tr_m = np.zeros(len(base), dtype=bool); tr_m[st_i:oo_i] = True
        tr_m[max(st_i, g1s-96):min(oo_i, g1e+96)] = False; tr_m[max(st_i, g2s-96):min(oo_i, g2e+96)] = False
        te_m = np.zeros(len(base), dtype=bool); te_m[g1s:g1e] = True; te_m[g2s:g2e] = True
        te_all = np.where(te_m)[0]
        d_te, bev, tpd, sld = run_block(Xmat, np.where(tr_m)[0], te_all)
        pm = {ix: k for k, ix in enumerate(te_all)}
        s1, s2 = 0.0, 0.0
        for gs, ge in (groups[c1], groups[c2]):
            si = [pm[ix] for ix in range(gs, ge)]; gk_g = base["GK_Vol_Ratio"].values[gs:ge]
            s1 += eval_exec(base.iloc[gs:ge], np.where((d_te[si]!=0)&(bev[si]>=0.80), d_te[si], 0), tpd[si], sld[si], tpd[si], sld[si])["pnl"]
            s2 += eval_exec(base.iloc[gs:ge], np.where((d_te[si]!=0)&(bev[si]>=0.80)&(gk_g>=0.75), d_te[si], 0), tpd[si], sld[si], tpd[si], sld[si])["pnl"]
        cp_raw.append(s1); cp_ch.append(s2)
    a1, a2 = np.array(cp_raw), np.array(cp_ch)
    print(f"    -> CPCV Raw      : {int((a1>0).sum()):2d}/15+ (PBO={(15-int((a1>0).sum()))/15*100:4.1f}%) Mean=${a1.mean():+6.1f} Min=${a1.min():+6.1f}")
    print(f"    -> CPCV +GK>=0.75: {int((a2>0).sum()):2d}/15+ (PBO={(15-int((a2>0).sum()))/15*100:4.1f}%) Mean=${a2.mean():+6.1f} Min=${a2.min():+6.1f}")

# B. 10-Dummy Zero-Overlap pada Mid_2024 Base_ProxyMacro vs StationaryIntra5 (+GK>=0.75)
print("\n  [10-Dummy Zero-Overlap Stress Test di XAUUSD OOS 5000 bar (Mid_2024)]:")
for ftag, fcols in [("Base_ProxyMacro", BASE_FEATS), ("StationaryIntra5", INTRA_FEATS)]:
    Xmat = base[fcols].values.astype(float)
    tr_i = np.arange(mid24_i, oo_i - 96); te_i = np.arange(oo_i, len(base))
    d_r, b_r, tp_r, sl_r = run_block(Xmat, tr_i, te_i)
    real_o = eval_exec(base.iloc[te_i], np.where((d_r!=0)&(b_r>=0.80)&(gk_oos>=0.75), d_r, 0), tp_r, sl_r, tp_r, sl_r)
    real_nc = eval_exec(base.iloc[te_i], np.where((d_r!=0)&(b_r>=0.80), d_r, 0), tp_r, sl_r, tp_r, sl_r)
    dum_pnls = []; rng = np.random.default_rng(777)
    n_tr_span = len(tr_i)
    for seed_k in range(10):
        sh = int(rng.integers(500, n_tr_span - 500))
        y3_d = {1.5: np.roll(y3_map[1.5][tr_i], sh)}
        # build temp sliced maps for run_block
        bw_d = {rr: np.roll(bw_map[rr][tr_i], sh) for rr in rr_list}
        sw_d = {rr: np.roll(sw_map[rr][tr_i], sh) for rr in rr_list}
        # wrap full length dummy arrays safely
        y3_f = {1.5: np.zeros(len(base), dtype=int)}; y3_f[1.5][tr_i] = y3_d[1.5]
        bw_f, sw_f = {}, {}
        for rr in rr_list:
            bw_f[rr] = np.zeros(len(base), dtype=bool); bw_f[rr][tr_i] = bw_d[rr]
            sw_f[rr] = np.zeros(len(base), dtype=bool); sw_f[rr][tr_i] = sw_d[rr]
        dd, bd, tpd, sld = run_block(Xmat, tr_i, te_i, y3m=y3_f, bwm=bw_f, swm=sw_f)
        dum_pnls.append(eval_exec(base.iloc[te_i], np.where((dd!=0)&(bd>=0.80)&(gk_oos>=0.75), dd, 0), tpd, sld, tpd, sld)["pnl"])
    da = np.array(dum_pnls)
    print(f"    {ftag:18s}: Real(noChop)=${real_nc['pnl']:+.2f} ({real_nc['trades']}tr, PF={real_nc['pf']:.2f}) | Real(+GK>=0.75)=${real_o['pnl']:+.2f} ({real_o['trades']}tr, PF={real_o['pf']:.2f}) | 10-Dummy Mean=${da.mean():+.2f} Min=${da.min():+.2f} Max=${da.max():+.2f} | Beat={int((real_o['pnl']>da).sum())}/10")

# --- USTEC TANPA YAHOO STEP FEATURES (BASE + INTRADAY MACRO) + CPCV & 10-DUMMY ---
print("\n" + "=" * 100)
print(f"2. USTEC (NASDAQ 100) TANPA YAHOO STEP FEATURES: 4-FOLD WFA + 15-PATH CPCV + 10-DUMMY (Spread={nas_hist_sp:.2f} pts)")
print("=" * 100)
nas_m15 = nas_m15[nas_m15.index <= nas_m15.index[-2]].copy()
nas_m15 = nas_m15[nas_m15.index >= max(nas_m15.index[0], df_dxy.index[0])]
dxy_n = pd.merge_asof(pd.DataFrame({"time": nas_m15.index}).sort_values("time"),
                      df_dxy.rename_axis("dt").reset_index().sort_values("dt"),
                      left_on="time", right_on="dt", direction="backward").set_index("time")[["open","high","low","close","tick_volume"]]
nb = rmp.extract_real_macro_features(nas_m15, df_h1=h1_nas, df_h4=nas_h4, df_dxy=dxy_n).copy()
nb = attach_intraday_macro5(nb, is_xau=False)
cn = nb["close"].astype(float); on = nb["open"].astype(float); hn = nb["high"].astype(float); ln = nb["low"].astype(float)
atr_n = np.maximum(nb["ATR_Pct"].astype(float) * cn, 1e-6)
swl8 = ln.rolling(8, min_periods=1).min(); swh8 = hn.rolling(8, min_periods=1).max()
zsl_b = np.clip((cn - swl8) + 0.30 * atr_n, 0.80 * atr_n, 2.2 * atr_n)
zsl_s = np.clip((swh8 - cn) + 0.30 * atr_n, 0.80 * atr_n, 2.2 * atr_n)
nb["Zone_SL_Buy"] = zsl_b / cn * 100.0; nb["Zone_SL_Sell"] = zsl_s / cn * 100.0
nb = pdl.add_human_trader_pov_features(nb)
NAS_FEATS = [col for col in list(dict.fromkeys(BASE_FEATS + ["Macro_USOIL_Ret4H", "Macro_USTEC_Ret4H", "Macro_NAS_SPX_Spread4H"])) if col in nb.columns]
for col in NAS_FEATS:
    nb[col] = nb[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)

oo_n = len(nb) - 5000
cln, hin, lon = cn.values, hn.values, ln.values
y3n = {}; bwn = {}; swn = {}; bmn = {}
for rr in rr_list:
    sb = zsl_b.values; ss = zsl_s.values
    tb = np.maximum(sb * rr, 1.0 * atr_n.values); ts = np.maximum(ss * rr, 1.0 * atr_n.values)
    y3 = np.zeros(len(cln), dtype=int); bw = np.zeros(len(cln), dtype=bool); sw = np.zeros(len(cln), dtype=bool)
    for i in range(len(cln) - 48):
        c0 = cln[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, 49):
            if lon[i + k] <= c0 - sb[i]: bh = -1; bk = k; break
            if hin[i + k] >= c0 + tb[i]: bh =  1; bk = k; break
        for k in range(1, 49):
            if hin[i + k] >= c0 + ss[i]: sh = -1; sk = k; break
            if lon[i + k] <= c0 - ts[i]: sh =  1; sk = k; break
        bw[i] = (bh == 1) if bh != 0 else ((cln[i + 48] - c0 - nas_hist_sp) > 0.0)
        sw[i] = (sh == 1) if sh != 0 else ((c0 - cln[i + 48] - nas_hist_sp) > 0.0)
        if bh == 1 and sh != 1: y3[i] = 1
        elif sh == 1 and bh != 1: y3[i] = 2
        elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2
    y3n[rr] = y3; bwn[rr] = bw; swn[rr] = sw; bmn[rr] = (tb, sb, ts, ss)

Xnas = nb[NAS_FEATS].values.astype(float)
cuts_n = [int(oo_n * r) for r in (0.45, 0.62, 0.79)] + [oo_n]
nas_wfa_r = []; oos_n = None
for fi, ci in enumerate(cuts_n):
    ei = cuts_n[fi + 1] if fi + 1 < len(cuts_n) else len(nb)
    d_te, bev, tpd, sld = run_block(Xnas, np.arange(0, ci - 96), np.arange(ci, ei), y3m=y3n, bwm=bwn, swm=swn, bm=bmn, fric=nas_hist_sp)
    ev_atr = bev / np.maximum(atr_n.values[ci:ei], 1.0)
    res_f = eval_exec(nb.iloc[ci:ei], np.where((d_te != 0) & (ev_atr >= 0.10), d_te, 0), tpd, sld, tpd, sld, friction=nas_hist_sp, in_r=True)
    nas_wfa_r.append(round(res_f["pnl"], 1))
    if fi == len(cuts_n) - 1: oos_n = res_f
print(f"  [USTEC Base+IntraMacro] WFA(R)={nas_wfa_r} ({sum(x>0 for x in nas_wfa_r)}/4+, Sum={sum(nas_wfa_r):+.1f}R) | OOS={oos_n['trades']}tr WR={oos_n['wr']:.1f}% Net={oos_n['pnl']:+.1f}R PF={oos_n['pf']:.2f} DD={oos_n['dd']:.1f}R")

# CPCV 15-path USTEC
gsz_n = oo_n // 6
gn_list = [(g * gsz_n, (g + 1) * gsz_n if g < 5 else oo_n) for g in range(6)]
cp_nas = []
for c1, c2 in itertools.combinations(range(6), 2):
    g1s, g1e = gn_list[c1]; g2s, g2e = gn_list[c2]
    tr_m = np.zeros(len(nb), dtype=bool); tr_m[:oo_n] = True
    tr_m[max(0, g1s-96):min(oo_n, g1e+96)] = False; tr_m[max(0, g2s-96):min(oo_n, g2e+96)] = False
    te_m = np.zeros(len(nb), dtype=bool); te_m[g1s:g1e] = True; te_m[g2s:g2e] = True
    te_all = np.where(te_m)[0]
    d_te, bev, tpd, sld = run_block(Xnas, np.where(tr_m)[0], te_all, y3m=y3n, bwm=bwn, swm=swn, bm=bmn, fric=nas_hist_sp)
    pm = {ix: k for k, ix in enumerate(te_all)}
    sr = 0.0
    for gs, ge in (gn_list[c1], gn_list[c2]):
        si = [pm[ix] for ix in range(gs, ge)]
        eva = bev[si] / np.maximum(atr_n.values[gs:ge], 1.0)
        sr += eval_exec(nb.iloc[gs:ge], np.where((d_te[si]!=0)&(eva>=0.10), d_te[si], 0), tpd[si], sld[si], tpd[si], sld[si], friction=nas_hist_sp, in_r=True)["pnl"]
    cp_nas.append(sr)
an = np.array(cp_nas)
print(f"    -> USTEC CPCV 15-Path: {int((an>0).sum()):2d}/15+ (PBO={(15-int((an>0).sum()))/15*100:4.1f}%) | Mean={an.mean():+.1f}R Min={an.min():+.1f}R Max={an.max():+.1f}R")

# 10-Dummy USTEC OOS
dum_n = []; rng = np.random.default_rng(777)
tr_in = np.arange(0, oo_n - 96); te_in = np.arange(oo_n, len(nb))
for _ in range(10):
    sh = int(rng.integers(500, len(tr_in) - 500))
    y3_f = {1.5: np.zeros(len(nb), dtype=int)}; y3_f[1.5][tr_in] = np.roll(y3n[1.5][tr_in], sh)
    bw_f = {rr: np.zeros(len(nb), dtype=bool) for rr in rr_list}
    sw_f = {rr: np.zeros(len(nb), dtype=bool) for rr in rr_list}
    for rr in rr_list:
        bw_f[rr][tr_in] = np.roll(bwn[rr][tr_in], sh); sw_f[rr][tr_in] = np.roll(swn[rr][tr_in], sh)
    dd, bd, tpd, sld = run_block(Xnas, tr_in, te_in, y3m=y3_f, bwm=bw_f, swm=sw_f, bm=bmn, fric=nas_hist_sp)
    eva = bd / np.maximum(atr_n.values[te_in], 1.0)
    dum_n.append(eval_exec(nb.iloc[te_in], np.where((dd!=0)&(eva>=0.10), dd, 0), tpd, sld, tpd, sld, friction=nas_hist_sp, in_r=True)["pnl"])
dn = np.array(dum_n)
print(f"    -> USTEC 10-Dummy OOS: Real={oos_n['pnl']:+.1f}R vs Dummy Mean={dn.mean():+.1f}R Max={dn.max():+.1f}R | Beat={int((oos_n['pnl']>dn).sum())}/10")
print(f"\nCompleted in {time.time()-t0:.1f}s.")

