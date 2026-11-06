import sys, os, datetime, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
import openpyxl
import joblib

sys.path.insert(0, '.')
from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features

print("="*115)
print("🔬 SIMULASI & UJI KOMPARASI HEAD-TO-HEAD PADA 1 MINGGU TERAKHIR (22 OKTOBER - 28 OKTOBER 2026)")
print("="*115)

# 1. Ambil Data Aktual 69 Trade Live Forward Testing dari Excel
excel_skripsi = 'Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx'
wb = openpyxl.load_workbook(excel_skripsi, data_only=True)
ws = wb['Trade Log Skripsi 65F (v5.2)']
rows = list(ws.iter_rows(values_only=True))
df_actual = pd.DataFrame(rows[1:], columns=rows[0])
df_actual = df_actual[df_actual['Ticket Posisi'].astype(str).str.strip().str.isnumeric()].copy()
df_actual['Profit'] = df_actual['Profit ($ USD)'].astype(float)
df_actual['Cum'] = df_actual['Profit'].cumsum()
peak_act = df_actual['Cum'].cummax()
dd_act = (peak_act - df_actual['Cum']).max()
win_act = (df_actual['Profit'] > 0).sum()
loss_act = (df_actual['Profit'] < 0).sum()
pnl_act = df_actual['Profit'].sum()
wr_act = (win_act / len(df_actual)) * 100.0
gwin_act = df_actual[df_actual['Profit'] > 0]['Profit'].sum()
gloss_act = abs(df_actual[df_actual['Profit'] < 0]['Profit'].sum())
pf_act = round(gwin_act / max(0.01, gloss_act), 2)

# 2. Ambil Semua Candle M15 1 Minggu Terakhir dari MT5
if not mt5.initialize():
    print("MT5 Failed")
    sys.exit(1)

t_start = datetime.datetime(2026, 10, 22, 0, 0, 0)
t_end   = datetime.datetime(2026, 10, 28, 23, 59, 59)
r15 = mt5.copy_rates_range('XAUUSD', mt5.TIMEFRAME_M15, t_start, t_end)
r_h1 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H1, 0, 1000)
r_h4 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H4, 0, 500)
mt5.shutdown()

df_m = pd.DataFrame(r15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(r_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(r_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)

df_feats = extract_canonical_65_features(df_m, df_1, df_4)
X_1week = df_feats[CANONICAL_65]

# Load Model Champion
clf = joblib.load('model_champion_regularized_25k.pkl')
probs = clf.predict_proba(X_1week)

df_bars = df_m.copy().reset_index()

# 3. Fungsi Simulasi Fleksibel
def simulate_week(mode_name, th_entry=0.38, use_bep=False, require_zone=True, tp_val=8.50, sl_val=6.50):
    trades = []
    holding = False
    entry_idx = 0
    pos_type = None
    entry_p = sl_p = tp_p = peak_f = 0.0
    
    n_bars = len(df_bars)
    for i in range(n_bars - 1):
        c_bar = df_bars.iloc[i]
        c_time = c_bar['time']
        c_close = c_bar['close']
        c_high  = c_bar['high']
        c_low   = c_bar['low']
        
        # Kelola posisi jika aktif
        if holding:
            bars_held = i - entry_idx
            if pos_type == 'BUY':
                curr_profit = (c_close - entry_p) * 1.0 # 0.01 lot (1 oz = $1 per $1 price move)
                high_profit = (c_high - entry_p) * 1.0
                peak_f = max(peak_f, high_profit)
                
                # BEP Lock (+0.40 pada profit 25 pips, +$2 pada 40 pips)
                if use_bep:
                    if peak_f >= 4.00 and sl_p < entry_p + 0.20:
                        sl_p = entry_p + 0.20
                    elif peak_f >= 2.50 and sl_p < entry_p + 0.04:
                        sl_p = entry_p + 0.04
                        
                if c_low <= sl_p:
                    pnl = (sl_p - entry_p) * 1.0
                    trades.append({'time': c_time, 'type': 'BUY', 'pnl': pnl})
                    holding = False
                elif c_high >= tp_p:
                    pnl = (tp_p - entry_p) * 1.0
                    trades.append({'time': c_time, 'type': 'BUY', 'pnl': pnl})
                    holding = False
                elif bars_held >= 16:
                    trades.append({'time': c_time, 'type': 'BUY', 'pnl': curr_profit})
                    holding = False

            elif pos_type == 'SELL':
                curr_profit = (entry_p - c_close) * 1.0
                high_profit = (entry_p - c_low) * 1.0
                peak_f = max(peak_f, high_profit)
                
                if use_bep:
                    if peak_f >= 4.00 and sl_p > entry_p - 0.20:
                        sl_p = entry_p - 0.20
                    elif peak_f >= 2.50 and sl_p > entry_p - 0.04:
                        sl_p = entry_p - 0.04
                        
                if c_high >= sl_p:
                    pnl = (entry_p - sl_p) * 1.0
                    trades.append({'time': c_time, 'type': 'SELL', 'pnl': pnl})
                    holding = False
                elif c_low <= tp_p:
                    pnl = (entry_p - tp_p) * 1.0
                    trades.append({'time': c_time, 'type': 'SELL', 'pnl': pnl})
                    holding = False
                elif bars_held >= 16:
                    trades.append({'time': c_time, 'type': 'SELL', 'pnl': curr_profit})
                    holding = False
            continue

        # Evaluasi sinyal baru
        p_noise, p_buy, p_sell = probs[i]
        
        # Fitur zona struktural
        dist_sup = df_feats['Dist_Support'].iloc[i]
        dist_res = df_feats['Dist_Resistance'].iloc[i]
        h1_bull  = df_feats['Trend_H1_Bull'].iloc[i]
        eff_ratio = df_feats['Efficiency_Ratio_10'].iloc[i]
        macro_align = df_feats['Macro_Alignment'].iloc[i]
        
        # Zone filter:
        # Jika require_zone=True, model hanya masuk jika:
        # BUY: Di dekat Support (pullback) atau Breakout impulsif, dan BUKAN di pucuk resistance saat jenuh
        # SELL: Di dekat Resistance (pullback) atau Breakdown impulsif, dan BUKAN saat Macro Bullish kuat!
        zone_buy_ok = True
        zone_sell_ok = True
        
        if require_zone:
            # Dilarang SELL jika Macro Alignment = +1 (H1 & H4 Full Bullish)
            if macro_align == 1 and h1_bull == 1:
                zone_sell_ok = False
            # Dilarang BUY jika Macro Alignment = -1 (H1 & H4 Full Bearish)
            if macro_align == -1 and h1_bull == 0:
                zone_buy_ok = False
            # Dilarang SELL di dasar support jika jenuh
            if dist_sup <= 0.0010:
                zone_sell_ok = False
            # Dilarang BUY di pucuk resistance jika jenuh
            if dist_res <= 0.0010 and eff_ratio > 0.8:
                zone_buy_ok = False
                
        if p_buy >= th_entry and p_buy > p_sell and p_buy > p_noise and zone_buy_ok:
            holding = True
            pos_type = 'BUY'
            entry_idx = i
            entry_p = c_close
            sl_p = entry_p - sl_val
            tp_p = entry_p + tp_val
            peak_f = 0.0
        elif p_sell >= th_entry and p_sell > p_buy and p_sell > p_noise and zone_sell_ok:
            holding = True
            pos_type = 'SELL'
            entry_idx = i
            entry_p = c_close
            sl_p = entry_p + sl_val
            tp_p = entry_p - tp_val
            peak_f = 0.0
            
    dft = pd.DataFrame(trades)
    if len(dft) == 0:
        return {'total': 0, 'win': 0, 'bep': 0, 'loss': 0, 'wr': 0.0, 'pnl': 0.0, 'pf': 0.0, 'max_dd': 0.0, 'tpd': 0.0, 'weeks_to_100': 999.0}
    
    total = len(dft)
    win = (dft['pnl'] > 0.25).sum()
    bep = ((dft['pnl'] >= 0.0) & (dft['pnl'] <= 0.25)).sum()
    loss = (dft['pnl'] < 0.0).sum()
    wr = (win / total) * 100.0
    net_pnl = dft['pnl'].sum()
    gross_win = dft[dft['pnl'] > 0]['pnl'].sum()
    gross_loss = abs(dft[dft['pnl'] < 0]['pnl'].sum())
    pf = round(gross_win / max(0.01, gross_loss), 2)
    cum = dft['pnl'].cumsum()
    dd = (cum.cummax() - cum).max()
    tpd = round(total / 6.0, 2) # 6 trading days
    weeks_to_100 = round(100.0 / (tpd * 5.0), 1) # 5 hari kerja per minggu
    
    return {
        'total': total, 'win': win, 'bep': bep, 'loss': loss,
        'wr': round(wr, 1), 'pnl': round(net_pnl, 2), 'pf': pf,
        'max_dd': round(dd, 2), 'tpd': tpd, 'weeks_to_100': weeks_to_100
    }

# 4. Jalankan Berbagai Varian dan Print Tabel Perbandingan
print("\n" + "="*125)
print(f"{'Strategi / Konfigurasi Model':<55} | {'Trades':<6} | {'W / B / L':<10} | {'WinRate':<8} | {'Net PnL ($)':<12} | {'PF':<5} | {'Max DD':<8} | {'Trade/Hari':<10} | {'Target 100 Trade':<16}")
print("="*125)

# Baseline Aktual
print(f"{'1. AKTUAL FORWARD TEST (Model Lama yang Crash)':<55} | {len(df_actual):<6} | {win_act}/0/{loss_act:<6} | {wr_act:>6.1f}% | ${pnl_act:>10.2f} | {pf_act:>4.2f} | ${dd_act:>7.2f} | {round(len(df_actual)/6.0, 2):>9.2f} | {'Selesai (~1.5 mgg)':<16}")

# Uji Varian Model Baru
sim_configs = [
    ("2. SKRIPSI FAST: Fixed TP/SL + Valid Zone (th >= 37%)", 0.37, False, True, 8.50, 6.50),
    ("3. SKRIPSI BALANCED: Fixed TP/SL + Valid Zone (th >= 38%)", 0.38, False, True, 8.50, 6.50),
    ("4. SKRIPSI SELECTIVE: Fixed TP/SL + Valid Zone (th >= 40%)", 0.40, False, True, 8.50, 6.50),
    ("5. PRO COMMERCIAL: Smart BEP Lock + Valid Zone (th >= 37%)", 0.37, True, True, 8.50, 6.50),
    ("6. PRO COMMERCIAL: Smart BEP Lock + Valid Zone (th >= 38%)", 0.38, True, True, 8.50, 6.50),
    ("7. PRO HIGH-SPEED SCALPER (TP $7.0 / SL $5.5 + BEP)", 0.37, True, True, 7.00, 5.50),
]

for label, th, bep, req_z, tp, sl in sim_configs:
    res = simulate_week(label, th_entry=th, use_bep=bep, require_zone=req_z, tp_val=tp, sl_val=sl)
    wbl_str = f"{res['win']}/{res['bep']}/{res['loss']}"
    target_str = f"~{res['weeks_to_100']} Minggu"
    print(f"{label:<55} | {res['total']:<6} | {wbl_str:<10} | {res['wr']:>6.1f}% | ${res['pnl']:>10.2f} | {res['pf']:>4.2f} | ${res['max_dd']:>7.2f} | {res['tpd']:>9.2f} | {target_str:<16}")

print("="*125)
