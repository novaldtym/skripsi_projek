import sys, os, time, datetime
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import openpyxl

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

print("="*90)
print("📊 RISET EMPIRIS: DISTRIBUSI FLOATING PROFIT (MFE) & TARGET PROFIT REALISTIS M15 XAUUSD")
print("="*90)

# 1. Analisis Riwayat 83 Trade Skripsi & 73 Trade PRO dari Arsip Excel
excel_skripsi_archive = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Model_Terbaru_SMC_Arsip_72_Trades_v42.xlsx")
excel_pro_archive = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Arsip_v60.xlsx")

def analyze_archive_mfe(excel_path, sheet_name="Trade Log Skripsi 65F (v5.2)"):
    if not os.path.exists(excel_path):
        return None
    try:
        df = pd.read_excel(excel_path, sheet_name=sheet_name)
        return df
    except Exception as e:
        return None

# Cek file excel arsip
for p in [excel_skripsi_archive, excel_pro_archive, os.path.join(BASE_DIR, "Evaluasi_Skenario_Trade_Arsip_v42.xlsx")]:
    if os.path.exists(p):
        xl = openpyxl.load_workbook(p, read_only=True)
        print(f"File {os.path.basename(p)} sheets: {xl.sheetnames}")

# 2. Sambungkan MT5 untuk mengambil data candle M15
if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("❌ Gagal terhubung ke MT5")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
print(f"📥 Mengambil 25.000 candle M15 {symbol}...")
rates = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df = pd.DataFrame(rates)
df['time_dt'] = pd.to_datetime(df['time'], unit='s')

print(f"Data candle M15 terkumpul: {len(df)} lilin dari {df['time_dt'].iloc[0]} hingga {df['time_dt'].iloc[-1]}")

# 3. Hitung MFE (Maximum Favorable Excursion) & MAE (Maximum Adverse Excursion)
# Untuk Horizon 5 lilin (75 menit - standar skripsi) dan 10 lilin (150 menit)
# Asumsi: Setiap bar, jika BUY atau SELL, berapa pergerakan maksimum yang dicapai sebelum berbalik?

horizons = [3, 5, 8, 12]
results_buy = {h: [] for h in horizons}
results_sell = {h: [] for h in horizons}

highs = df['high'].values
lows = df['low'].values
closes = df['close'].values
n = len(df)

for i in range(50, n - 15):
    entry_price = closes[i]
    for h in horizons:
        # High dan low selama h candle ke depan
        fut_high = np.max(highs[i+1 : i+1+h])
        fut_low  = np.min(lows[i+1 : i+1+h])
        
        # Untuk BUY:
        mfe_buy = fut_high - entry_price # Floating profit max ($ / pips * 10)
        mae_buy = entry_price - fut_low  # Floating loss max
        results_buy[h].append((mfe_buy, mae_buy))
        
        # Untuk SELL:
        mfe_sell = entry_price - fut_low
        mae_sell = fut_high - entry_price
        results_sell[h].append((mfe_sell, mae_sell))

print("\n" + "="*90)
print("📈 STATISTIK DISTRIBUSI MFE (FLOATING PROFIT MAKSIMUM) PADA M15 GOLD (25.000 CANDLE)")
print("="*90)

tp_levels = [1.50, 2.00, 2.50, 3.00, 3.50, 4.00, 4.50, 5.00, 6.00, 7.00, 8.50, 11.00]

for h in horizons:
    mfe_all = [x[0] for x in results_buy[h]] + [x[0] for x in results_sell[h]]
    mfe_arr = np.array(mfe_all)
    
    print(f"\n--- HORIZON {h} LILIN ({h*15} MENIT) ---")
    print(f"Median MFE: ${np.median(mfe_arr):.2f} | Rata-rata MFE: ${np.mean(mfe_arr):.2f} | Percentile 75%: ${np.percentile(mfe_arr, 75):.2f}")
    
    table_rows = []
    for tp in tp_levels:
        hit_count = np.sum(mfe_arr >= tp)
        hit_rate = (hit_count / len(mfe_arr)) * 100
        table_rows.append((tp, int(tp*10), hit_rate))
    
    print(f"{'Target Profit ($)':<18} | {'Pips':<8} | {'Peluang Tersentuh (%)':<25} | {'Realistis / Kategori':<20}")
    print("-" * 80)
    for tp, pips, hr in table_rows:
        kat = "SANGAT TINGGI (Mudah)" if hr >= 70 else ("TINGGI (Realistis)" if hr >= 50 else ("SEDANG (Butuh Tren)" if hr >= 35 else "RENDAH (Jarang/Greedy)"))
        print(f"${tp:<17.2f} | +{pips:<6} | {hr:<23.1f}% | {kat}")

# 4. Simulasi Ekspektasi Keuntungan Bersih (Expected Value / PnL) untuk berbagai kombinasi TP dan SL
# Pada Horizon 5 Lilin (Thesis Standard)
print("\n" + "="*90)
print("💰 SIMULASI EXPECTANCY MATRIX: MANA TARGET PROFIT YANG MENGHASILKAN PROFIT MAKSIMAL?")
print("(Berdasarkan 50.000 observasi pergerakan harga riil M15 Gold, Horizon 5 Lilin)")
print("="*90)

configs = [
    # (TP, SL, Nama)
    (2.00, 3.00, "Ultra-Scalp ($2.00 / SL $3.00)"),
    (2.50, 3.50, "Scalp Quick ($2.50 / SL $3.50)"),
    (3.00, 4.50, "Realistis Menengah ($3.00 / SL $4.50)"),
    (3.50, 4.50, "Realistis Optimal A ($3.50 / SL $4.50)"),
    (3.50, 5.00, "Realistis Optimal B ($3.50 / SL $5.00)"),
    (4.00, 5.00, "Realistis Balanced ($4.00 / SL $5.00)"),
    (4.50, 5.50, "Swing Pendek ($4.50 / SL $5.50)"),
    (5.00, 6.00, "Semi-Swing ($5.00 / SL $6.00)"),
    (6.00, 6.50, "Target Menengah ($6.00 / SL $6.50)"),
    (8.50, 6.50, "Status Quo Lama ($8.50 / SL $6.50)"),
    (11.00, 6.50, "Status Quo Sniper ($11.00 / SL $6.50)"),
]

# Jalankan simulasi first-touch barrier pada candle M15
# Untuk setiap entry, siapa yang kena duluan dalam 5 candle: TP atau SL?
# (Menggunakan data OHLC bar-by-bar)

print(f"{'Konfigurasi':<32} | {'Win Rate':<10} | {'Total Trades':<12} | {'Profit Factor':<14} | {'Net PnL / Trade':<16} | {'Total Net (USD)':<15}")
print("-" * 105)

for tp, sl, name in configs:
    wins = 0
    losses = 0
    timeouts = 0
    net_pnl = 0.0
    
    # Ambil sampel 5.000 entry acak terdistribusi merata
    step = 5
    for i in range(50, n - 6, step):
        entry_price = closes[i]
        
        # Test BUY
        tp_price = entry_price + tp
        sl_price = entry_price - sl
        hit = None
        for k in range(i+1, i+6):
            # Check worst-case: if both hit in same candle, assume SL first (conservative)
            if lows[k] <= sl_price:
                hit = "LOSS"
                break
            if highs[k] >= tp_price:
                hit = "WIN"
                break
        if hit == "WIN":
            wins += 1
            net_pnl += (tp - 0.15) # Potong spread
        elif hit == "LOSS":
            losses += 1
            net_pnl -= (sl + 0.15)
        else:
            # Timeout at candle 5 close
            diff = closes[i+5] - entry_price - 0.15
            if diff > 0: wins += 1; net_pnl += diff
            else: losses += 1; net_pnl += diff
            timeouts += 1

    total = wins + losses
    wr = (wins / total) * 100 if total > 0 else 0
    gross_win = wins * tp
    gross_loss = losses * sl
    pf = (gross_win / gross_loss) if gross_loss > 0 else 0
    ev = net_pnl / total if total > 0 else 0
    
    print(f"{name:<32} | {wr:<9.1f}% | {total:<12} | {pf:<13.2f} | ${ev:<14.2f} | +${net_pnl:<13.2f}")

