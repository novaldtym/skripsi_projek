import os, sys, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import joblib
from datetime import datetime, timedelta
import real_macro_pipeline as rmp
from Eksekusi_Otomatis_Trading_Bot import NativeNumpyLGBMModel

mt5.initialize()
symbol = "XAUUSD"
tick = mt5.symbol_info_tick(symbol)
mt5.symbol_select("DXY", True)

rates_m1     = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M1, 0, 8000)
rates_m15    = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 2000)
rates_h1     = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 1000)
rates_h4     = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 600)
rates_d1     = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 200)
rates_dxy    = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 2000)
rates_dxy_m1 = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M1, 0, 8000)
deals        = mt5.history_deals_get(datetime(2026, 11, 5, 0, 0), datetime(2026, 11, 12, 0, 0))
open_pos     = mt5.positions_get(symbol=symbol)
mt5.shutdown()

def to_df(r):
    if r is None: return None
    d = pd.DataFrame(r)
    d['time'] = pd.to_datetime(d['time'], unit='s')
    return d.set_index('time')

df_m1, df_m15, df_h1, df_h4, df_d1, df_dxy, df_dxy_m1 = map(to_df, [rates_m1, rates_m15, rates_h1, rates_h4, rates_d1, rates_dxy, rates_dxy_m1])

m19_pkl = joblib.load(r"d:\SKRIPSI INFORMATIKA\model_m15_skripsi_65f_real_macro_v19.pkl"); m19_pkl.set_params(n_jobs=1)
m19_npz = NativeNumpyLGBMModel(r"d:\SKRIPSI INFORMATIKA\model_m15_skripsi_65f_real_macro_v19.npz")
m23_pkl = joblib.load(r"d:\SKRIPSI INFORMATIKA\model_m15_pro_79f_quant_trader_v23.pkl"); m23_pkl.set_params(n_jobs=1)
m23_npz = NativeNumpyLGBMModel(r"d:\SKRIPSI INFORMATIKA\model_m15_pro_79f_quant_trader_v23.npz")

m19_mem_path = r"d:\SKRIPSI INFORMATIKA\mempermudah\model_m15_skripsi_65f_real_macro_v19.npz"
m19_mem = NativeNumpyLGBMModel(m19_mem_path) if os.path.exists(m19_mem_path) else None

def truncate_bar_from_m1(df_htf, tf_delta, df_m1_src, t_exec_utc, include_exec_min_open=True):
    sub = df_htf[df_htf.index <= t_exec_utc].copy()
    if len(sub) == 0:
        return sub
    cur_start = sub.index[-1]
    if cur_start + tf_delta > t_exec_utc:
        m1_slice = df_m1_src[(df_m1_src.index >= cur_start) & (df_m1_src.index < t_exec_utc)]
        if len(m1_slice) > 0:
            op = float(m1_slice['open'].iloc[0])
            hi = float(m1_slice['high'].max())
            lo = float(m1_slice['low'].min())
            cl = float(m1_slice['close'].iloc[-1])
            tv = int(m1_slice['tick_volume'].sum())
            if include_exec_min_open:
                m1_at = df_m1_src[df_m1_src.index == t_exec_utc]
                if len(m1_at) > 0:
                    op_at = float(m1_at['open'].iloc[0])
                    hi = max(hi, op_at)
                    lo = min(lo, op_at)
                    cl = op_at
            sub.iloc[-1, sub.columns.get_loc('open')]  = op
            sub.iloc[-1, sub.columns.get_loc('high')]  = hi
            sub.iloc[-1, sub.columns.get_loc('low')]   = lo
            sub.iloc[-1, sub.columns.get_loc('close')] = cl
            sub.iloc[-1, sub.columns.get_loc('tick_volume')] = tv
        else:
            m1_at = df_m1_src[df_m1_src.index == t_exec_utc]
            if len(m1_at) > 0:
                op = float(m1_at['open'].iloc[0])
                sub.iloc[-1, sub.columns.get_loc('open')]  = op
                sub.iloc[-1, sub.columns.get_loc('high')]  = op
                sub.iloc[-1, sub.columns.get_loc('low')]   = op
                sub.iloc[-1, sub.columns.get_loc('close')] = op
                sub.iloc[-1, sub.columns.get_loc('tick_volume')] = 1
    return sub

start_utc = pd.Timestamp('2026-11-09 17:00:00') # Nov 10 00:00 WIB
target_indices = [i for i in range(len(df_m15) - 1) if df_m15.index[i] >= start_utc]

# Precompute 2000-bar full leaky
df_feats_2000 = rmp.extract_real_macro_features(df_m15, df_h1, df_h4, df_dxy, df_d1)
p19_2000 = m19_pkl.predict_proba(df_feats_2000[rmp.FEATS_SKRIPSI_65].iloc[target_indices].values)
p23_2000 = m23_pkl.predict_proba(df_feats_2000[rmp.FEATS_REF_23].iloc[target_indices].values)
probs19_2000 = {idx: p19_2000[k] for k, idx in enumerate(target_indices)}
probs23_2000 = {idx: p23_2000[k] for k, idx in enumerate(target_indices)}

probs19_lk350, probs23_lk350 = {}, {}
probs19_snap,  probs23_snap  = {}, {}
probs19_strict, probs23_strict = {}, {}
probs19_snap_nd, probs23_snap_nd = {}, {}
probs19_mem_snap = {}

inspect_times = {
    pd.Timestamp('2026-11-11 08:30:00'),
    pd.Timestamp('2026-11-11 10:15:00'),
    pd.Timestamp('2026-11-11 11:45:00'),
    pd.Timestamp('2026-11-10 12:45:00'),
    pd.Timestamp('2026-11-10 14:45:00'),
    pd.Timestamp('2026-11-10 21:30:00'),
    pd.Timestamp('2026-11-10 02:30:00'),
}
feat_store = {}

for idx in target_indices:
    t_exec_utc = df_m15.index[idx + 1]
    t_exec_wib = t_exec_utc + timedelta(hours=7)
    sub_m15 = df_m15.iloc[max(0, idx + 2 - 350):idx + 2]
    m1_at = df_m1[df_m1.index == t_exec_utc]
    sub_m15_live = sub_m15.copy()
    if len(m1_at) > 0:
        op = float(m1_at['open'].iloc[0])
        sub_m15_live.iloc[-1, sub_m15_live.columns.get_loc('open')]  = op
        sub_m15_live.iloc[-1, sub_m15_live.columns.get_loc('high')]  = op
        sub_m15_live.iloc[-1, sub_m15_live.columns.get_loc('low')]   = op
        sub_m15_live.iloc[-1, sub_m15_live.columns.get_loc('close')] = op
        sub_m15_live.iloc[-1, sub_m15_live.columns.get_loc('tick_volume')] = 1

    # Snap (Live Bot M1 state at XX:XX:00)
    sh1  = truncate_bar_from_m1(df_h1, timedelta(hours=1), df_m1, t_exec_utc).iloc[-600:]
    sh4  = truncate_bar_from_m1(df_h4, timedelta(hours=4), df_m1, t_exec_utc).iloc[-600:]
    sd1  = truncate_bar_from_m1(df_d1, timedelta(hours=24), df_m1, t_exec_utc).iloc[-100:]
    sdxy = truncate_bar_from_m1(df_dxy, timedelta(minutes=15), df_dxy_m1, t_exec_utc).iloc[-600:]
    f_s  = rmp.extract_real_macro_features(sub_m15_live, sh1, sh4, sdxy, sd1)
    f_snd = rmp.extract_real_macro_features(sub_m15_live, sh1, sh4, None, sd1)

    # Strict Closed HTF
    ch1  = df_h1[df_h1.index + timedelta(hours=1) <= t_exec_utc].iloc[-600:]
    ch4  = df_h4[df_h4.index + timedelta(hours=4) <= t_exec_utc].iloc[-600:]
    cd1  = df_d1[df_d1.index + timedelta(hours=24) <= t_exec_utc].iloc[-100:]
    cdxy = df_dxy[df_dxy.index < t_exec_utc].iloc[-600:]
    f_cl = rmp.extract_real_macro_features(sub_m15_live, ch1, ch4, cdxy, cd1)

    # Leaky 350
    lh1  = df_h1[df_h1.index <= t_exec_utc].iloc[-600:]
    lh4  = df_h4[df_h4.index <= t_exec_utc].iloc[-600:]
    ld1  = df_d1[df_d1.index <= t_exec_utc].iloc[-100:]
    ldxy = df_dxy[df_dxy.index <= t_exec_utc].iloc[-600:]
    f_lk = rmp.extract_real_macro_features(sub_m15, lh1, lh4, ldxy, ld1)

    probs19_snap[idx]    = m19_npz.predict_proba(f_s[rmp.FEATS_SKRIPSI_65].iloc[-2:-1].values)[0]
    probs23_snap[idx]    = m23_npz.predict_proba(f_s[rmp.FEATS_REF_23].iloc[-2:-1].values)[0]
    probs19_snap_nd[idx] = m19_npz.predict_proba(f_snd[rmp.FEATS_SKRIPSI_65].iloc[-2:-1].values)[0]
    probs23_snap_nd[idx] = m23_npz.predict_proba(f_snd[rmp.FEATS_REF_23].iloc[-2:-1].values)[0]
    probs19_strict[idx]  = m19_pkl.predict_proba(f_cl[rmp.FEATS_SKRIPSI_65].iloc[-2:-1].values)[0]
    probs23_strict[idx]  = m23_pkl.predict_proba(f_cl[rmp.FEATS_REF_23].iloc[-2:-1].values)[0]
    probs19_lk350[idx]   = m19_npz.predict_proba(f_lk[rmp.FEATS_SKRIPSI_65].iloc[-2:-1].values)[0]
    probs23_lk350[idx]   = m23_npz.predict_proba(f_lk[rmp.FEATS_REF_23].iloc[-2:-1].values)[0]
    if m19_mem is not None:
        probs19_mem_snap[idx] = m19_mem.predict_proba(f_s[rmp.FEATS_SKRIPSI_65].iloc[-2:-1].values)[0]

    if pd.Timestamp(t_exec_wib) in inspect_times:
        feat_store[str(t_exec_wib)[:16]] = (f_s.iloc[-2], f_lk.iloc[-2], f_cl.iloc[-2])

def sim(pdict, th, start_filter_wib=None):
    trades, active = [], None
    spread = 0.17
    for idx in target_indices:
        next_idx = idx + 1
        t_open_utc = df_m15.index[next_idx]
        t_open_wib = t_open_utc + timedelta(hours=7)
        c_open, c_high, c_low = float(df_m15['open'].iloc[next_idx]), float(df_m15['high'].iloc[next_idx]), float(df_m15['low'].iloc[next_idx])
        if active is not None:
            sl_h = (c_low <= active['sl']) if active['type']=='BUY' else (c_high + spread >= active['sl'])
            tp_h = (c_high >= active['tp']) if active['type']=='BUY' else (c_low + spread <= active['tp'])
            if sl_h:
                active.update({'exit': t_open_wib, 'res': 'LOSS', 'pnl': -6.50})
                trades.append(active); active = None
            elif tp_h:
                active.update({'exit': t_open_wib, 'res': 'WIN', 'pnl': +8.50})
                trades.append(active); active = None
        if start_filter_wib and t_open_wib < start_filter_wib:
            continue
        if active is None:
            pr = pdict[idx]
            pn, pb, ps = round(float(pr[0])*100,1), round(float(pr[1])*100,1), round(float(pr[2])*100,1)
            pen = 5.0 if df_m15.index[idx].hour in [21, 22] else 0.0
            eff = th + pen
            sig = 'BUY' if (pb >= eff and pb > ps and pb > pn) else ('SELL' if (ps >= eff and ps > pb and ps > pn) else None)
            if sig:
                ep = (c_open + spread) if sig=='BUY' else c_open
                tp = ep + 8.5 if sig=='BUY' else ep - 8.5
                sl = ep - 6.5 if sig=='BUY' else ep + 6.5
                pos = {'open': t_open_wib, 'type': sig, 'ep': round(ep,2), 'prob': max(pb,ps)}
                sl0 = (c_low <= sl) if sig=='BUY' else (c_high + spread >= sl)
                tp0 = (c_high >= tp) if sig=='BUY' else (c_low + spread <= tp)
                if sl0:
                    pos.update({'exit': t_open_wib, 'res': 'LOSS', 'pnl': -6.50}); trades.append(pos)
                elif tp0:
                    pos.update({'exit': t_open_wib, 'res': 'WIN', 'pnl': +8.50}); trades.append(pos)
                else:
                    pos.update({'tp': tp, 'sl': sl}); active = pos
    last_c = float(df_m15['close'].iloc[-1])
    if active is not None:
        flt = round((last_c - active['ep']) if active['type']=='BUY' else (active['ep'] - (last_c + spread)), 2)
        active.update({'exit': df_m15.index[-1]+timedelta(hours=7), 'res': 'OPEN', 'pnl': flt})
        trades.append(active)
    return trades

def summarize(name, trs):
    cl = [t for t in trs if t['res'] in ('WIN','LOSS')]
    op = [t for t in trs if t['res'] == 'OPEN']
    w = sum(1 for t in cl if t['res']=='WIN')
    l = sum(1 for t in cl if t['res']=='LOSS')
    pnl = sum(t['pnl'] for t in cl)
    flt = sum(t['pnl'] for t in op)
    wr = (w/len(cl)*100) if cl else 0.0
    print(f"  {name:52s} | Closed: {len(cl):2d} ({w:2d}W/{l:2d}L) | WR: {wr:5.1f}% | Closed: ${pnl:+7.2f} | Open({len(op)}): ${flt:+6.2f} | Total: ${pnl+flt:+7.2f}")

print("\n=== SIMULATION COMPARISON MATRIX: FULL NOV 10 00:00 -> NOV 11 15:30 WIB ===")
for title, d, th in [
    ("REF 19 | Actual Snapshot (Live Bot M1 View)", probs19_snap, 60.0),
    ("REF 19 | Actual Snapshot WITHOUT DXY", probs19_snap_nd, 60.0),
    ("REF 19 | Strict Closed HTF (Zero Intra-Bar)", probs19_strict, 60.0),
    ("REF 19 | Leaky Reforecast 350-bar", probs19_lk350, 60.0),
    ("REF 19 | Leaky Reforecast 2000-bar", probs19_2000, 60.0),
    ("REF 23 | Actual Snapshot (Live Bot M1 View)", probs23_snap, 54.5),
    ("REF 23 | Actual Snapshot WITHOUT DXY", probs23_snap_nd, 54.5),
    ("REF 23 | Strict Closed HTF (Zero Intra-Bar)", probs23_strict, 54.5),
    ("REF 23 | Leaky Reforecast 350-bar", probs23_lk350, 54.5),
    ("REF 23 | Leaky Reforecast 2000-bar", probs23_2000, 54.5),
]:
    summarize(title, sim(d, th))

print("\n=== POST-PURGE WINDOW ONLY (AFTER NOV 10 16:15 WIB PUSH -> NOV 11 15:30 WIB) ===")
cutoff = datetime(2026, 11, 10, 16, 15)
for title, d, th in [
    ("REF 19 Post-Purge | Live M1 Snapshot", probs19_snap, 60.0),
    ("REF 19 Post-Purge | Strict Closed HTF", probs19_strict, 60.0),
    ("REF 19 Post-Purge | Leaky Reforecast 350", probs19_lk350, 60.0),
    ("REF 23 Post-Purge | Live M1 Snapshot", probs23_snap, 54.5),
    ("REF 23 Post-Purge | Strict Closed HTF", probs23_strict, 54.5),
    ("REF 23 Post-Purge | Leaky Reforecast 350", probs23_lk350, 54.5),
]:
    summarize(title, sim(d, th, start_filter_wib=cutoff))

print("\n=== EXACT MT5 ACTUAL TOTALS (NOV 10-11 AND POST-PURGE NOV 10 16:15+) ===")
pos_map = {}
for d in deals:
    if d.symbol == 'XAUUSD': pos_map.setdefault(d.position_id, []).append(d)
cur_bid = float(df_m15['close'].iloc[-1])
for magic, label in [(123242, "REF 19"), (155701, "REF 23")]:
    all_cl, post_cl, op_flt = [], [], []
    for pid, ds in pos_map.items():
        ds = sorted(ds, key=lambda x: x.time)
        e = ds[0]
        if e.magic != magic: continue
        t_op = datetime.utcfromtimestamp(e.time) + timedelta(hours=7)
        if t_op < datetime(2026, 11, 10, 0, 0): continue
        if len(ds) > 1:
            pnl = sum(x.profit + x.swap + x.commission for x in ds)
            all_cl.append(pnl)
            if t_op >= cutoff: post_cl.append(pnl)
        else:
            op = next((p for p in (open_pos or []) if p.ticket == pid), None)
            if op: op_flt.append(op.profit)
    w_all = sum(1 for p in all_cl if p > 0); l_all = sum(1 for p in all_cl if p <= 0)
    w_post = sum(1 for p in post_cl if p > 0); l_post = sum(1 for p in post_cl if p <= 0)
    print(f"  MT5 {label} (Nov 10-11)     : Closed {len(all_cl)} ({w_all}W/{l_all}L) | WR {(w_all/len(all_cl)*100 if all_cl else 0):.1f}% | Closed ${sum(all_cl):+.2f} | Open ${sum(op_flt):+.2f} | Total ${sum(all_cl)+sum(op_flt):+.2f}")
    print(f"  MT5 {label} (Post-Purge 16:15+): Closed {len(post_cl)} ({w_post}W/{l_post}L) | WR {(w_post/len(post_cl)*100 if post_cl else 0):.1f}% | Closed ${sum(post_cl):+.2f} | Open ${sum(op_flt):+.2f} | Total ${sum(post_cl)+sum(op_flt):+.2f}")

# Check mempermudah old v19 probabilities around Nov 10 morning trades!
if m19_mem is not None:
    print("\n=== OLD MEMPERMUDAH NPZ CHECK ON NOV 10 (06:00 - 15:00 WIB) ===")
    for idx in target_indices:
        t_w = df_m15.index[idx+1] + timedelta(hours=7)
        if datetime(2026,11,10,6,0) <= t_w <= datetime(2026,11,10,16,0):
            pm = probs19_mem_snap.get(idx)
            ps = probs19_snap.get(idx)
            if pm is not None and (max(pm[1], pm[2])*100 >= 55 or max(ps[1], ps[2])*100 >= 55):
                print(f"  {str(t_w)[:16]} | RootNPZ=[B:{ps[1]*100:4.1f}% S:{ps[2]*100:4.1f}%] | MempermudahOldNPZ=[B:{pm[1]*100:4.1f}% S:{pm[2]*100:4.1f}%]")

print("\n=== ROOT FEATURE DRIFT CAUSING SNAPSHOT VS LEAKY SIGNAL FLIPS ===")
for ts_k, (fs, fl, fc) in sorted(feat_store.items()):
    diffs = []
    for col in rmp.FEATS_REF_23:
        d = abs(float(fs[col]) - float(fl[col]))
        if d > 1e-4:
            diffs.append((col, float(fs[col]), float(fl[col]), float(fc[col])))
    print(f"\nTimestamp {ts_k} WIB (Features differing between Live-Bot Snapshot vs Future-Leaky Backtest): {len(diffs)} features changed")
    for col, vs, vl, vc in diffs[:12]:
        print(f"    {col:26s}: LiveSnap={vs:10.4f} | Leaky350={vl:10.4f} | StrictClosed={vc:10.4f}")

