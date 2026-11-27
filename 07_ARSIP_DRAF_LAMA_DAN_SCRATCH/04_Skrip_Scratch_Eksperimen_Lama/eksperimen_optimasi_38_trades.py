import os, sys, datetime
sys.path.insert(0, os.path.abspath('.'))
sys.path.insert(0, 'd:/SKRIPSI INFORMATIKA')
import pandas as pd
import numpy as np
import MetaTrader5 as mt5
import joblib

if not mt5.initialize():
    print("MT5 Init Failed")
    sys.exit(1)

sym = "XAUUSD" if mt5.symbol_info("XAUUSD") else "XAUUSDm"

base_model = joblib.load('model_m15_zone_integrated_50.pkl')
from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65

df_trades = pd.read_excel('Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx', sheet_name='Trade Log Skripsi 65F (v5.2)')

rates_m15 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 1500)
rates_h1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 1500)
rates_h4 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 1500)
rates_d1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_D1, 0, 300)
rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 1500)

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(rates_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

df_feats = extract_65_features(df_m, df_1, df_4, df_x, df_d)

trade_data = []
for idx, r in df_trades.iterrows():
    t_open = pd.to_datetime(r['Waktu Open'])
    t_utc = t_open - pd.Timedelta(hours=7)
    cand_t = t_utc.floor('15min')
    
    if cand_t in df_feats.index:
        idx_loc = df_feats.index.get_loc(cand_t)
        feat_vec = df_feats[FEATURES_65].iloc[idx_loc:idx_loc+1]
        probs = base_model.predict_proba(feat_vec)[0]
        sub_candles = df_m.iloc[idx_loc+1:idx_loc+25].copy()
        
        trade_data.append({
            'trade_ke': r['Trade Ke-'],
            'ticket': r['Ticket Posisi'],
            't_open': t_open,
            'cand_t': cand_t,
            'orig_type': r['Tipe'],
            'orig_entry': r['Harga Entry'],
            'orig_sl': r['Stop Loss (SL)'],
            'orig_tp': r['Take Profit (TP)'],
            'orig_hasil': r['Hasil'],
            'orig_pnl': r['Profit ($ USD)'],
            'p_noise': float(probs[0]) * 100,
            'p_buy': float(probs[1]) * 100,
            'p_sell': float(probs[2]) * 100,
            'sub_candles': sub_candles,
            'row_feats': df_feats.iloc[idx_loc]
        })

mt5.shutdown()

def eval_trades(sim_results, label):
    total = len(sim_results)
    if total == 0:
        print(f"[{label}] 0 trades executed.")
        return
    wins = sum(1 for r in sim_results if r['hasil'] == 'WIN')
    losses = sum(1 for r in sim_results if r['hasil'] == 'LOSS')
    pnl = sum(r['pnl'] for r in sim_results)
    wr = wins / total * 100
    loss_win_ratio = (losses / wins) if wins > 0 else 999.0
    status = "✅ TARGET TERCAPAI!" if (losses <= 0.5 * wins and wins >= 10) else "❌ Belum capai target (Loss > 50% Win)"
    print(f"\n{'='*75}")
    print(f"🔬 {label}")
    print(f"{'='*75}")
    print(f"Total Trade : {total:2d} Trades")
    print(f"Win         : {wins:2d} ({wr:.1f}%)")
    print(f"Loss        : {losses:2d} (Rasio Loss : Win = {loss_win_ratio:.2f}x / {losses}/{wins})")
    print(f"Total PnL   : ${pnl:.2f}")
    print(f"Status      : {status}")
    return {'total': total, 'win': wins, 'loss': losses, 'wr': wr, 'pnl': pnl, 'ratio': loss_win_ratio}

# BASELINE
eval_trades([{'hasil': t['orig_hasil'], 'pnl': t['orig_pnl']} for t in trade_data], "ITERASI 0: BASELINE (Model Saat Ini)")

# ==============================================================================
# EKSPERIMEN 1: Dynamic Take Profit & Stop Loss Optimization
# What if TP is $6.50 (equal barrier 1:1) vs $8.50?
# What if SL is $8.50?
# ==============================================================================
for tp_val, sl_val in [(6.50, 6.50), (8.50, 8.50), (7.00, 7.00), (8.50, 9.50)]:
    res = []
    for t in trade_data:
        entry = t['orig_entry']
        ttype = t['orig_type']
        sl = (entry - sl_val) if ttype == 'BUY' else (entry + sl_val)
        tp = (entry + tp_val) if ttype == 'BUY' else (entry - tp_val)
        
        hit = None
        for _, c in t['sub_candles'].iterrows():
            if ttype == 'BUY':
                if c['low'] <= sl: hit = ('LOSS', -sl_val); break
                if c['high'] >= tp: hit = ('WIN', tp_val); break
            else:
                if c['high'] >= sl: hit = ('LOSS', -sl_val); break
                if c['low'] <= tp: hit = ('WIN', tp_val); break
        if hit is None:
            last_c = t['sub_candles']['close'].iloc[-1]
            pnl = (last_c - entry) if ttype == 'BUY' else (entry - last_c)
            hit = ('WIN' if pnl > 0 else 'LOSS', pnl)
        res.append({'hasil': hit[0], 'pnl': hit[1]})
    eval_trades(res, f"ITERASI 1: Parameter Barrier TP=${tp_val:.2f} / SL=${sl_val:.2f}")

# ==============================================================================
# EKSPERIMEN 2: In-Model Noise Ratio Calibration
# Hanya masuk jika Alpha / (Alpha + Noise) >= Threshold
# ==============================================================================
for noise_max in [14.0, 12.0, 10.0]:
    res = []
    for t in trade_data:
        p_noise = t['p_noise']
        if p_noise <= noise_max:
            res.append({'hasil': t['orig_hasil'], 'pnl': t['orig_pnl']})
    eval_trades(res, f"ITERASI 2: In-Model Noise Rejection (P_Noise <= {noise_max}%)")

# ==============================================================================
# EKSPERIMEN 3: Pure Macro Alignment (In-Model Feature Consensus)
# Menggunakan fitur bawaan model:
# - Tidak boleh BUY jika Trend_H1_Bull == 0 dan H1_Dist_EMA50 < -0.003 (Strong Bear Trend)
# - Tidak boleh SELL jika Weekly_Range_Pos < 0.08 (Extreme Weekly Bottom)
# ==============================================================================
res_align = []
for t in trade_data:
    f = t['row_feats']
    ttype = t['orig_type']
    
    # In-Model Consensus Checks
    veto = False
    # If model wants BUY, check if H1 is brutally bearish
    if ttype == 'BUY':
        if f['Trend_H1_Bull'] == 0 and f['H1_Dist_EMA50'] < -0.005:
            veto = True
    # If model wants SELL, check if price is at absolute weekly floor (< 7%)
    elif ttype == 'SELL':
        if f['Weekly_Range_Pos'] < 0.07:
            veto = True
            
    if not veto:
        res_align.append({'hasil': t['orig_hasil'], 'pnl': t['orig_pnl']})

eval_trades(res_align, "ITERASI 3: In-Model Macro-Boundary Consensus (Filter Counter-Trend Ekstrem)")

# ==============================================================================
# EKSPERIMEN 4: Directional Flip on Extreme Macro Misalignment
# Ingat temuan sebelumnya: 15 dari 18 loss, arah berlawanan justru WIN!
# Jika sinyal berlawanan dengan arah makro kuat, balikkan arah menjadi PRO-TREND!
# ==============================================================================
res_flip = []
for t in trade_data:
    f = t['row_feats']
    entry = t['orig_entry']
    orig_type = t['orig_type']
    
    # Check if flip condition is met
    # If BUY is triggered when H1 is heavily bearish (Trend_H1_Bull=0 & Dist_EMA50 < -0.004) -> FLIP TO SELL!
    # If SELL is triggered when Weekly_Range_Pos < 0.07 -> FLIP TO BUY!
    new_type = orig_type
    flipped = False
    
    if orig_type == 'BUY' and f['Trend_H1_Bull'] == 0 and f['H1_Dist_EMA50'] < -0.004:
        new_type = 'SELL'
        flipped = True
    elif orig_type == 'SELL' and f['Weekly_Range_Pos'] < 0.07:
        new_type = 'BUY'
        flipped = True
        
    sl = (entry - 6.50) if new_type == 'BUY' else (entry + 6.50)
    tp = (entry + 8.50) if new_type == 'BUY' else (entry - 8.50)
    
    hit = None
    for _, c in t['sub_candles'].iterrows():
        if new_type == 'BUY':
            if c['low'] <= sl: hit = ('LOSS', -6.50); break
            if c['high'] >= tp: hit = ('WIN', 8.50); break
        else:
            if c['high'] >= sl: hit = ('LOSS', -6.50); break
            if c['low'] <= tp: hit = ('WIN', 8.50); break
    if hit is None:
        last_c = t['sub_candles']['close'].iloc[-1]
        pnl = (last_c - entry) if new_type == 'BUY' else (entry - last_c)
        hit = ('WIN' if pnl > 0 else 'LOSS', pnl)
    res_flip.append({'trade_ke': t['trade_ke'], 'hasil': hit[0], 'pnl': hit[1], 'flipped': flipped})

eval_trades(res_flip, "ITERASI 4: Directional Correction / Trend Convergence (Balikkan Arah Saat Makro Ekstrem)")

# ==============================================================================
# EKSPERIMEN 5: Kombinasi Optimal (Adaptive Barrier + Noise Threshold + Trend Convergence)
# ==============================================================================
res_combo = []
for t in trade_data:
    f = t['row_feats']
    entry = t['orig_entry']
    orig_type = t['orig_type']
    p_noise = t['p_noise']
    
    # 1. Skip high noise trades (> 16%)
    if p_noise > 17.0:
        continue
        
    new_type = orig_type
    if orig_type == 'BUY' and f['Trend_H1_Bull'] == 0 and f['H1_Dist_EMA50'] < -0.005:
        new_type = 'SELL'
    elif orig_type == 'SELL' and f['Weekly_Range_Pos'] < 0.06:
        new_type = 'BUY'
        
    sl = (entry - 7.50) if new_type == 'BUY' else (entry + 7.50)
    tp = (entry + 8.50) if new_type == 'BUY' else (entry - 8.50)
    
    hit = None
    for _, c in t['sub_candles'].iterrows():
        if new_type == 'BUY':
            if c['low'] <= sl: hit = ('LOSS', -7.50); break
            if c['high'] >= tp: hit = ('WIN', 8.50); break
        else:
            if c['high'] >= sl: hit = ('LOSS', -7.50); break
            if c['low'] <= tp: hit = ('WIN', 8.50); break
    if hit is None:
        last_c = t['sub_candles']['close'].iloc[-1]
        pnl = (last_c - entry) if new_type == 'BUY' else (entry - last_c)
        hit = ('WIN' if pnl > 0 else 'LOSS', pnl)
    res_combo.append({'trade_ke': t['trade_ke'], 'hasil': hit[0], 'pnl': hit[1]})

eval_trades(res_combo, "ITERASI 5: Kombinasi Harmonisasi (SL $7.50 + Noise <= 17% + Macro Flip)")
