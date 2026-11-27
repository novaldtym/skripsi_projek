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

print("="*100, flush=True)
print("  FORENSIC AUDIT & REFORECASTING: MODEL REF 19 & REF 23 (10 - 11 NOVEMBER 2026)", flush=True)
print("="*100, flush=True)

if not mt5.initialize():
    print("MT5 init failed!", flush=True)
    sys.exit(1)

symbol = "XAUUSD"
tick = mt5.symbol_info_tick(symbol)
dxy_ok = mt5.symbol_select('DXY', True)
print(f"MT5 Server UTC Tick: {datetime.utcfromtimestamp(tick.time)} | Local WIB: {datetime.now()} | Spread: {tick.ask - tick.bid:.2f}", flush=True)
print(f"DXY Selected: {dxy_ok}", flush=True)

rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 2000)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 1000)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 600)
rates_d1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 200)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 2000)
print(f"Fetched: M15={len(rates_m15)}, H1={len(rates_h1)}, H4={len(rates_h4)}, D1={len(rates_d1)}, DXY={len(rates_dxy) if rates_dxy is not None else 'NONE'}", flush=True)

deals = mt5.history_deals_get(datetime(2026, 11, 9, 0, 0), datetime(2026, 11, 12, 0, 0))
open_pos = mt5.positions_get(symbol=symbol)
mt5.shutdown()

def to_df(rates):
    if rates is None: return None
    d = pd.DataFrame(rates)
    d['time'] = pd.to_datetime(d['time'], unit='s')
    d.set_index('time', inplace=True)
    return d

df_m15 = to_df(rates_m15)
df_h1  = to_df(rates_h1)
df_h4  = to_df(rates_h4)
df_d1  = to_df(rates_d1)
df_dxy = to_df(rates_dxy)

print(f"M15 UTC range: {df_m15.index[0]} -> {df_m15.index[-1]}", flush=True)
if df_dxy is not None:
    print(f"DXY UTC range: {df_dxy.index[0]} -> {df_dxy.index[-1]}", flush=True)

df_feats_full = rmp.extract_real_macro_features(df_m15, df_h1, df_h4, df_dxy, df_d1)

m19_pkl = joblib.load(r"d:\SKRIPSI INFORMATIKA\model_m15_skripsi_65f_real_macro_v19.pkl")
m19_pkl.set_params(n_jobs=1)
m19_npz = NativeNumpyLGBMModel(r"d:\SKRIPSI INFORMATIKA\model_m15_skripsi_65f_real_macro_v19.npz")
m23_pkl = joblib.load(r"d:\SKRIPSI INFORMATIKA\model_m15_pro_79f_quant_trader_v23.pkl")
m23_pkl.set_params(n_jobs=1)
m23_npz = NativeNumpyLGBMModel(r"d:\SKRIPSI INFORMATIKA\model_m15_pro_79f_quant_trader_v23.npz")

start_utc = pd.Timestamp('2026-11-09 17:00:00') # 2026-11-10 00:00 WIB
# Only evaluate closed bars (up to -2, since -1 is forming bar at 15:15-15:30 WIB)
target_indices = [i for i in range(len(df_m15) - 1) if df_m15.index[i] >= start_utc]
print(f"\nEvaluating {len(target_indices)} closed M15 bars: {df_m15.index[target_indices[0]] + timedelta(hours=7)} WIB -> {df_m15.index[target_indices[-1]] + timedelta(hours=7)} WIB", flush=True)

X19_sub = df_feats_full[rmp.FEATS_SKRIPSI_65].iloc[target_indices].values
X23_sub = df_feats_full[rmp.FEATS_REF_23].iloc[target_indices].values

p19_pkl_sub = m19_pkl.predict_proba(X19_sub)
p19_npz_sub = m19_npz.predict_proba(X19_sub)
p23_pkl_sub = m23_pkl.predict_proba(X23_sub)
p23_npz_sub = m23_npz.predict_proba(X23_sub)

print(f"\nModel Integrity Check (PKL vs root NPZ on Nov 10-11):", flush=True)
print(f"  Ref 19 max diff: {np.max(np.abs(p19_pkl_sub - p19_npz_sub)):.6f}", flush=True)
print(f"  Ref 23 max diff: {np.max(np.abs(p23_pkl_sub - p23_npz_sub)):.6f}", flush=True)

mem_v19_path = r"d:\SKRIPSI INFORMATIKA\mempermudah\model_m15_skripsi_65f_real_macro_v19.npz"
if os.path.exists(mem_v19_path):
    m19_mem = NativeNumpyLGBMModel(mem_v19_path)
    p19_mem_sub = m19_mem.predict_proba(X19_sub)
    print(f"  Ref 19 PKL vs mempermudah NPZ max diff: {np.max(np.abs(p19_pkl_sub - p19_mem_sub)):.6f}", flush=True)

# Map idx -> full probs
probs19_full = {idx: p19_pkl_sub[k] for k, idx in enumerate(target_indices)}
probs23_full = {idx: p23_pkl_sub[k] for k, idx in enumerate(target_indices)}

# Build batched matrices for 350-bar live sliding window
X19_350_list = []
X23_350_list = []
X19_nodxy_list = []
X23_nodxy_list = []

df_feats_nodxy_full = rmp.extract_real_macro_features(df_m15, df_h1, df_h4, None, df_d1)
p19_nodxy_sub = m19_pkl.predict_proba(df_feats_nodxy_full[rmp.FEATS_SKRIPSI_65].iloc[target_indices].values)
p23_nodxy_sub = m23_pkl.predict_proba(df_feats_nodxy_full[rmp.FEATS_REF_23].iloc[target_indices].values)
probs19_no_dxy = {idx: p19_nodxy_sub[k] for k, idx in enumerate(target_indices)}
probs23_no_dxy = {idx: p23_nodxy_sub[k] for k, idx in enumerate(target_indices)}

print("Running 350-bar live sliding window extraction...", flush=True)
feat_diffs_19 = {}
feat_diffs_23 = {}
for k, idx in enumerate(target_indices):
    if k % 50 == 0: print(f"  bar {k}/{len(target_indices)}...", flush=True)
    start_350 = max(0, (idx + 2) - 350)
    end_350 = idx + 2
    sub_m15 = df_m15.iloc[start_350:end_350]
    t_end = df_m15.index[idx+1]
    sub_h1  = df_h1[df_h1.index <= t_end].iloc[-600:]
    sub_h4  = df_h4[df_h4.index <= t_end].iloc[-600:]
    sub_d1  = df_d1[df_d1.index <= t_end].iloc[-100:]
    sub_dxy = df_dxy[df_dxy.index <= t_end].iloc[-600:] if df_dxy is not None else None
    
    sub_feats = rmp.extract_real_macro_features(sub_m15, sub_h1, sub_h4, sub_dxy, sub_d1)
    v19 = sub_feats[rmp.FEATS_SKRIPSI_65].iloc[-2].values
    v23 = sub_feats[rmp.FEATS_REF_23].iloc[-2].values
    X19_350_list.append(v19)
    X23_350_list.append(v23)
    if k == 0:
        # Compare individual feature values between 350-bar vs 2000-bar!
        f19_full = df_feats_full[rmp.FEATS_SKRIPSI_65].iloc[idx].values
        f23_full = df_feats_full[rmp.FEATS_REF_23].iloc[idx].values
        print("  Feature diffs on first bar (350 vs 2000):", flush=True)
        for j, fname in enumerate(rmp.FEATS_REF_23):
            v_l = v23[j]
            v_f = f23_full[j]
            if abs(v_l - v_f) > 1e-4:
                print(f"    {fname:28s}: Live350={v_l:.6f} vs Full2000={v_f:.6f}", flush=True)

X19_350_mat = np.array(X19_350_list)
X23_350_mat = np.array(X23_350_list)

p19_350_pkl = m19_pkl.predict_proba(X19_350_mat)
p19_350_npz = m19_npz.predict_proba(X19_350_mat)
p23_350_pkl = m23_pkl.predict_proba(X23_350_mat)
p23_350_npz = m23_npz.predict_proba(X23_350_mat)

probs19_350 = {idx: p19_350_npz[k] for k, idx in enumerate(target_indices)}
probs23_350 = {idx: p23_350_npz[k] for k, idx in enumerate(target_indices)}
probs19_350_pkl = {idx: p19_350_pkl[k] for k, idx in enumerate(target_indices)}
probs23_350_pkl = {idx: p23_350_pkl[k] for k, idx in enumerate(target_indices)}

print(f"\n350-bar Live Window vs 2000-bar History Drift:", flush=True)
d19 = [np.max(np.abs(probs19_350[i] - probs19_full[i])) for i in target_indices]
d23 = [np.max(np.abs(probs23_350[i] - probs23_full[i])) for i in target_indices]
print(f"  Ref 19 max diff: {max(d19)*100:.2f}% | mean: {np.mean(d19)*100:.2f}%", flush=True)
print(f"  Ref 23 max diff: {max(d23)*100:.2f}% | mean: {np.mean(d23)*100:.2f}%", flush=True)

def simulate_trades(probs_dict, th_base, rollover_pen=5.0, tp_usd=8.50, sl_usd=6.50, spread_usd=0.17, single_pos=True, use_horizon_limit=None):
    trades = []
    active_list = []
    signals = []
    
    for idx in target_indices:
        bar_t_utc = df_m15.index[idx]
        next_idx = idx + 1
        next_t_wib = df_m15.index[next_idx] + timedelta(hours=7)
        c_open = float(df_m15['open'].iloc[next_idx])
        c_high = float(df_m15['high'].iloc[next_idx])
        c_low  = float(df_m15['low'].iloc[next_idx])
        c_close = float(df_m15['close'].iloc[next_idx])
        
        # Check exits for open trades on next_idx candle
        still_open = []
        for active in active_list:
            active['bars'] += 1
            hit_tp = False; hit_sl = False
            if active['type'] == 'BUY':
                if c_low <= active['sl']: hit_sl = True
                if c_high >= active['tp']: hit_tp = True
            else:
                if c_high + spread_usd >= active['sl']: hit_sl = True
                if c_low + spread_usd <= active['tp']: hit_tp = True
                
            if hit_sl and hit_tp:
                active.update({'exit_time': next_t_wib, 'exit_p': active['sl'], 'outcome': 'LOSS', 'pnl': -sl_usd})
                trades.append(active)
            elif hit_sl:
                active.update({'exit_time': next_t_wib, 'exit_p': active['sl'], 'outcome': 'LOSS', 'pnl': -sl_usd})
                trades.append(active)
            elif hit_tp:
                active.update({'exit_time': next_t_wib, 'exit_p': active['tp'], 'outcome': 'WIN', 'pnl': +tp_usd})
                trades.append(active)
            elif use_horizon_limit is not None and active['bars'] >= use_horizon_limit:
                exit_p = c_close if active['type'] == 'BUY' else c_close + spread_usd
                pnl = round((exit_p - active['entry_p']) if active['type'] == 'BUY' else (active['entry_p'] - exit_p), 2)
                out = 'WIN' if pnl > 0 else 'LOSS'
                active.update({'exit_time': next_t_wib, 'exit_p': round(exit_p, 2), 'outcome': out, 'pnl': pnl})
                trades.append(active)
            else:
                still_open.append(active)
        active_list = still_open
        
        # Evaluate closed bar idx -> executes at open of next_idx (next_t_wib)
        pr = probs_dict[idx]
        pn = round(float(pr[0])*100, 1)
        pb = round(float(pr[1])*100, 1)
        ps = round(float(pr[2])*100, 1)
        
        pen = rollover_pen if bar_t_utc.hour in [21, 22] else 0.0
        eff = th_base + pen
        sig = 'STANDBY'
        if pb >= eff and pb > ps and pb > pn: sig = 'BUY'
        elif ps >= eff and ps > pb and ps > pn: sig = 'SELL'
        
        if sig != 'STANDBY':
            signals.append({'open_time': next_t_wib, 'sig': sig, 'pb': pb, 'ps': ps, 'pn': pn, 'blocked': (single_pos and len(active_list) > 0)})
            if (not single_pos) or len(active_list) == 0:
                ep = (c_open + spread_usd) if sig == 'BUY' else c_open
                tp_p = round(ep + tp_usd if sig == 'BUY' else ep - tp_usd, 2)
                sl_p = round(ep - sl_usd if sig == 'BUY' else ep + sl_usd, 2)
                pos = {'open_time': next_t_wib, 'type': sig, 'entry_p': round(ep, 2), 'tp': tp_p, 'sl': sl_p, 'prob': max(pb, ps), 'bars': 0}
                # Check same-candle exit
                ht0 = False; hs0 = False
                if sig == 'BUY':
                    if c_low <= sl_p: hs0 = True
                    if c_high >= tp_p: ht0 = True
                else:
                    if c_high + spread_usd >= sl_p: hs0 = True
                    if c_low + spread_usd <= tp_p: ht0 = True
                if hs0:
                    pos.update({'exit_time': next_t_wib, 'exit_p': sl_p, 'outcome': 'LOSS', 'pnl': -sl_usd})
                    trades.append(pos)
                elif ht0:
                    pos.update({'exit_time': next_t_wib, 'exit_p': tp_p, 'outcome': 'WIN', 'pnl': +tp_usd})
                    trades.append(pos)
                else:
                    active_list.append(pos)
                    
    last_c = float(df_m15['close'].iloc[-1])
    last_t = df_m15.index[-1] + timedelta(hours=7)
    for active in active_list:
        flt = round((last_c - active['entry_p']) if active['type'] == 'BUY' else (active['entry_p'] - (last_c + spread_usd)), 2)
        active.update({'exit_time': last_t, 'exit_p': last_c, 'outcome': 'OPEN', 'pnl': flt})
        trades.append(active)
    return trades, signals

print("\n" + "="*100, flush=True)
print("  SIMULATION RESULTS (NOV 10 00:00 WIB - NOV 11 15:15 WIB)", flush=True)
print("="*100, flush=True)

configs = [
    ("REF 19 [Live 350-bar Window, Th 60.0%, Pure TP/SL, Single Pos]", probs19_350, 60.0, 5.0, True, None),
    ("REF 19 [Full 2000-bar History, Th 60.0%, Pure TP/SL, Single Pos]", probs19_full, 60.0, 5.0, True, None),
    ("REF 19 [Full 2000-bar History, Th 60.0%, ALL Signals Unfiltered]", probs19_full, 60.0, 0.0, False, None),
    ("REF 19 [Full 2000-bar + 8-bar Horizon Limit (OOS Style)]", probs19_full, 60.0, 0.0, True, 8),
    ("REF 19 [Live 350-bar WITHOUT DXY]", probs19_no_dxy, 60.0, 5.0, True, None),
    ("REF 23 [Live 350-bar Window, Th 54.5%, Pure TP/SL, Single Pos]", probs23_350, 54.5, 5.0, True, None),
    ("REF 23 [Full 2000-bar History, Th 54.5%, Pure TP/SL, Single Pos]", probs23_full, 54.5, 5.0, True, None),
    ("REF 23 [Full 2000-bar History, Th 54.5%, ALL Signals Unfiltered]", probs23_full, 54.5, 0.0, False, None),
    ("REF 23 [Full 2000-bar + 8-bar Horizon Limit (OOS Style)]", probs23_full, 54.5, 0.0, True, 8),
    ("REF 23 [Live 350-bar WITHOUT DXY]", probs23_no_dxy, 54.5, 5.0, True, None),
]

for title, pd_map, th, pen, sp, hl in configs:
    trs, sigs = simulate_trades(pd_map, th, rollover_pen=pen, single_pos=sp, use_horizon_limit=hl)
    cl = [t for t in trs if t['outcome'] in ['WIN', 'LOSS']]
    op = [t for t in trs if t['outcome'] == 'OPEN']
    w = sum(1 for t in cl if t['outcome'] == 'WIN')
    l = sum(1 for t in cl if t['outcome'] == 'LOSS')
    pnl_c = sum(t['pnl'] for t in cl)
    pnl_f = sum(t['pnl'] for t in op)
    wr = (w/len(cl)*100) if cl else 0.0
    print(f"\n>>> {title}", flush=True)
    print(f"    Signals: {len(sigs)} | Closed: {len(cl)} ({w}W/{l}L) | WR: {wr:.1f}% | Closed PnL: ${pnl_c:+.2f} | Floating Open ({len(op)}): ${pnl_f:+.2f}", flush=True)
    if "Live 350-bar Window" in title or "Full 2000-bar History, Th" in title:
        for i, t in enumerate(trs, 1):
            print(f"      #{i:2d} {t['type']:4s} | {str(t['open_time'])[:16]} @ {t['entry_p']:.2f} ({t['prob']:.1f}%) -> {str(t['exit_time'])[:16]} @ {t['exit_p']:.2f} | {t['outcome']:4s} | {t['pnl']:+.2f}", flush=True)

# Print Actual MT5 Deals for Nov 10 - Nov 11
print("\n" + "="*100, flush=True)
print("  ACTUAL MT5 TRADES NOV 10 - NOV 11 (FROM TERMINAL HISTORY)", flush=True)
print("="*100, flush=True)
pos_map = {}
for d in deals:
    if d.symbol != 'XAUUSD': continue
    pos_map.setdefault(d.position_id, []).append(d)

for magic_target, label in [(123242, "REF 19 (Magic 123242)"), (155701, "REF 23 (Magic 155701)")]:
    print(f"\n--- {label} ---", flush=True)
    items = []
    for pid in sorted(pos_map.keys()):
        ds = sorted(pos_map[pid], key=lambda x: x.time)
        e = ds[0]
        if e.magic != magic_target: continue
        t_open = datetime.utcfromtimestamp(e.time) + timedelta(hours=7)
        if t_open < datetime(2026, 11, 10, 0, 0): continue
        ex = ds[-1] if len(ds) > 1 else None
        t_close = (datetime.utcfromtimestamp(ex.time) + timedelta(hours=7)) if ex else None
        pnl = sum(x.profit + x.swap + x.commission for x in ds)
        side = 'BUY' if e.type == 0 else 'SELL'
        ecmt = ex.comment if ex else 'OPEN'
        items.append((pid, side, t_open, e.price, t_close, ex.price if ex else 0.0, pnl, ecmt))
        print(f"  PID {pid} | {side:4s} | Open {str(t_open)[:16]} @ {e.price:.2f} -> Close {str(t_close)[:16] if t_close else 'OPEN':16s} @ {ex.price if ex else 0:.2f} | PnL: {pnl:+.2f} | {ecmt}", flush=True)
    cl_items = [x for x in items if x[4] is not None]
    w_cnt = sum(1 for x in cl_items if x[6] > 0)
    l_cnt = sum(1 for x in cl_items if x[6] < 0)
    tot_p = sum(x[6] for x in cl_items)
    wr_r = (w_cnt / len(cl_items) * 100) if cl_items else 0.0
    print(f"  TOTAL {label}: Closed={len(cl_items)} ({w_cnt}W/{l_cnt}L) | WR={wr_r:.1f}% | Net PnL=${tot_p:+.2f}", flush=True)

# Check signal mismatches! Print every signal generated by 350-bar & 2000-bar for both models!
print("\n" + "="*100, flush=True)
print("  ALL SIGNALS TIMELINE (REF 19 & REF 23) NOV 10 - NOV 11", flush=True)
print("="*100, flush=True)
for name, p350, pfull, pnd, th in [
    ("REF 19", probs19_350, probs19_full, probs19_no_dxy, 60.0),
    ("REF 23", probs23_350, probs23_full, probs23_no_dxy, 54.5),
]:
    print(f"\n{name} All Triggers (bar_close_wib | Live350 vs Full2000 vs NoDXY):", flush=True)
    for idx in target_indices:
        bar_t_utc = df_m15.index[idx]
        next_t_wib = df_m15.index[idx+1] + timedelta(hours=7)
        pen = 5.0 if bar_t_utc.hour in [21, 22] else 0.0
        eff = th + pen
        def sig_lbl(pr):
            pn, pb, ps = round(pr[0]*100,1), round(pr[1]*100,1), round(pr[2]*100,1)
            if pb >= eff and pb > ps and pb > pn: return f"BUY({pb:.1f}%)"
            if ps >= eff and ps > pb and ps > pn: return f"SELL({ps:.1f}%)"
            return f"HOLD(B{pb:.1f}/S{ps:.1f})"
        s_350 = sig_lbl(p350[idx])
        s_ful = sig_lbl(pfull[idx])
        s_nd  = sig_lbl(pnd[idx])
        if ("BUY" in s_350 or "SELL" in s_350 or "BUY" in s_ful or "SELL" in s_ful or "BUY" in s_nd or "SELL" in s_nd):
            print(f"  [{str(next_t_wib)[:16]}] Close={df_m15['close'].iloc[idx]:.2f} | Live350={s_350:14s} | Full2000={s_ful:14s} | NoDXY={s_nd:14s}", flush=True)
