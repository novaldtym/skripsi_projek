"""
=============================================================================
ANALISIS MENDALAM: 100 TRADE SAMPLE, PROYEKSI PER BULAN, DAN KONVERSI RUPIAH
=============================================================================
Tujuan:
1. Mengambil blok-blok 100 trade berurutan dari model baru (TP $8.50 / SL $6.50 murni):
   - 100 Trade Pertama
   - 100 Trade Terakhir
   - Rata-rata setiap 100 Trade
2. Menghitung:
   - Win / Loss
   - Win Rate
   - Net Profit dalam USD
   - Max Drawdown
3. Menghitung proyeksi per bulan (~21 hari bursa) dan mengkonversikannya ke Rupiah
   menggunakan kurs JISDOR Bank Indonesia Oktober 2026 (Rp 18.000 / USD).
=============================================================================
"""

import os, sys, warnings
import numpy as np, pandas as pd

warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

from test_pure_in_model_zero_filter import clf, FEATURES_65, test_df

probs = clf.predict_proba(test_df[FEATURES_65].values)
close_t = test_df['close'].values
high_t  = test_df['high'].values
low_t   = test_df['low'].values
n_t     = len(close_t)

tp_val = 8.50
sl_val = 6.50
thresh = 58.0 # 58%
FRICTION = 0.35
MAX_HOLD = 48

KURSRUP_2026 = 18000.0 # Rp 18.000 per USD (JISDOR Bank Indonesia Okt 2026)

act = -1
all_trades = []

for i in range(n_t - MAX_HOLD):
    if i <= act: continue
    p = probs[i]
    pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
    
    sig = None
    if pb >= thresh and pb > ps and pb > pn: sig = 'BUY'
    elif ps >= thresh and ps > pb and ps > pn: sig = 'SELL'
    else: continue
    
    entry = close_t[i]; res = None; pnl = 0.0
    for s in range(1, MAX_HOLD + 1):
        ci = i + s
        if sig == 'BUY':
            if low_t[ci] <= entry - sl_val:
                res = 'LOSS'; pnl = -sl_val - FRICTION; act = ci; break
            if high_t[ci] >= entry + tp_val:
                res = 'WIN'; pnl = tp_val - FRICTION; act = ci; break
        else:
            if high_t[ci] >= entry + sl_val:
                res = 'LOSS'; pnl = -sl_val - FRICTION; act = ci; break
            if low_t[ci] <= entry - tp_val:
                res = 'WIN'; pnl = tp_val - FRICTION; act = ci; break
                
    if res is None:
        cx = close_t[i + MAX_HOLD]
        raw = (cx - entry) if sig == 'BUY' else (entry - cx)
        pnl = raw - FRICTION
        res = 'WIN' if pnl >= 2.0 else ('LOSS' if pnl <= -2.0 else 'BEP')
        act = i + MAX_HOLD
        
    all_trades.append({
        'time': str(test_df.index[i]),
        'sig': sig,
        'res': res,
        'pnl': pnl
    })

df_all = pd.DataFrame(all_trades)
print(f"Total Trade Keseluruhan: {len(df_all)} trade dalam ~52 hari bursa.")

def analyze_block(df_sub, label):
    n = len(df_sub)
    w = len(df_sub[df_sub['res'] == 'WIN'])
    l = len(df_sub[df_sub['res'] == 'LOSS'])
    wr = round(w / n * 100, 1)
    loss_ratio = round(l / w, 2) if w > 0 else 99.0
    pnl_usd = round(df_sub['pnl'].sum(), 2)
    pnl_idr = pnl_usd * KURSRUP_2026
    
    # Drawdown
    cum = df_sub['pnl'].cumsum()
    peak = cum.cummax()
    dd = (peak - cum).max()
    
    return {
        'Blok': label,
        'Trades': n,
        'Win/Loss': f"{w}/{l}",
        'Win Rate': f"{wr}%",
        'Loss/Win': f"{loss_ratio}x",
        'Net USD': f"${pnl_usd:+,.2f}",
        'Net IDR': f"Rp {pnl_idr:+,.0f}",
        'Max DD': f"${dd:.2f}"
    }

blocks = [
    analyze_block(df_all.iloc[:100], "100 Trade Pertama (Bulan ke-1 Awal)"),
    analyze_block(df_all.iloc[100:200], "100 Trade Kedua (Bulan ke-1 Akhir)"),
    analyze_block(df_all.iloc[200:300], "100 Trade Ketiga (Bulan ke-2 Awal)"),
    analyze_block(df_all.iloc[300:400], "100 Trade Keempat (Bulan ke-2 Akhir)"),
    analyze_block(df_all.iloc[-100:], "100 Trade Terakhir (Oktober 2026)"),
]

df_blocks = pd.DataFrame(blocks)

print("\n" + "="*115)
print("📊 EVALUASI KINERJA DALAM SETIAP SAMPEL 100 TRADE (LOT 0.01 / TP $8.50 / SL $6.50)")
print("="*115)
print(df_blocks.to_string(index=False))
print("="*115)

# Rata-rata per 100 trade
avg_100_wins = np.mean([int(b['Win/Loss'].split('/')[0]) for b in blocks])
avg_100_loss = np.mean([int(b['Win/Loss'].split('/')[1]) for b in blocks])
avg_100_usd  = np.mean([float(b['Net USD'].replace('$', '').replace(',', '')) for b in blocks])
avg_100_idr  = avg_100_usd * KURSRUP_2026

print(f"\n💡 RATA-RATA DARI SETIAP 100 TRADE:")
print(f"- Rata-rata Win Rate     : {avg_100_wins:.1f} WIN vs {avg_100_loss:.1f} LOSS ({avg_100_wins}% WR)")
print(f"- Rata-rata Profit 100 Tr: ${avg_100_usd:+,.2f} USD")
print(f"- Nilai Rupiah (IDR)     : Rp {avg_100_idr:+,.0f} (Kurs Rp 18.000/USD)")

# Proyeksi Per Bulan Riil
# 52 hari bursa = ~2.5 bulan kalender
total_usd = df_all['pnl'].sum()
per_month_usd = total_usd / 2.5
per_month_idr = per_month_usd * KURSRUP_2026
trades_per_month = len(df_all) / 2.5

print(f"\n📈 PROYEKSI PER BULAN RIIL (LOT 0.01 - 21 HARI BURSA):")
print(f"- Rata-rata Trade / Bulan: ~{trades_per_month:.0f} Trade")
print(f"- Net Profit / Bulan     : ${per_month_usd:+,.2f} USD")
print(f"- Net Profit / Bulan IDR : Rp {per_month_idr:+,.0f} (Rp {per_month_idr/1e6:.1f} Juta Rupiah per bulan!)")
