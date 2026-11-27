import os, sys, warnings, urllib.request, json
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import joblib
from datetime import datetime, timedelta
import real_macro_pipeline as rmp
from Eksekusi_Otomatis_Trading_Bot import NativeNumpyLGBMModel

if not mt5.initialize():
    print("MT5 init failed")
    sys.exit(1)

symbol = "XAUUSD"
tick = mt5.symbol_info_tick(symbol)
dxy_ok = mt5.symbol_select("DXY", True)

rates_m1     = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M1, 0, 8000)
rates_m15    = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 2000)
rates_h1     = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 1000)
rates_h4     = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 600)
rates_d1     = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 200)
rates_dxy    = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 2000)
rates_dxy_m1 = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M1, 0, 8000)

deals = mt5.history_deals_get(datetime(2026, 11, 5, 0, 0), datetime(2026, 11, 12, 0, 0))
open_pos = mt5.positions_get(symbol=symbol)
mt5.shutdown()

def to_df(r):
    if r is None: return None
    d = pd.DataFrame(r)
    d['time'] = pd.to_datetime(d['time'], unit='s')
    return d.set_index('time')

df_m1     = to_df(rates_m1)
df_m15    = to_df(rates_m15)
df_h1     = to_df(rates_h1)
df_h4     = to_df(rates_h4)
df_d1     = to_df(rates_d1)
df_dxy    = to_df(rates_dxy)
df_dxy_m1 = to_df(rates_dxy_m1)

print(f"UTC Now/Tick: {datetime.utcfromtimestamp(tick.time)} | Local: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"M1 UTC : {df_m1.index[0]} -> {df_m1.index[-1]} ({len(df_m1)})")
print(f"M15 UTC: {df_m15.index[0]} -> {df_m15.index[-1]} ({len(df_m15)})")
print(f"DXY M1 : {df_dxy_m1.index[0]} -> {df_dxy_m1.index[-1]} ({len(df_dxy_m1)})" if df_dxy_m1 is not None else "DXY M1: NONE")

m19_pkl = joblib.load(r"d:\SKRIPSI INFORMATIKA\model_m15_skripsi_65f_real_macro_v19.pkl")
m19_pkl.set_params(n_jobs=1)
m19_npz = NativeNumpyLGBMModel(r"d:\SKRIPSI INFORMATIKA\model_m15_skripsi_65f_real_macro_v19.npz")

m23_pkl = joblib.load(r"d:\SKRIPSI INFORMATIKA\model_m15_pro_79f_quant_trader_v23.pkl")
m23_pkl.set_params(n_jobs=1)
m23_npz = NativeNumpyLGBMModel(r"d:\SKRIPSI INFORMATIKA\model_m15_pro_79f_quant_trader_v23.npz")

m19_mem_path = r"d:\SKRIPSI INFORMATIKA\mempermudah\model_m15_skripsi_65f_real_macro_v19.npz"
m19_mem = NativeNumpyLGBMModel(m19_mem_path) if os.path.exists(m19_mem_path) else None

# 1. Check current live telemetry on laptop vs local predictions right now
print("\n=== 1. LIVE SNAPSHOT CHECK RIGHT NOW ===")
try:
    with urllib.request.urlopen('http://192.168.0.169:5000/api/summary', timeout=5) as r:
        s = json.loads(r.read().decode())
    print("Laptop M15:", s.get("telemetry_m15"))
    print("Laptop PRO:", s.get("telemetry_m15_pro"))
except Exception as e:
    print("Laptop query failed:", e)

sub_m15_now = df_m15.iloc[-350:]
for lbl, dxy_arg in [("WithDXY", df_dxy.iloc[-600:] if df_dxy is not None else None), ("NoDXY", None)]:
    f_now = rmp.extract_real_macro_features(sub_m15_now, df_h1.iloc[-600:], df_h4.iloc[-600:], dxy_arg, df_d1.iloc[-100:])
    x19_c = f_now[rmp.FEATS_SKRIPSI_65].iloc[-2:-1].values
    x19_l = f_now[rmp.FEATS_SKRIPSI_65].iloc[-1:].values
    x23_c = f_now[rmp.FEATS_REF_23].iloc[-2:-1].values
    x23_l = f_now[rmp.FEATS_REF_23].iloc[-1:].values
    print(f"Local {lbl} (Closed {df_m15.index[-2]+timedelta(hours=7)}):")
    print("  Ref19 NPZ closed:", np.round(m19_npz.predict_proba(x19_c)[0]*100, 1), "| live:", np.round(m19_npz.predict_proba(x19_l)[0]*100, 1))
    print("  Ref19 PKL closed:", np.round(m19_pkl.predict_proba(x19_c)[0]*100, 1), "| live:", np.round(m19_pkl.predict_proba(x19_l)[0]*100, 1))
    print("  Ref23 NPZ closed:", np.round(m23_npz.predict_proba(x23_c)[0]*100, 1), "| live:", np.round(m23_npz.predict_proba(x23_l)[0]*100, 1))
    print("  Ref23 PKL closed:", np.round(m23_pkl.predict_proba(x23_c)[0]*100, 1), "| live:", np.round(m23_pkl.predict_proba(x23_l)[0]*100, 1))

# Helper to build truncated higher-TF bars as seen AT exact M15 open timestamp t_exec_utc (when bar idx_closed = t_exec - 15m just closed!)
def truncate_bar_from_m1(df_htf, tf_delta, df_m1_src, t_exec_utc):
    # In live MT5, at t_exec_utc (e.g. 08:30:01 UTC):
    # - Any bar with open time < t_exec_utc is present.
    # - Bars whose period ends <= t_exec_utc are ALREADY FINALIZED -> keep exact df_htf values.
    # - The current open bar whose open time <= t_exec_utc < open_time + tf_delta is ONLY partially formed!
    #   Wait: at t_exec_utc = 08:30:01 UTC, current forming H1 bar is 08:00 UTC. M1 bars from 08:00..08:29 have completed, and 08:30 just opened!
    #   Let's take the open of M1[08:30] or close of M1[08:29] (last completed M1 before t_exec_utc) as the snapshot!
    sub = df_htf[df_htf.index <= t_exec_utc].copy()
    if len(sub) == 0:
        return sub
    cur_start = sub.index[-1]
    if cur_start + tf_delta > t_exec_utc:
        # Rebuild forming bar from M1 up to t_exec_utc - 1m (or open of t_exec_utc)
        m1_slice = df_m1_src[(df_m1_src.index >= cur_start) & (df_m1_src.index < t_exec_utc)]
        if len(m1_slice) > 0:
            sub.iloc[-1, sub.columns.get_loc('open')]  = float(m1_slice['open'].iloc[0])
            sub.iloc[-1, sub.columns.get_loc('high')]  = float(m1_slice['high'].max())
            sub.iloc[-1, sub.columns.get_loc('low')]   = float(m1_slice['low'].min())
            sub.iloc[-1, sub.columns.get_loc('close')] = float(m1_slice['close'].iloc[-1])
            sub.iloc[-1, sub.columns.get_loc('tick_volume')] = int(m1_slice['tick_volume'].sum())
        else:
            # exact start of HTF bar (e.g. t_exec_utc == cur_start, like 09:00:01 UTC for 09:00 H1 bar!)
            # Look at open of M1 at t_exec_utc
            m1_at = df_m1_src[df_m1_src.index == t_exec_utc]
            if len(m1_at) > 0:
                op = float(m1_at['open'].iloc[0])
                sub.iloc[-1, sub.columns.get_loc('open')]  = op
                sub.iloc[-1, sub.columns.get_loc('high')]  = op
                sub.iloc[-1, sub.columns.get_loc('low')]   = op
                sub.iloc[-1, sub.columns.get_loc('close')] = op
                sub.iloc[-1, sub.columns.get_loc('tick_volume')] = 1
    return sub

# 2. Simulate ACTUAL Live Snapshot (what the bot saw at t_exec_utc = XX:XX:01) vs Leaky 350 vs Strict-Shifted HTF vs NoDXY
start_utc = pd.Timestamp('2026-11-09 17:00:00') # Nov 10 00:00 WIB
target_indices = [i for i in range(len(df_m15) - 1) if df_m15.index[i] >= start_utc]

# Print MT5 actual deals since Nov 9 with exact seconds
print("\n=== 2. ACTUAL MT5 TRADES WITH EXACT SECONDS (NOV 9 - NOV 11) ===")
pos_map = {}
for d in deals:
    if d.symbol != 'XAUUSD': continue
    pos_map.setdefault(d.position_id, []).append(d)

live_opens_19 = {}
live_opens_23 = {}
for magic, name, store in [(123242, "REF 19", live_opens_19), (155701, "REF 23", live_opens_23)]:
    print(f"\n--- {name} (Magic {magic}) ---")
    for pid in sorted(pos_map.keys()):
        ds = sorted(pos_map[pid], key=lambda x: x.time)
        e = ds[0]
        if e.magic != magic: continue
        t_open = datetime.utcfromtimestamp(e.time) + timedelta(hours=7)
        if t_open < datetime(2026, 11, 9, 0, 0): continue
        ex = ds[-1] if len(ds) > 1 else None
        t_close = (datetime.utcfromtimestamp(ex.time) + timedelta(hours=7)) if ex else None
        pnl = sum(x.profit + x.swap + x.commission for x in ds)
        side = 'BUY' if e.type == 0 else 'SELL'
        ecmt = ex.comment if ex else 'OPEN'
        if t_open >= datetime(2026, 11, 10, 0, 0):
            # snap open time to M15 bar
            bar_wib = t_open.replace(minute=(t_open.minute // 15) * 15, second=0, microsecond=0)
            store[pd.Timestamp(bar_wib)] = (pid, side, t_open.strftime("%H:%M:%S"), pnl, ecmt)
        print(f"  PID {pid} | {side:4s} | Open {t_open.strftime('%Y-%m-%d %H:%M:%S')} @ {e.price:.2f} -> Close {t_close.strftime('%Y-%m-%d %H:%M:%S') if t_close else 'OPEN':19s} @ {ex.price if ex else 0:.2f} | PnL {pnl:+.2f} | {ecmt}")

# Compute exact M1-snapshot probabilities across Nov 10 - Nov 11 where M1 covers!
print("\n=== 3. REPLAYING EXACT LIVE-BOT VIEW (M1 SNAPSHOT OF FORMING H1/H4/D1 AT XX:XX:00) ===")
m1_first_utc = df_m1.index[0]
print("M1 Snapshot valid from:", m1_first_utc + timedelta(hours=7), "WIB")

snap_rows = []
for idx in target_indices:
    t_exec_utc = df_m15.index[idx + 1] # open of next bar = moment closed bar idx is evaluated!
    t_exec_wib = t_exec_utc + timedelta(hours=7)
    if t_exec_utc < m1_first_utc:
        continue
    sub_m15 = df_m15.iloc[max(0, idx + 2 - 350):idx + 2]
    # Live forming M15[-1] just opened at t_exec_utc
    m1_at = df_m1[df_m1.index == t_exec_utc]
    sub_m15_live = sub_m15.copy()
    if len(m1_at) > 0:
        op = float(m1_at['open'].iloc[0])
        sub_m15_live.iloc[-1, sub_m15_live.columns.get_loc('open')]  = op
        sub_m15_live.iloc[-1, sub_m15_live.columns.get_loc('high')]  = op
        sub_m15_live.iloc[-1, sub_m15_live.columns.get_loc('low')]   = op
        sub_m15_live.iloc[-1, sub_m15_live.columns.get_loc('close')] = op
        sub_m15_live.iloc[-1, sub_m15_live.columns.get_loc('tick_volume')] = 1

    # Helper truncated HTF
    sub_h1_snap  = truncate_bar_from_m1(df_h1,  timedelta(hours=1),  df_m1, t_exec_utc).iloc[-600:]
    sub_h4_snap  = truncate_bar_from_m1(df_h4,  timedelta(hours=4),  df_m1, t_exec_utc).iloc[-600:]
    sub_d1_snap  = truncate_bar_from_m1(df_d1,  timedelta(hours=24), df_m1, t_exec_utc).iloc[-100:]
    if df_dxy is not None and df_dxy_m1 is not None and t_exec_utc >= df_dxy_m1.index[0]:
        sub_dxy_snap = truncate_bar_from_m1(df_dxy, timedelta(minutes=15), df_dxy_m1, t_exec_utc).iloc[-600:]
    else:
        sub_dxy_snap = df_dxy[df_dxy.index <= t_exec_utc].iloc[-600:] if df_dxy is not None else None

    # 1) Snapshot WITH DXY
    f_snap = rmp.extract_real_macro_features(sub_m15_live, sub_h1_snap, sub_h4_snap, sub_dxy_snap, sub_d1_snap)
    # 2) Snapshot WITHOUT DXY
    f_snap_nd = rmp.extract_real_macro_features(sub_m15_live, sub_h1_snap, sub_h4_snap, None, sub_d1_snap)
    # 3) Strictly Closed HTF only (exclude forming H1/H4/D1/M15[-1] completely)
    sub_h1_cl = df_h1[df_h1.index + timedelta(hours=1)  <= t_exec_utc].iloc[-600:]
    sub_h4_cl = df_h4[df_h4.index + timedelta(hours=4)  <= t_exec_utc].iloc[-600:]
    sub_d1_cl = df_d1[df_d1.index + timedelta(hours=24) <= t_exec_utc].iloc[-100:]
    sub_dxy_cl = df_dxy[df_dxy.index < t_exec_utc].iloc[-600:] if df_dxy is not None else None
    f_cl = rmp.extract_real_macro_features(sub_m15_live, sub_h1_cl, sub_h4_cl, sub_dxy_cl, sub_d1_cl)

    x19_s   = f_snap[rmp.FEATS_SKRIPSI_65].iloc[-2:-1].values
    x23_s   = f_snap[rmp.FEATS_REF_23].iloc[-2:-1].values
    x19_snd = f_snap_nd[rmp.FEATS_SKRIPSI_65].iloc[-2:-1].values
    x23_snd = f_snap_nd[rmp.FEATS_REF_23].iloc[-2:-1].values
    x19_cl  = f_cl[rmp.FEATS_SKRIPSI_65].iloc[-2:-1].values
    x23_cl  = f_cl[rmp.FEATS_REF_23].iloc[-2:-1].values

    p19_s_npz   = m19_npz.predict_proba(x19_s)[0] * 100
    p19_s_pkl   = m19_pkl.predict_proba(x19_s)[0] * 100
    p19_snd_npz = m19_npz.predict_proba(x19_snd)[0] * 100
    p19_cl_pkl  = m19_pkl.predict_proba(x19_cl)[0] * 100

    p23_s_npz   = m23_npz.predict_proba(x23_s)[0] * 100
    p23_s_pkl   = m23_pkl.predict_proba(x23_s)[0] * 100
    p23_snd_npz = m23_npz.predict_proba(x23_snd)[0] * 100
    p23_cl_pkl  = m23_pkl.predict_proba(x23_cl)[0] * 100

    # Also compare with Leaky 350-bar (what reforecasting script used!)
    sub_h1_lk  = df_h1[df_h1.index <= t_exec_utc].iloc[-600:]
    sub_h4_lk  = df_h4[df_h4.index <= t_exec_utc].iloc[-600:]
    sub_d1_lk  = df_d1[df_d1.index <= t_exec_utc].iloc[-100:]
    sub_dxy_lk = df_dxy[df_dxy.index <= t_exec_utc].iloc[-600:] if df_dxy is not None else None
    f_lk = rmp.extract_real_macro_features(sub_m15, sub_h1_lk, sub_h4_lk, sub_dxy_lk, sub_d1_lk)
    p19_lk_npz = m19_npz.predict_proba(f_lk[rmp.FEATS_SKRIPSI_65].iloc[-2:-1].values)[0] * 100
    p23_lk_npz = m23_npz.predict_proba(f_lk[rmp.FEATS_REF_23].iloc[-2:-1].values)[0] * 100

    snap_rows.append({
        't_wib': t_exec_wib, 'idx': idx,
        'p19_s_npz': p19_s_npz, 'p19_s_pkl': p19_s_pkl, 'p19_snd_npz': p19_snd_npz, 'p19_cl_pkl': p19_cl_pkl, 'p19_lk_npz': p19_lk_npz,
        'p23_s_npz': p23_s_npz, 'p23_s_pkl': p23_s_pkl, 'p23_snd_npz': p23_snd_npz, 'p23_cl_pkl': p23_cl_pkl, 'p23_lk_npz': p23_lk_npz,
    })

def fmt_sig(p, th=60.0):
    n, b, s = round(float(p[0]), 1), round(float(p[1]), 1), round(float(p[2]), 1)
    if b >= th and b > s and b > n: return f"BUY({b:.1f}%)"
    if s >= th and s > b and s > n: return f"SELL({s:.1f}%)"
    if b >= s: return f"HOLD(B{b:.1f})"
    return f"HOLD(S{s:.1f})"

print("\n=== REF 19 BAR-BY-BAR COMPARISON (M1 Snapshot vs Leaky vs StrictClosed vs Live MT5) ===")
for r in snap_rows:
    t = r['t_wib']
    ts = pd.Timestamp(t)
    in_live = ts in live_opens_19
    s_s  = fmt_sig(r['p19_s_npz'], 60.0)
    s_p  = fmt_sig(r['p19_s_pkl'], 60.0)
    s_nd = fmt_sig(r['p19_snd_npz'], 60.0)
    s_cl = fmt_sig(r['p19_cl_pkl'], 60.0)
    s_lk = fmt_sig(r['p19_lk_npz'], 60.0)
    if in_live or any(x.startswith(('BUY', 'SELL')) for x in [s_s, s_p, s_nd, s_cl, s_lk]):
        live_str = f"LIVE:{live_opens_19[ts][1]}({live_opens_19[ts][3]:+.2f})" if in_live else ""
        print(f"  {str(t)[:16]} | SnapNPZ:{s_s:11s} SnapPKL:{s_p:11s} SnapNoDXY:{s_nd:11s} StrictCL:{s_cl:11s} Leaky350:{s_lk:11s} | {live_str}")

print("\n=== REF 23 BAR-BY-BAR COMPARISON (M1 Snapshot vs Leaky vs StrictClosed vs Live MT5) ===")
for r in snap_rows:
    t = r['t_wib']
    ts = pd.Timestamp(t)
    in_live = ts in live_opens_23
    s_s  = fmt_sig(r['p23_s_npz'], 54.5)
    s_p  = fmt_sig(r['p23_s_pkl'], 54.5)
    s_nd = fmt_sig(r['p23_snd_npz'], 54.5)
    s_cl = fmt_sig(r['p23_cl_pkl'], 54.5)
    s_lk = fmt_sig(r['p23_lk_npz'], 54.5)
    if in_live or any(x.startswith(('BUY', 'SELL')) for x in [s_s, s_p, s_nd, s_cl, s_lk]):
        live_str = f"LIVE:{live_opens_23[ts][1]}({live_opens_23[ts][3]:+.2f})" if in_live else ""
        print(f"  {str(t)[:16]} | SnapNPZ:{s_s:11s} SnapPKL:{s_p:11s} SnapNoDXY:{s_nd:11s} StrictCL:{s_cl:11s} Leaky350:{s_lk:11s} | {live_str}")

