"""
Eksperimen Empiris Q1 (Reverse Psycho: Flip + TP $6.50 / SL $8.50) & Q5 (Efek Tanpa SL / MAE pada Modal $500)
Menguji pada:
  A) Transaksi RIIL Magic 155701 (PRO) di Exness selama 7 hari terakhir (Nov 5 - Nov 12, 2026) via M1 bar presisi
  B) Sinyal Model V21 / OLD_V23_1108 / NEW_V23_1111 selama 7 hari terakhir DAN 76.5 hari OOS (5000 bar)
  C) Analisis MAE (seberapa sering kena SL -$6.50 padahal arahnya benar & seberapa dalam floating minusnya jika Tanpa SL)
"""
import os, sys, warnings, datetime, joblib
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE)

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
import real_macro_pipeline as rmp

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
FRICTION = 0.35

ok = mt5.initialize(path=MT5_PATH)
assert ok, f"MT5 init failed: {mt5.last_error()}"
sym = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")

# Tarik M1 untuk presisi 7 hari terakhir, dan M15/H1/H4/DXY untuk 76.5 hari OOS
df_m1  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M1, 0, 12000))
df_m15 = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 12000))
df_h1  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 4000))
df_h4  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 1500))
df_dxy = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 12000))
deals  = mt5.history_deals_get(datetime.datetime(2026, 11, 4, 17, 0), datetime.datetime(2026, 11, 13, 0, 0))
mt5.shutdown()

dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

df_feat = rmp.extract_real_macro_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=dxy_al).copy()
oos_df = df_feat.iloc[-5001:-1].copy()
wk_start = pd.Timestamp("2026-11-05 00:00:00")
wk_df = oos_df[oos_df.index >= wk_start].copy()

print(f"OOS exact span: {oos_df.index[0]} .. {oos_df.index[-1]} ({len(oos_df)} bars, {(oos_df.index[-1]-oos_df.index[0]).total_seconds()/86400:.2f} cal days)")
print(f"7-day span    : {wk_df.index[0]} .. {wk_df.index[-1]} ({len(wk_df)} bars)")

# ==============================================================================
# PART A: Re-simulasi Posisi RIIL Magic 155701 (PRO) & 123242 di 7 Hari Terakhir
# ==============================================================================
d_df = pd.DataFrame([d._asdict() for d in deals])
d_df["dt"] = pd.to_datetime(d_df["time"], unit="s")
d_df = d_df[d_df["symbol"].str.contains("XAU", na=False)].sort_values("dt")

def sim_m1_from(ts_open, entry_p, direction, tp, sl, max_bars=1440):
    sub = df_m1[df_m1.index > ts_open].iloc[:max_bars]
    if len(sub) == 0:
        return None
    hi = sub["high"].values; lo = sub["low"].values; cl = sub["close"].values
    mae = 0.0; mfe = 0.0; hit = "TIME"; pnl = 0.0; ex_bars = len(sub)
    for k in range(len(sub)):
        if direction == 1:
            mae = min(mae, lo[k] - entry_p)
            mfe = max(mfe, hi[k] - entry_p)
            if sl is not None and lo[k] <= entry_p - sl:
                hit = "SL"; pnl = -sl - FRICTION; ex_bars = k + 1; break
            if hi[k] >= entry_p + tp:
                hit = "TP"; pnl = tp - FRICTION; ex_bars = k + 1; break
        else:
            mae = min(mae, entry_p - hi[k])
            mfe = max(mfe, entry_p - lo[k])
            if sl is not None and hi[k] >= entry_p + sl:
                hit = "SL"; pnl = -sl - FRICTION; ex_bars = k + 1; break
            if lo[k] <= entry_p - tp:
                hit = "TP"; pnl = tp - FRICTION; ex_bars = k + 1; break
    if hit == "TIME":
        pnl = ((cl[-1] - entry_p) if direction == 1 else (entry_p - cl[-1])) - FRICTION
    return dict(hit=hit, pnl=pnl, bars=ex_bars, mae=mae, mfe=mfe)

print("\n" + "=" * 95)
print("PART A: EKSPERIMEN GILA (REVERSE PSYCHO) & TANPA-SL PADA TRADE RIIL PRO 7 HARI TERAKHIR")
print("=" * 95)
for magic_no, label in [(155701, "PRO (Magic 155701)"), (123242, "SKRIPSI (Magic 123242)")]:
    opens = d_df[(d_df["magic"] == magic_no) & (d_df["entry"] == 0)].copy()
    closes = d_df[(d_df["magic"] == magic_no) & (d_df["entry"] == 1)].copy()
    real_net = closes["profit"].sum()
    rev_pnls = []; rev_hits = []; norm_sim = []; nosl_pnls = []; nosl_maes = []; sl_recover_hrs = []
    for _, row in opens.iterrows():
        # direction MT5: 0 = BUY, 1 = SELL
        d_orig = 1 if row["type"] == 0 else -1
        d_rev = -d_orig
        ep = float(row["price"]); ts = row["dt"]
        r_rev = sim_m1_from(ts, ep, d_rev, tp=6.5, sl=8.5, max_bars=120) # 2h window / until hit
        if r_rev is not None:
            rev_pnls.append(r_rev["pnl"]); rev_hits.append(r_rev["hit"])
        r_norm = sim_m1_from(ts, ep, d_orig, tp=8.5, sl=6.5, max_bars=4320) # up to 3d
        r_nosl = sim_m1_from(ts, ep, d_orig, tp=8.5, sl=None, max_bars=4320) # no SL up to 3 trading days
        if r_nosl is not None and r_norm is not None:
            nosl_pnls.append(r_nosl["pnl"]); nosl_maes.append(r_nosl["mae"])
            if r_norm["hit"] == "SL" and r_nosl["hit"] == "TP":
                sl_recover_hrs.append(r_nosl["bars"] / 60.0)
    rev_arr = np.array(rev_pnls)
    rw = int((rev_arr > 0).sum()); rl = int((rev_arr <= 0).sum())
    print(f"  [{label}]")
    print(f"    Riil MT5 Asli           : {len(closes):2d} closed trades | Net Real = ${real_net:+6.2f}")
    print(f"    Reverse Psycho (+6.5/-8.5): {len(rev_arr):2d} trades | {rw}W/{rl}L (WR={rw/max(len(rev_arr),1)*100:4.1f}%) | Net = ${rev_arr.sum():+6.2f}")
    if nosl_pnls:
        na = np.array(nosl_pnls); ma = np.array(nosl_maes)
        print(f"    Tanpa SL (TP +8.5, max 3h): {len(na):2d} trades | TP_hit={int((na>0).sum())}/{len(na)} | Net=${na.sum():+6.2f} | Worst Floating MAE=${ma.min():+6.2f}")
        if sl_recover_hrs:
            print(f"      -> Trade yg kena SL -$6.50 lalu akhirnya balik ke TP +$8.50: {len(sl_recover_hrs)} trade, waktu tunggu median={np.median(sl_recover_hrs):.1f} jam (max={max(sl_recover_hrs):.1f} jam)")

# ==============================================================================
# PART B: Simulasi Model (V21, OLD_V23_1108, NEW_V23_1111) pada 7 Hari & 76.5 Hari OOS
# ==============================================================================
def eval_m15_strategy(df_in, sig, tp, sl, h=75, reverse=False, no_sl=False):
    cl = df_in["close"].values.astype(float); hi = df_in["high"].values.astype(float); lo = df_in["low"].values.astype(float)
    n = len(cl); pnls = []; maes = []; hits = []; wait_bars = []
    i = 0
    while i < n - 1:
        s = sig[i]
        if s == 0: i += 1; continue
        if reverse: s = -s
        en = cl[i]; end = min(n - 1, i + h); ex = end
        rp = (cl[end] - en) if s == 1 else (en - cl[end])
        ht = "TIME"; mae = 0.0
        for j in range(i + 1, end + 1):
            if s == 1:
                mae = min(mae, lo[j] - en)
                if (not no_sl) and lo[j] <= en - sl: rp = -sl; ex = j; ht = "SL"; break
                if hi[j] >= en + tp: rp = tp; ex = j; ht = "TP"; break
            else:
                mae = min(mae, en - hi[j])
                if (not no_sl) and hi[j] >= en + sl: rp = -sl; ex = j; ht = "SL"; break
                if lo[j] <= en - tp: rp = tp; ex = j; ht = "TP"; break
        pnls.append(rp - FRICTION); maes.append(mae); hits.append(ht); wait_bars.append(ex - i)
        i = ex + 1
    if not pnls: return dict(tr=0, wr=0.0, net=0.0, dd=0.0, worst_mae=0.0, med_hrs=0.0, tp_n=0, sl_n=0)
    a = np.array(pnls); eq = np.cumsum(a); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    return dict(
        tr=len(a), wr=100.0 * float((a > 0).mean()), net=float(a.sum()),
        dd=float(np.max(np.maximum(0.0, pk - eq))), worst_mae=float(min(maes)),
        med_hrs=float(np.median(wait_bars)) * 0.25,
        tp_n=sum(x == "TP" for x in hits), sl_n=sum(x == "SL" for x in hits)
    )

print("\n" + "=" * 95)
print("PART B: MODEL PRO LAMA vs BARU (Normal vs REVERSE PSYCHO vs TANPA-SL)")
print("=" * 95)
models_to_check = [
    ("V21_1105_Slanted", os.path.join(BASE, "model_m15_pro_79f_slanted_v21.pkl")),
    ("OLD_V23_1108_PreFix", os.path.join(BASE, "backup_pre_causal_fix", "model_m15_pro_79f_quant_trader_v23.pkl")),
    ("NEW_V23_1111_Causal", os.path.join(BASE, "model_m15_pro_79f_quant_trader_v23.pkl")),
]

for mname, mpath in models_to_check:
    obj = joblib.load(mpath)
    mod = obj["model"] if isinstance(obj, dict) else obj
    feats = rmp.FEATS_PRO_79
    for span_name, sub_df in [("7-Hari (Nov 5-12)", wk_df), ("76.5-Hari OOS (5000 bar)", oos_df)]:
        X = sub_df[feats].replace([np.inf, -np.inf], np.nan).fillna(0.0).values
        p = mod.predict_proba(X)
        sig = np.where((p[:, 1] >= 0.545) & (p[:, 1] > p[:, 2]), 1, np.where((p[:, 2] >= 0.545) & (p[:, 2] > p[:, 1]), -1, 0))
        r_norm = eval_m15_strategy(sub_df, sig, tp=8.5, sl=6.5, h=5, reverse=False, no_sl=False)
        r_rev  = eval_m15_strategy(sub_df, sig, tp=6.5, sl=8.5, h=8, reverse=True, no_sl=False)
        r_nosl = eval_m15_strategy(sub_df, sig, tp=8.5, sl=9999, h=288, reverse=False, no_sl=True) # 3 hari max hold
        print(f"  [{mname} | {span_name}]")
        print(f"    Normal (+8.5/-6.5, H=5)     : {r_norm['tr']:3d}tr | WR={r_norm['wr']:4.1f}% | Net=${r_norm['net']:+7.2f} | DD=${r_norm['dd']:5.1f}")
        print(f"    Reverse Psycho (+6.5/-8.5)  : {r_rev['tr']:3d}tr | WR={r_rev['wr']:4.1f}% | Net=${r_rev['net']:+7.2f} | DD=${r_rev['dd']:5.1f}")
        print(f"    Tanpa SL (TP +8.5, max 72j) : {r_nosl['tr']:3d}tr | WR={r_nosl['wr']:4.1f}% | Net=${r_nosl['net']:+7.2f} | Worst MAE=${r_nosl['worst_mae']:+7.2f} | MedHold={r_nosl['med_hrs']:.1f}j")

# Analisis khusus seberapa sering trade yang kena SL -$6.50 sebenarnya benar jika ditunggu (di 5000 bar OOS)
print("\n" + "=" * 95)
print("PART C: AUDIT 'KENA SL PADAHAL ARAH BENAR' PADA 5.000 BAR OOS (NEW_V23_1111 & OLD_V23_1108)")
print("=" * 95)
for mname, mpath in models_to_check[1:]:
    mod = joblib.load(mpath)
    if isinstance(mod, dict): mod = mod["model"]
    X = oos_df[rmp.FEATS_PRO_79].replace([np.inf, -np.inf], np.nan).fillna(0.0).values
    p = mod.predict_proba(X)
    sig = np.where((p[:, 1] >= 0.545) & (p[:, 1] > p[:, 2]), 1, np.where((p[:, 2] >= 0.545) & (p[:, 2] > p[:, 1]), -1, 0))
    cl = oos_df["close"].values; hi = oos_df["high"].values; lo = oos_df["low"].values
    n = len(cl); i = 0; sl_events = []; rec_2h = 0; rec_6h = 0; rec_24h = 0; rec_72h = 0; rec_maes = []; rec_hrs = []
    while i < n - 289:
        s = sig[i]
        if s == 0: i += 1; continue
        en = cl[i]; hit_sl = False; mae = 0.0; ex = i + 5
        for j in range(i + 1, i + 6):
            mae = min(mae, (lo[j] - en) if s == 1 else (en - hi[j]))
            if (s == 1 and lo[j] <= en - 6.5) or (s == -1 and hi[j] >= en + 6.5):
                hit_sl = True; ex = j; break
            if (s == 1 and hi[j] >= en + 8.5) or (s == -1 and lo[j] <= en - 8.5):
                ex = j; break
        if hit_sl:
            # Cek apakah tanpa SL akhirnya menyentuh TP +8.5 dalam 288 bar (72 jam)
            mae_full = mae; tp_bar = None
            for j in range(i + 1, min(n, i + 289)):
                mae_full = min(mae_full, (lo[j] - en) if s == 1 else (en - hi[j]))
                if (s == 1 and hi[j] >= en + 8.5) or (s == -1 and lo[j] <= en - 8.5):
                    tp_bar = j - i; break
            sl_events.append(1)
            rec_maes.append(mae_full)
            if tp_bar is not None:
                rec_hrs.append(tp_bar * 0.25)
                if tp_bar <= 8: rec_2h += 1
                if tp_bar <= 24: rec_6h += 1
                if tp_bar <= 96: rec_24h += 1
                rec_72h += 1
        i = ex + 1
    tot_sl = len(sl_events)
    print(f"  [{mname}] Total trade kena SL -$6.50 dalam 5 bar (75m): {tot_sl}")
    if tot_sl > 0:
        print(f"    Balik ke TP +$8.50 dlm 2 jam  : {rec_2h}/{tot_sl} ({rec_2h/tot_sl*100:.1f}%)")
        print(f"    Balik ke TP +$8.50 dlm 6 jam  : {rec_6h}/{tot_sl} ({rec_6h/tot_sl*100:.1f}%)")
        print(f"    Balik ke TP +$8.50 dlm 24 jam : {rec_24h}/{tot_sl} ({rec_24h/tot_sl*100:.1f}%)")
        print(f"    Balik ke TP +$8.50 dlm 72 jam : {rec_72h}/{tot_sl} ({rec_72h/tot_sl*100:.1f}%)")
        print(f"    Rata2 MAE jika ditahan        : ${np.mean(rec_maes):.2f} | MAE Terparah = ${min(rec_maes):.2f}")
        if rec_hrs:
            print(f"    Waktu tunggu menuju TP (yg berhasil balik): median={np.median(rec_hrs):.1f} jam, rata2={np.mean(rec_hrs):.1f} jam")

