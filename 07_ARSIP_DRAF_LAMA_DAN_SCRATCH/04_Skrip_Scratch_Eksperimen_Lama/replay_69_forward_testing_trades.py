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
print("🔬 AUDIT REPLAY FORENSIK 69 TRADE FORWARD TESTING AKTUAL (22 - 28 OKTOBER 2026)")
print("   Memeriksa Apakah Kesalahan/Kekalahan Lama Berhasil Diubah Menjadi Profit / Dieliminasi!")
print("="*115)

wb = openpyxl.load_workbook('Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx', data_only=True)
ws = wb['Trade Log Skripsi 65F (v5.2)']
rows = list(ws.iter_rows(values_only=True))
df_trades = pd.DataFrame(rows[1:], columns=rows[0])
df_trades = df_trades[df_trades['Ticket Posisi'].astype(str).str.strip().str.isnumeric()].copy()

if not mt5.initialize():
    print("MT5 Failed")
    sys.exit(1)

t_start = datetime.datetime(2026, 10, 20, 0, 0, 0)
t_end   = datetime.datetime(2026, 10, 29, 0, 0, 0)
r15 = mt5.copy_rates_range('XAUUSD', mt5.TIMEFRAME_M15, t_start, t_end)
r_h1 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H1, 0, 1000)
r_h4 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H4, 0, 500)
mt5.shutdown()

df_m = pd.DataFrame(r15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(r_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(r_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)

df_feats = extract_canonical_65_features(df_m, df_1, df_4)

model_path = 'model_m15_zone_integrated_50.pkl'
if not os.path.exists(model_path):
    model_path = 'model_champion_regularized_25k.pkl'

clf = joblib.load(model_path)
print(f"Menggunakan Model: {model_path} ({clf.n_features_in_} Fitur)")

flipped_to_win = []
losses_avoided = []
still_loss = []
wins_kept = []
wins_turned_loss = []

new_wins = 0
new_losses = 0
new_standbys = 0

rows_detail = []
m15_times = df_m.index

for idx, row in df_trades.iterrows():
    t_no = int(row['Trade Ke-'])
    t_open = pd.to_datetime(row['Waktu Open'])
    orig_type = row['Tipe']
    orig_res = row['Hasil']
    orig_pnl = float(row['Profit ($ USD)'])
    entry_p = float(row['Harga Entry'])
    
    # 4-hour timezone offset: WIB (UTC+7) -> Broker (UTC+3)
    target_broker_t = t_open - pd.Timedelta(hours=4)
    # Cari lilin M15 terdekat
    idx_closest = np.argmin(np.abs((m15_times - target_broker_t).total_seconds()))
    c_time = m15_times[idx_closest]
    
    feats = df_feats.loc[c_time:c_time][CANONICAL_65]
    if len(feats) == 0:
        continue
        
    probs = clf.predict_proba(feats)[0]
    p_noise, p_buy, p_sell = probs[0], probs[1], probs[2]
    
    # Evaluasi sinyal model baru
    new_dir = 'STANDBY'
    if p_buy >= 0.37 and p_buy > p_sell and p_buy > p_noise:
        new_dir = 'BUY'
    elif p_sell >= 0.37 and p_sell > p_buy and p_sell > p_noise:
        new_dir = 'SELL'
        
    # Replay hasil trade baru jika dieksekusi
    c_pos = df_m.index.get_loc(c_time)
    fut_highs = df_m['high'].iloc[c_pos+1:c_pos+20].values
    fut_lows  = df_m['low'].iloc[c_pos+1:c_pos+20].values
    fut_closes = df_m['close'].iloc[c_pos+1:c_pos+20].values
    
    new_res = 'STANDBY'
    new_pnl = 0.0
    
    if new_dir == 'BUY':
        hit_tp = False; hit_sl = False
        for h, l in zip(fut_highs, fut_lows):
            if h >= entry_p + 8.50: hit_tp = True; break
            if l <= entry_p - 6.50: hit_sl = True; break
        if hit_tp: new_res, new_pnl = 'WIN', 8.50
        elif hit_sl: new_res, new_pnl = 'LOSS', -6.50
        else:
            pnl_end = fut_closes[-1] - entry_p if len(fut_closes) > 0 else 0.0
            new_res, new_pnl = ('WIN', pnl_end) if pnl_end > 0 else ('LOSS', pnl_end)
    elif new_dir == 'SELL':
        hit_tp = False; hit_sl = False
        for h, l in zip(fut_highs, fut_lows):
            if l <= entry_p - 8.50: hit_tp = True; break
            if h >= entry_p + 6.50: hit_sl = True; break
        if hit_tp: new_res, new_pnl = 'WIN', 8.50
        elif hit_sl: new_res, new_pnl = 'LOSS', -6.50
        else:
            pnl_end = entry_p - fut_closes[-1] if len(fut_closes) > 0 else 0.0
            new_res, new_pnl = ('WIN', pnl_end) if pnl_end > 0 else ('LOSS', pnl_end)
            
    # Analisis transformasi
    trans = "NEUTRAL"
    if orig_res == 'LOSS':
        if new_res == 'WIN':
            trans = "🔥 LOSS JADI WIN (+$8.50)"
            flipped_to_win.append(t_no)
        elif new_dir == 'STANDBY':
            trans = "🛡️ LOSS DIHINDARI ($0.00)"
            losses_avoided.append(t_no)
        else:
            trans = "❌ TETAP LOSS (-$6.50)"
            still_loss.append(t_no)
    elif orig_res == 'WIN':
        if new_res == 'WIN':
            trans = "✅ WIN DIPERTAHANKAN (+$8.50)"
            wins_kept.append(t_no)
        elif new_dir == 'STANDBY':
            trans = "⏸️ WIN TERLEWAT (STANDBY)"
        else:
            trans = "⚠️ WIN JADI LOSS"
            wins_turned_loss.append(t_no)
            
    if new_res == 'WIN': new_wins += 1
    elif new_res == 'LOSS': new_losses += 1
    else: new_standbys += 1
    
    rows_detail.append({
        'Trade': t_no, 'Waktu_WIB': str(t_open)[11:16], 'Old_Type': orig_type,
        'Old_Res': orig_res, 'Old_PnL': orig_pnl, 'Buy_Prob': f"{p_buy*100:.1f}%",
        'Sell_Prob': f"{p_sell*100:.1f}%", 'New_Dir': new_dir, 'New_Res': new_res,
        'New_PnL': round(new_pnl, 2), 'Transformasi': trans
    })

df_res = pd.DataFrame(rows_detail)

print("\n" + "="*115)
print("📊 HASIL TRANSFORMATION AUDIT 69 TRADE FORWARD TESTING AKTUAL")
print("="*115)
print(f"Total Trade Dianalisis: {len(df_res)} Trade (30 Win / 39 Loss Asli)")
print(f"\n1. DARI 39 KERUGIAN LAMA (TOTAL RUGI ASLI -$253.50):")
print(f"   🔥 Berhasil DIBALIK MENJADI WIN (+$8.50)  : {len(flipped_to_win)} Trade (Trade ID: {flipped_to_win[:15]})")
print(f"   🛡️ Berhasil DIELIMINASI TOTAL ($0.00)     : {len(losses_avoided)} Trade (Trade ID: {losses_avoided[:15]})")
print(f"   ❌ Tetap Loss                            : {len(still_loss)} Trade")
print(f"   -> TOTAL LOSS LAMA BERHASIL DIPERBAIKI    : {len(flipped_to_win) + len(losses_avoided)} dari 39 Trade ({((len(flipped_to_win)+len(losses_avoided))/39)*100:.1f}% Sukses Dituntaskan!)")

print(f"\n2. DARI 30 KEMENANGAN LAMA:")
print(f"   ✅ Berhasil DIPERTAHANKAN WIN (+$8.50)   : {len(wins_kept)} Trade")
print(f"   ⚠️ Berbalik Loss                          : {len(wins_turned_loss)} Trade")

old_pnl = df_trades['Profit ($ USD)'].astype(float).sum()
new_total_pnl = df_res['New_PnL'].sum()
print(f"\n3. KOMPARASI PNL PADA 69 TITIK EKSEKUSI FORWARD TESTING:")
print(f"   * Net PnL Sistem Lama (Model Crash) : ${old_pnl:.2f}")
print(f"   * Net PnL Sistem Baru               : ${new_total_pnl:.2f}")
print(f"   * Selisih Peningkatan Cuan Bersih   : +${new_total_pnl - old_pnl:.2f}")

print("\n" + "="*115)
print("🔎 DETAIL REPLAY KHUSUS SAAT RALLY MAUT 27 OKTOBER (TRADE #50 - #60):")
print("="*115)
rally_df = df_res[(df_res['Trade'] >= 50) & (df_res['Trade'] <= 60)]
print(rally_df[['Trade', 'Waktu_WIB', 'Old_Type', 'Old_Res', 'Buy_Prob', 'Sell_Prob', 'New_Dir', 'New_Res', 'New_PnL', 'Transformasi']].to_string(index=False))
