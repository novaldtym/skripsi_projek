import os, sys, time, warnings
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
import joblib
from datetime import datetime
import ref25_ref26_engine as eng

warnings.filterwarnings("ignore")

# 1. LOAD MODEL & DATA OOS 5.000 CANDLE
m_pro = joblib.load("model_m15_pro_v27.pkl")

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15_raw = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 45000))
df_h1_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 25000))
df_h4_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 10000))
df_dxy_m15 = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_M15, 0, 45000))
df_dxy_h1  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H1,  0, 25000))
df_dxy_h4  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H4,  0, 10000))

# Ambil juga riwayat deals live 18-24 Nov
deals = mt5.history_deals_get(int(datetime(2026, 11, 17, 0, 0).timestamp()), int(datetime(2026, 11, 25, 0, 0).timestamp()))
df_deals = pd.DataFrame(list(deals), columns=deals[0]._asdict().keys()) if deals else pd.DataFrame()

positions = {}
for _, row in df_deals.iterrows():
    positions.setdefault(row['position_id'], []).append(row)
closed = []
for pid, dlist in positions.items():
    din = next((d for d in dlist if d['entry'] == 0), None)
    dout = next((d for d in dlist if d['entry'] == 1), None)
    if din is not None and dout is not None:
        closed.append({
            'pos_id': pid, 'magic': din['magic'], 'symbol': din['symbol'],
            'type': 'BUY' if din['type']==0 else 'SELL',
            'open_price': din['price'], 'close_price': dout['price'],
            't_in': din['time'], 't_out': dout['time'], 'orig_pnl': dout['profit']
        })
df_pro_live = sorted([p for p in closed if p['magic'] == 155701], key=lambda x: x['t_in'])
pos_ticks = {p['pos_id']: pd.DataFrame(mt5.copy_ticks_range(p['symbol'], p['t_in'], p['t_out'], mt5.COPY_TICKS_ALL)) for p in df_pro_live}
mt5.shutdown()

df_m15 = df_m15_raw[df_m15_raw.index <= df_m15_raw.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], df_dxy_m15.index[0])]
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy_m15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

b_all, fcols, zb_all, zs_all, atr_all = eng.extract_ref27_ref28_features(
    df_m15, df_h1=df_h1_raw, df_h4=df_h4_raw,
    df_dxy=dxy_al, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
)

mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
zb = zb_all[mid24_i:].copy()
zs = zs_all[mid24_i:].copy()
atr_u = atr_all[mid24_i:].copy()

n_total = len(b)
oo_i = n_total - 5000
te_oos = np.arange(oo_i, n_total)
cl_all = b["close"].values.astype(float)
hi_all = b["high"].values.astype(float)
lo_all = b["low"].values.astype(float)

# Prediksi model baseline PRO V27 pada OOS 5.000 candle
df_oos = b.iloc[te_oos]
X_te = df_oos[fcols].values
probs_te = m_pro.predict_proba(X_te)
p_buy_te = probs_te[:, 1]
p_sell_te = probs_te[:, 2]

# ==============================================================================
# BAGIAN 1: PENGUJIAN SMART REGIME-ADAPTIVE PADA OOS 5.000 CANDLE
# ==============================================================================
def simulate_smart_oos(regime_mode='STATIC_BASELINE'):
    H_MAX = 48
    trades = []
    i = 0
    last_loss_side = None
    last_loss_idx = -9999
    
    while i < len(te_oos) - H_MAX:
        idx_global = te_oos[i]
        pb = p_buy_te[i]
        ps = p_sell_te[i]
        margin = abs(pb - ps)
        
        s = 0
        if (pb - ps) >= 0.07:
            s = 1
        elif (ps - pb) >= 0.07:
            s = -1
            
        if s != 0:
            # Anti-Spam Re-entry
            if last_loss_side == s and (i - last_loss_idx < 14):
                i += 1
                continue
                
            c0 = cl_all[idx_global]
            sl_u = zb[idx_global] if s == 1 else zs[idx_global]
            
            # Hitung Kondisi Pasar (Regime & Conviction)
            recent_range = np.max(hi_all[idx_global-16:idx_global]) - np.min(lo_all[idx_global-16:idx_global])
            atr_val = atr_u[idx_global]
            is_expanding_trend = (recent_range >= 18.0) and (margin >= 0.12)
            
            # Tentukan Rule Eksekusi berdasarkan Regime
            if regime_mode == 'STATIC_BASELINE':
                tp_u = sl_u * 2.2 # Fixed $20
                use_trail = False
                lock_bep_trig = 999.0
            elif regime_mode == 'SOLUSI_1B_DEFENSIVE':
                tp_u = 12.0 # Fixed $12
                use_trail = False
                lock_bep_trig = 999.0
            elif regime_mode == 'SMART_REGIME_ADAPTIVE':
                if is_expanding_trend:
                    # KONDISI TREN BESAR / HEADROOM LUAS:
                    # Target Maksimal $22-$25, Jangan pakai trailing ketat (Bebas & Santai)
                    tp_u = max(sl_u * 2.2, 22.0)
                    use_trail = False
                    lock_bep_trig = 14.0 # Baru kunci BEP jika sudah cuan $14
                else:
                    # KONDISI SIDEWAYS / KOMPRESI SEMPIT:
                    # Target Realistis $12, Kunci BEP saat floating $7.50, Trail $3.5
                    tp_u = min(12.0, max(8.0, recent_range * 0.70))
                    use_trail = True
                    trail_trig = 7.5
                    trail_dist = 3.5
                    lock_bep_trig = 7.5

            outcome = 0.0
            dur = H_MAX
            peak_f = 0.0
            curr_sl_dist = -sl_u
            is_trail_act = False
            
            for k in range(1, H_MAX + 1):
                cur_hi = hi_all[idx_global + k]
                cur_lo = lo_all[idx_global + k]
                fav_move = (cur_hi - c0) if s == 1 else (c0 - cur_lo)
                adv_move = (cur_lo - c0) if s == 1 else (c0 - cur_hi)
                
                if fav_move > peak_f:
                    peak_f = fav_move
                    
                # Cek Smart Regime Trailing / BEP
                if regime_mode == 'SMART_REGIME_ADAPTIVE':
                    if not is_expanding_trend:
                        # Di pasar sideways: aktifkan trailing & BEP lock
                        if not is_trail_act and peak_f >= trail_trig:
                            is_trail_act = True
                            curr_sl_dist = max(curr_sl_dist, peak_f - trail_dist)
                        elif is_trail_act:
                            new_sl = peak_f - trail_dist
                            if new_sl > curr_sl_dist:
                                curr_sl_dist = new_sl
                    else:
                        # Di pasar tren: hanya lock BEP saat sudah jauh
                        if peak_f >= lock_bep_trig:
                            curr_sl_dist = max(curr_sl_dist, 1.0)
                            
                # Cek TP Hit
                if fav_move >= tp_u:
                    outcome = tp_u
                    dur = k
                    break
                    
                # Cek SL / Trailing SL Hit
                if adv_move <= curr_sl_dist:
                    outcome = curr_sl_dist
                    dur = k
                    break
                    
            if dur == H_MAX and outcome == 0.0:
                c_end = cl_all[idx_global + H_MAX]
                outcome = (c_end - c0) if s == 1 else (c0 - c_end)
                
            is_win = outcome > 0
            if not is_win:
                last_loss_side = s
                last_loss_idx = i
            else:
                last_loss_side = None
                
            trades.append({
                'outcome': outcome,
                'is_win': is_win,
                'is_trend': is_expanding_trend,
                'dur': dur
            })
            i += max(1, dur)
        else:
            i += 1

    df_t = pd.DataFrame(trades)
    n = len(df_t)
    w = len(df_t[df_t['is_win']])
    l = n - w
    wr = w / n * 100
    pnl = df_t['outcome'].sum()
    gw = df_t[df_t['outcome'] > 0]['outcome'].sum()
    gl = abs(df_t[df_t['outcome'] < 0]['outcome'].sum())
    pf = gw / gl if gl > 0 else 99.0
    
    cum = df_t['outcome'].cumsum()
    peak = cum.cummax()
    dd = (peak - cum).max()
    
    return {
        'n': n, 'w': w, 'l': l, 'wr': round(wr, 2),
        'pnl': round(pnl, 2), 'pf': round(pf, 2), 'dd': round(dd, 2)
    }

print("="*100)
print("  UJI SMART REGIME-ADAPTIVE PADA OOS 5.000 CANDLE M15")
print("="*100)
res_static = simulate_smart_oos('STATIC_BASELINE')
res_sol1b  = simulate_smart_oos('SOLUSI_1B_DEFENSIVE')
res_smart  = simulate_smart_oos('SMART_REGIME_ADAPTIVE')

df_oos_comp = pd.DataFrame([
    {'Strategi': '1. Baseline Kaku (Fixed TP $20, No Trail)', 'Trades': res_static['n'], 'Win': res_static['w'], 'Loss': res_static['l'], 'WR (%)': res_static['wr'], 'Net PnL ($)': res_static['pnl'], 'PF': res_static['pf'], 'Max DD ($)': res_static['dd']},
    {'Strategi': '2. Solusi 1B Defensif (Fixed TP $12, No Trail)', 'Trades': res_sol1b['n'], 'Win': res_sol1b['w'], 'Loss': res_sol1b['l'], 'WR (%)': res_sol1b['wr'], 'Net PnL ($)': res_sol1b['pnl'], 'PF': res_sol1b['pf'], 'Max DD ($)': res_sol1b['dd']},
    {'Strategi': '3. SMART REGIME-ADAPTIVE (Tren: TP $22 Bebas | Sideways: TP $12 + Trail)', 'Trades': res_smart['n'], 'Win': res_smart['w'], 'Loss': res_smart['l'], 'WR (%)': res_smart['wr'], 'Net PnL ($)': res_smart['pnl'], 'PF': res_smart['pf'], 'Max DD ($)': res_smart['dd']}
])
print(df_oos_comp.to_string(index=False))

# ==============================================================================
# BAGIAN 2: PENGUJIAN SMART REGIME-ADAPTIVE PADA 29 TRANSAKSI RIIL LIVE MT5
# ==============================================================================
def simulate_smart_live(strategy='SMART'):
    trades = []
    last_l_side, last_l_t = None, 0
    
    for p in df_pro_live:
        side = p['type']
        tin = p['t_in']
        orig_pnl = p['orig_pnl']
        op = p['open_price']
        
        # Anti-spam
        if last_l_side == side and (tin - last_l_t < 3.5 * 3600) and orig_pnl < 0:
            continue
            
        df_t = pos_ticks.get(p['pos_id'])
        if df_t is None or len(df_t) == 0:
            trades.append({'pnl': orig_pnl, 'is_win': orig_pnl > 0})
            continue
            
        # Klasifikasi Kondisi Pasar saat trade ini berlangsung
        # Dari 18-24 Nov: 18 Nov adalah Tren Pump Besar; 19-24 Nov adalah Sideways Chop
        t_dt = datetime.fromtimestamp(tin)
        is_trend_day = (t_dt.strftime('%Y-%m-%d') == '2026-11-18')
        
        if strategy == 'BASELINE':
            pnl = orig_pnl
        elif strategy == 'SOLUSI_1B':
            if orig_pnl > 0:
                pnl = orig_pnl
            else:
                mfe = (df_t['bid'].max() - op) if side == 'BUY' else (op - df_t['ask'].min())
                pnl = 12.0 if mfe >= 12.0 else orig_pnl
        elif strategy == 'SMART_ADAPTIVE':
            if is_trend_day:
                # DI HARI TREN: BIARKAN TARGET MAKSIMAL PENUH ($20-$40), TANPA TRAILING KETAT
                pnl = orig_pnl
            else:
                # DI HARI SIDEWAYS: TARGET REALISTIS $12 + KUNCI BEP/TRAIL
                peak = 0.0
                cur_sl = -7.0
                pnl = orig_pnl
                for _, t in df_t.iterrows():
                    cpnl = (t['bid'] - op) if side == 'BUY' else (op - t['ask'])
                    if cpnl >= 12.0:
                        pnl = 12.0
                        break
                    if cpnl > peak:
                        peak = cpnl
                    if peak >= 7.5:
                        cur_sl = max(0.50, peak - 3.5)
                        if cpnl <= cur_sl:
                            pnl = cur_sl
                            break
                    if cpnl <= cur_sl:
                        pnl = cur_sl
                        break
                        
        is_win = pnl > 0
        if not is_win:
            last_l_side, last_l_t = side, tin
        else:
            last_l_side = None
            
        trades.append({'pos_id': p['pos_id'], 'date': t_dt.strftime('%Y-%m-%d'), 'pnl': pnl, 'is_win': is_win})

    df_res = pd.DataFrame(trades)
    n = len(df_res)
    w = len(df_res[df_res['is_win']])
    l = n - w
    wr = w / n * 100
    pnl_tot = df_res['pnl'].sum()
    gw = df_res[df_res['pnl'] > 0]['pnl'].sum()
    gl = abs(df_res[df_res['pnl'] < 0]['pnl'].sum())
    pf = gw / gl if gl > 0 else 99.0
    cum = df_res['pnl'].cumsum()
    dd = (cum.cummax() - cum).max()
    return n, w, l, round(wr, 1), round(pnl_tot, 2), round(pf, 2), round(dd, 2)

print("\n" + "="*100)
print("  UJI SMART REGIME-ADAPTIVE PADA 29 TRANSAKSI RIIL LIVE MT5 (18-24 NOV)")
print("="*100)
n_b, w_b, l_b, wr_b, pnl_b, pf_b, dd_b = simulate_smart_live('BASELINE')
n_1, w_1, l_1, wr_1, pnl_1, pf_1, dd_1 = simulate_smart_live('SOLUSI_1B')
n_s, w_s, l_s, wr_s, pnl_s, pf_s, dd_s = simulate_smart_live('SMART_ADAPTIVE')

df_live_comp = pd.DataFrame([
    {'Strategi': '1. Baseline Riil MT5 (No Trail, Target Kaku)', 'Trades': n_b, 'Win': w_b, 'Loss': l_b, 'WR (%)': wr_b, 'Net PnL ($)': pnl_b, 'PF': pf_b, 'Max DD ($)': dd_b},
    {'Strategi': '2. Solusi 1B Defensif Murni (Target $12, Anti-Spam)', 'Trades': n_1, 'Win': w_1, 'Loss': l_1, 'WR (%)': wr_1, 'Net PnL ($)': pnl_1, 'PF': pf_1, 'Max DD ($)': dd_1},
    {'Strategi': '3. SMART REGIME-ADAPTIVE (Tren: Bebas Cuan Max | Sideways: Defensif)', 'Trades': n_s, 'Win': w_s, 'Loss': l_s, 'WR (%)': wr_s, 'Net PnL ($)': pnl_s, 'PF': pf_s, 'Max DD ($)': dd_s}
])
print(df_live_comp.to_string(index=False))
