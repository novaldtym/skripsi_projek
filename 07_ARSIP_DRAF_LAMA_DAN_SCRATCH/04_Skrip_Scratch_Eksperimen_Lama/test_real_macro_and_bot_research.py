"""
Riset Lanjutan User Points 2 & 3:
1) Mengganti / memperkaya fitur makroekonomi proxy dengan DATA MAKROEKONOMI & INTERMARKET RIIL (100% Kausal):
   - Yahoo Finance Harian (strictly t+1 day 00:00 UTC release, NO future close leak!):
     ^TNX (US 10Y Yield), ^IRX (3M T-Bill -> Yield Curve Slope), ^VIX (Fear Index), TIP (Real Inflation Bond).
   - MT5 H1 Tertutup (strictly h_open + 1h <= m15_open, nol internet risk saat live!):
     XAGUSD (Gold/Silver Ratio Z & Divergence), USOIL (WTI Inflation Impulse), USTEC (Equity Risk-On).
2) Uji Ablasi Kausal: Apakah Real Macro benar-benar menaikkan ZoneLGBM_DynRR di OOS, 4-Fold WFA, 15-Path CPCV, & 10 Dummy?
   (Membandingkan Baseline vs Plus Real Macro di 3Year_2023 & Mid_2024, dengan Zone-SL berbasis ATR + LowVol Chop Gate!)
3) Uji serius aset alternatif USTEC (Nasdaq 100) memakai arsitektur lengkap ZoneLGBM_DynRR + Real Macro (^TNX, ^VIX, US500).
"""
import os, sys, time, itertools, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE); sys.path.insert(0, os.path.join(BASE, "scratch"))

import numpy as np, pandas as pd, MetaTrader5 as mt5, yfinance as yf
from lightgbm import LGBMClassifier
import real_macro_pipeline as rmp
import pov_and_dl_module as pdl

t0 = time.time()
FRICTION_XAU = 0.35

# ==============================================================================
# 1. TARIK DATA MT5 & REAL MACRO YFINANCE (KAUSAL MURNI)
# ==============================================================================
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

# Tarik juga data USTEC M15 untuk evaluasi serius aset #2 (Nasdaq 100)
nas_m15 = to_df(mt5.copy_rates_from_pos("USTEC", mt5.TIMEFRAME_M15, 0, 56000))
nas_h4  = to_df(mt5.copy_rates_from_pos("USTEC", mt5.TIMEFRAME_H4,  0, 5000))
nas_si  = mt5.symbol_info("USTEC")
nas_hist_sp = float(np.median(nas_m15["spread"].values[-5000:]) * nas_si.point)
mt5.shutdown()

yf_raw = yf.download("^TNX ^IRX ^VIX TIP", start="2023-01-01", interval="1d", progress=False)["Close"].ffill()
yf_df = pd.DataFrame({
    "Macro_US10Y": yf_raw["^TNX"],
    "Macro_US3M":  yf_raw["^IRX"],
    "Macro_VIX":   yf_raw["^VIX"],
    "Macro_TIP":   yf_raw["TIP"],
}).dropna().copy()
yf_df["Macro_US10Y_Chg5D"]     = yf_df["Macro_US10Y"].diff(5).fillna(0.0)
yf_df["Macro_YieldCurve_10Y3M"] = (yf_df["Macro_US10Y"] - yf_df["Macro_US3M"]).fillna(0.0)
yf_df["Macro_VIX_Ratio20"]     = (yf_df["Macro_VIX"] / np.maximum(yf_df["Macro_VIX"].rolling(20, min_periods=5).mean(), 1.0)).fillna(1.0)
yf_df["Macro_TIP_Ret5D"]       = yf_df["Macro_TIP"].pct_change(5).fillna(0.0) * 100.0
# STRICT ANTI-LEAKAGE: candle harian tanggal D (US Close ~21:00 UTC) baru boleh dibaca mulai D + 1 hari pukul 00:00 UTC!
yf_df.index = pd.to_datetime(yf_df.index).tz_localize(None) + pd.Timedelta(days=1)

def align_h1_closed(m15_idx, h1_df, col_prefix):
    h = h1_df.copy()
    h["ret_4h"] = h["close"].pct_change(4).fillna(0.0) * 100.0
    h["avail_time"] = h.index + pd.Timedelta(hours=1)
    src = h[["avail_time", "close", "ret_4h"]].rename(columns={"close": f"{col_prefix}_c", "ret_4h": f"{col_prefix}_ret4h"}).sort_values("avail_time")
    al = pd.merge_asof(pd.DataFrame({"time": m15_idx}).sort_values("time"), src, left_on="time", right_on="avail_time", direction="backward").set_index("time")
    return al[[f"{col_prefix}_c", f"{col_prefix}_ret4h"]].ffill().fillna(0.0)

def attach_real_macro(df_m, is_xau=True):
    idx_df = pd.DataFrame({"time": df_m.index}).sort_values("time")
    # 1. YFinance daily macro (t+1d causal)
    ym = pd.merge_asof(idx_df, yf_df.rename_axis("dt").reset_index().sort_values("dt"),
                       left_on="time", right_on="dt", direction="backward").set_index("time")
    for c in ["Macro_US10Y", "Macro_US10Y_Chg5D", "Macro_YieldCurve_10Y3M", "Macro_VIX", "Macro_VIX_Ratio20", "Macro_TIP_Ret5D"]:
        df_m[c] = ym[c].ffill().fillna(0.0)
    # 2. MT5 H1 intermarket (strictly closed h1 + 1h)
    xag_a = align_h1_closed(df_m.index, h1_xag, "XAG")
    oil_a = align_h1_closed(df_m.index, h1_oil, "OIL")
    nas_a = align_h1_closed(df_m.index, h1_nas, "NAS")
    spx_a = align_h1_closed(df_m.index, h1_spx, "SPX")
    df_m["Macro_USOIL_Ret4H"] = oil_a["OIL_ret4h"]
    df_m["Macro_USTEC_Ret4H"] = nas_a["NAS_ret4h"]
    df_m["Macro_NAS_SPX_Spread4H"] = nas_a["NAS_ret4h"] - spx_a["SPX_ret4h"]
    if is_xau:
        gsr = df_m["close"] / np.maximum(xag_a["XAG_c"], 1e-6)
        gsr_ma = gsr.rolling(192, min_periods=24).mean().bfill()
        gsr_sd = gsr.rolling(192, min_periods=24).std().fillna(1.0) + 1e-6
        df_m["Macro_GoldSilver_Z"] = np.clip((gsr - gsr_ma) / gsr_sd, -4.0, 4.0)
        xau_r4 = df_m["close"].pct_change(16).fillna(0.0) * 100.0
        df_m["Macro_XAU_XAG_Div4H"] = np.clip(xau_r4 - xag_a["XAG_ret4h"], -5.0, 5.0)
    else:
        df_m["Macro_GoldSilver_Z"] = 0.0
        df_m["Macro_XAU_XAG_Div4H"] = 0.0
    return df_m

REAL_MACRO_11 = [
    "Macro_US10Y", "Macro_US10Y_Chg5D", "Macro_YieldCurve_10Y3M", "Macro_VIX",
    "Macro_VIX_Ratio20", "Macro_TIP_Ret5D", "Macro_USOIL_Ret4H",
    "Macro_USTEC_Ret4H", "Macro_NAS_SPX_Spread4H", "Macro_GoldSilver_Z", "Macro_XAU_XAG_Div4H"
]

# ==============================================================================
# 2. FEATURE PIPELINE (XAUUSD)
# ==============================================================================
oos_start_ts = df_m15.index[-5000]
df_m15 = df_m15[df_m15.index <= df_m15.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], df_dxy.index[0])]
dxy_al = pd.merge_asof(pd.DataFrame({"time": df_m15.index}).sort_values("time"),
                       df_dxy.rename_axis("dt").reset_index().sort_values("dt"),
                       left_on="time", right_on="dt", direction="backward").set_index("time")[["open","high","low","close","tick_volume"]]

base = rmp.extract_real_macro_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=dxy_al).copy()
base = attach_real_macro(base, is_xau=True)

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
# Hybrid Zone-SL adaptif ATR (tanpa bias 2023 tapi tetap tahan wick 2026)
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
REAL_FEATS = BASE_FEATS + REAL_MACRO_11
for col in REAL_FEATS:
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

def eval_exec(df_s, sig, tb, sb, ts, ss, h=48, friction=FRICTION_XAU):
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

P_M = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
           max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
           colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)
P_B = dict(objective="binary", n_estimators=200, learning_rate=0.025,
           max_depth=4, num_leaves=14, min_child_samples=60, subsample=0.8, subsample_freq=1,
           colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)

def run_block(Xmat, tr_idx, te_idx):
    Xtr = Xmat[tr_idx]; Xte = Xmat[te_idx]; y15 = y3_map[1.5][tr_idx]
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
    ev_mat = np.zeros((len(te_idx), 3)); tp_s = {}; sl_s = {}; stage2_mods = []
    for ri, rr in enumerate(rr_list):
        ym = np.where(d_tr == 1, bw_map[rr][tr_idx].astype(int), np.where(d_tr == -1, sw_map[rr][tr_idx].astype(int), 0))
        bm = LGBMClassifier(**P_B, random_state=42).fit(Xmtr[act], ym[act])
        stage2_mods.append(bm)
        pm = bm.predict_proba(Xmte)[:, 1]
        tb_e, sb_e, ts_e, ss_e = [arr[te_idx] for arr in bar_map[rr]]
        tpa = np.where(d_te == 1, tb_e, ts_e); sla = np.where(d_te == 1, sb_e, ss_e)
        tp_s[ri] = tpa; sl_s[ri] = sla
        ev_mat[:, ri] = pm * tpa - (1.0 - pm) * sla - FRICTION_XAU
    bri = np.argmax(ev_mat, axis=1); bev = np.max(ev_mat, axis=1)
    return d_te, bev, np.choose(bri, [tp_s[r] for r in range(3)]), np.choose(bri, [sl_s[r] for r in range(3)]), (m_full, stage2_mods)

print("=" * 105)
print(f"UJIAN ABLASI MAKRO RIIL (BASE={len(BASE_FEATS)}F vs PLUS REAL MACRO={len(REAL_FEATS)}F) DI XAUUSD ZoneLGBM_DynRR")
print("=" * 105)

mid24_i = base.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
best_gain_info = None
for wname, st_i in [("3Year_2023", 0), ("Mid_2024", mid24_i)]:
    n_span = oo_i - st_i
    cuts = [st_i + int(n_span * r) for r in (0.45, 0.62, 0.79)] + [oo_i]
    for ftag, fcols in [("Base_ProxyMacro", BASE_FEATS), ("Plus_RealMacro11", REAL_FEATS)]:
        Xmat = base[fcols].values.astype(float)
        res_40, res_80 = [], []
        last_mods = None
        for fi, ci in enumerate(cuts):
            ei = cuts[fi + 1] if fi + 1 < len(cuts) else len(base)
            tr_i = np.arange(st_i, ci - 96); te_i = np.arange(ci, ei)
            d_te, bev, tpd, sld, mods = run_block(Xmat, tr_i, te_i)
            last_mods = mods
            sub_df = base.iloc[te_i]
            res_40.append(eval_exec(sub_df, np.where((d_te != 0) & (bev >= 0.40), d_te, 0), tpd, sld, tpd, sld))
            res_80.append(eval_exec(sub_df, np.where((d_te != 0) & (bev >= 0.80), d_te, 0), tpd, sld, tpd, sld))
        for thr_lbl, lst in [("EV>=0.40", res_40), ("EV>=0.80", res_80)]:
            pnls = [round(r["pnl"], 1) for r in lst]
            pos = sum(x > 0 for x in pnls); agg_tr = sum(r["trades"] for r in lst); agg_net = sum(r["pnl"] for r in lst)
            o_r = lst[-1]
            print(f"  [{wname:10s} | {ftag:16s} | {thr_lbl}] WFA={pos}/4+ {pnls} Agg={agg_tr}tr ${agg_net:+.2f} | OOS={o_r['trades']}tr WR={o_r['wr']:.1f}% ${o_r['pnl']:+.2f} PF={o_r['pf']:.2f} DD=${o_r['dd']:.1f}")
        if ftag == "Plus_RealMacro11" and wname == "Mid_2024":
            # Catat gain fitur makro riil pada Stage-1
            gn = last_mods[0].booster_.feature_importance(importance_type="gain")
            tot_g = float(np.sum(gn)) + 1e-9
            best_gain_info = [(fcols[i], float(gn[i]) / tot_g * 100.0) for i in range(len(fcols)) if fcols[i] in REAL_MACRO_11]

        # 15-Path CPCV
        g_sz = (oo_i - st_i) // 6
        groups = [(st_i + g * g_sz, st_i + (g + 1) * g_sz if g < 5 else oo_i) for g in range(6)]
        cp_80 = []
        for c1, c2 in itertools.combinations(range(6), 2):
            g1s, g1e = groups[c1]; g2s, g2e = groups[c2]
            tr_mask = np.zeros(len(base), dtype=bool); tr_mask[st_i:oo_i] = True
            tr_mask[max(st_i, g1s - 96):min(oo_i, g1e + 96)] = False
            tr_mask[max(st_i, g2s - 96):min(oo_i, g2e + 96)] = False
            te_mask = np.zeros(len(base), dtype=bool); te_mask[g1s:g1e] = True; te_mask[g2s:g2e] = True
            tr_i = np.where(tr_mask)[0]; te_i_all = np.where(te_mask)[0]
            d_te, bev, tpd, sld, _ = run_block(Xmat, tr_i, te_i_all)
            pm = {ix: k for k, ix in enumerate(te_i_all)}
            s80 = 0.0
            for gs, ge in (groups[c1], groups[c2]):
                sl_i = [pm[ix] for ix in range(gs, ge)]
                s80 += eval_exec(base.iloc[gs:ge], np.where((d_te[sl_i] != 0) & (bev[sl_i] >= 0.80), d_te[sl_i], 0), tpd[sl_i], sld[sl_i], tpd[sl_i], sld[sl_i])["pnl"]
            cp_80.append(s80)
        arr = np.array(cp_80); np_ = int((arr > 0).sum())
        print(f"    -> CPCV EV>=0.80: {np_:2d}/15+ (PBO={(15-np_)/15*100:4.1f}%) | Mean=${arr.mean():+6.1f} Min=${arr.min():+6.1f} Max=${arr.max():+6.1f}")

if best_gain_info:
    print("\n  [Kontribusi Gain Real Macro 11 Fitur di Stage-1 Mid_2024]:")
    for fn, pct in sorted(best_gain_info, key=lambda x: -x[1]):
        print(f"    {fn:25s}: {pct:.2f}%")

# ==============================================================================
# 3. UJI SERIUS USTEC (NASDAQ 100) DENGAN ZONE-SL + REAL MACRO + DYN-RR
# ==============================================================================
print("\n" + "=" * 105)
print(f"UJI SERIUS ASET KEDUA: USTEC (NASDAQ 100) ZoneLGBM_DynRR + REAL MACRO (Spread riil={nas_hist_sp:.2f} pts)")
print("=" * 105)
nas_m15 = nas_m15[nas_m15.index <= nas_m15.index[-2]].copy()
nas_m15 = nas_m15[nas_m15.index >= max(nas_m15.index[0], df_dxy.index[0])]
dxy_n = pd.merge_asof(pd.DataFrame({"time": nas_m15.index}).sort_values("time"),
                      df_dxy.rename_axis("dt").reset_index().sort_values("dt"),
                      left_on="time", right_on="dt", direction="backward").set_index("time")[["open","high","low","close","tick_volume"]]
nb = rmp.extract_real_macro_features(nas_m15, df_h1=h1_nas, df_h4=nas_h4, df_dxy=dxy_n).copy()
nb = attach_real_macro(nb, is_xau=False)
cn = nb["close"].astype(float); hn = nb["high"].astype(float); ln = nb["low"].astype(float)
atr_n = np.maximum(nb["ATR_Pct"].astype(float) * cn, 1e-6)
swl8 = ln.rolling(8, min_periods=1).min(); swh8 = hn.rolling(8, min_periods=1).max()
zsl_b = np.clip((cn - swl8) + 0.30 * atr_n, 0.80 * atr_n, 2.2 * atr_n)
zsl_s = np.clip((swh8 - cn) + 0.30 * atr_n, 0.80 * atr_n, 2.2 * atr_n)
nb["Zone_SL_Buy"] = zsl_b / cn * 100.0; nb["Zone_SL_Sell"] = zsl_s / cn * 100.0
nb = pdl.add_human_trader_pov_features(nb)
NAS_FEATS = [col for col in REAL_FEATS if col in nb.columns and col != "ATR_14"]
for col in NAS_FEATS:
    nb[col] = nb[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)

oo_n = len(nb) - 5000
cln, hin, lon = cn.values, hn.values, ln.values
y3n_m = {}; bwn_m = {}; swn_m = {}; bn_m = {}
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
    y3n_m[rr] = y3; bwn_m[rr] = bw; swn_m[rr] = sw; bn_m[rr] = (tb, sb, ts, ss)

Xnas = nb[NAS_FEATS].values.astype(float)
cuts_n = [int(oo_n * r) for r in (0.45, 0.62, 0.79)] + [oo_n]
nas_wfa_r = []; oos_n_stats = None
for fi, ci in enumerate(cuts_n):
    ei = cuts_n[fi + 1] if fi + 1 < len(cuts_n) else len(nb)
    tr_i = np.arange(0, ci - 96); te_i = np.arange(ci, ei)
    Xtr, Xte, y15 = Xnas[tr_i], Xnas[te_i], y3n_m[1.5][tr_i]
    ntr = len(tr_i); fs = ntr // 4; oof = np.zeros((ntr, 3))
    for k in range(4):
        s, e = k * fs, (k + 1) * fs if k < 3 else ntr
        ti = [j for j in range(ntr) if j < max(0, s - 96) or j >= min(ntr, e + 96)]
        oof[s:e] = LGBMClassifier(**P_M, random_state=42).fit(Xtr[ti], y15[ti]).predict_proba(Xtr[s:e])
    p_te = LGBMClassifier(**P_M, random_state=42).fit(Xtr, y15).predict_proba(Xte)
    d_tr = np.where(oof[:, 1] - oof[:, 2] >= 0.08, 1, np.where(oof[:, 2] - oof[:, 1] >= 0.08, -1, 0))
    d_te = np.where(p_te[:, 1] - p_te[:, 2] >= 0.08, 1, np.where(p_te[:, 2] - p_te[:, 1] >= 0.08, -1, 0))
    Xmtr = np.column_stack([Xtr, oof, (d_tr == 1).astype(float)]); Xmte = np.column_stack([Xte, p_te, (d_te == 1).astype(float)])
    act = np.where(d_tr != 0)[0]; ev_mat = np.zeros((len(te_i), 3)); tp_s = {}; sl_s = {}
    for ri, rr in enumerate(rr_list):
        ym = np.where(d_tr == 1, bwn_m[rr][tr_i].astype(int), np.where(d_tr == -1, swn_m[rr][tr_i].astype(int), 0))
        pm = LGBMClassifier(**P_B, random_state=42).fit(Xmtr[act], ym[act]).predict_proba(Xmte)[:, 1]
        tb_e, sb_e, ts_e, ss_e = [arr[te_i] for arr in bn_m[rr]]
        tpa = np.where(d_te == 1, tb_e, ts_e); sla = np.where(d_te == 1, sb_e, ss_e)
        tp_s[ri] = tpa; sl_s[ri] = sla
        ev_mat[:, ri] = pm * tpa - (1.0 - pm) * sla - nas_hist_sp
    bri = np.argmax(ev_mat, axis=1); bev = np.max(ev_mat, axis=1)
    tpd = np.choose(bri, [tp_s[r] for r in range(3)]); sld = np.choose(bri, [sl_s[r] for r in range(3)])
    # Pakai EV ter-skala ATR >= 0.10*ATR agar adil dengan poin USTEC (~43 pts)
    ev_atr = bev / np.maximum(atr_n.values[te_i], 1.0)
    sig = np.where((d_te != 0) & (ev_atr >= 0.10), d_te, 0)
    pnls_r = []; ii = 0; nc = len(te_i); c_s, h_s, l_s = cln[te_i], hin[te_i], lon[te_i]
    while ii < nc - 1:
        s = sig[ii]
        if s == 0: ii += 1; continue
        en = c_s[ii]; td = tpd[ii]; sd = sld[ii]; end = min(nc - 1, ii + 48); ex = end
        rp = (c_s[end] - en) if s == 1 else (en - c_s[end])
        for j in range(ii + 1, end + 1):
            if s == 1:
                if l_s[j] <= en - sd: rp = -sd; ex = j; break
                if h_s[j] >= en + td: rp =  td; ex = j; break
            else:
                if h_s[j] >= en + sd: rp = -sd; ex = j; break
                if l_s[j] <= en - td: rp =  td; ex = j; break
        pnls_r.append((rp - nas_hist_sp) / sd); ii = ex + 1
    ar = np.array(pnls_r) if pnls_r else np.array([0.0])
    nas_wfa_r.append(round(float(ar.sum()), 1))
    if fi == len(cuts_n) - 1:
        gw = float(ar[ar > 0].sum()); gl = float(-ar[ar <= 0].sum())
        oos_n_stats = (len(ar), float((ar > 0).mean()) * 100.0, float(ar.sum()), gw / gl if gl > 1e-9 else 99.0)

print(f"  [USTEC ZoneLGBM_DynRR] 4-Fold WFA(R)={nas_wfa_r} ({sum(x>0 for x in nas_wfa_r)}/4+, Sum={sum(nas_wfa_r):+.1f}R) | OOS={oos_n_stats[0]}tr WR={oos_n_stats[1]:.1f}% Net={oos_n_stats[2]:+.1f}R PF={oos_n_stats[3]:.2f}")
print(f"\nCompleted in {time.time()-t0:.1f}s.")

