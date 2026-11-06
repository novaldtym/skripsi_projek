import sys, os, warnings, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd

from audit_resmi_skripsi65_vs_pro89_apple_to_apple import p_sk_3c, test_65, run_simulation

# Mari kita telusuri Trade-by-Trade Skripsi 65F (3-Class Thresh 52%)
closes = test_65['close'].values; highs = test_65['high'].values; lows = test_65['low'].values
times  = test_65.index
n = len(closes)

lot = 0.01; lot_mul = lot / 0.01; fric_usd = 0.35 * lot_mul
tp_val = 6.50; sl_val = 6.50; horizon = 8; thresh = 0.52

trades = []; i = 0
while i < n - horizon - 1:
    pn = p_sk_3c[i][0]; pb = p_sk_3c[i][1]; ps = p_sk_3c[i][2]
    sig = None
    if pb >= thresh and pb > ps and pb > pn: sig = "BUY"
    elif ps >= thresh and ps > pb and ps > pn: sig = "SELL"
    
    if sig is None:
        i += 1
        continue
        
    p0 = closes[i]; hit = None; held = 0
    cur_sl = (p0 - sl_val) if sig == "BUY" else (p0 + sl_val)
    cur_tp = (p0 + tp_val) if sig == "BUY" else (p0 - tp_val)
    t1 = False; t2 = False; pnl_m = 0.0
    
    for s in range(1, horizon + 1):
        hi = highs[i+s]; lo = lows[i+s]; held = s
        if sig == "BUY":
            fl = hi - p0
            if fl >= 4.50 and not t2: cur_sl = max(cur_sl, p0 + 2.50); t2 = True
            elif fl >= 2.50 and not t1 and not t2: cur_sl = max(cur_sl, p0 + 0.30); t1 = True
            if hi >= cur_tp: pnl_m = tp_val; hit = "TP"; break
            elif lo <= cur_sl: pnl_m = cur_sl - p0; hit = "SL"; break
        else:
            fl = p0 - lo
            if fl >= 4.50 and not t2: cur_sl = min(cur_sl, p0 - 2.50); t2 = True
            elif fl >= 2.50 and not t1 and not t2: cur_sl = min(cur_sl, p0 - 0.30); t1 = True
            if lo <= cur_tp: pnl_m = tp_val; hit = "TP"; break
            elif hi >= cur_sl: pnl_m = p0 - cur_sl; hit = "SL"; break
    else:
        pnl_m = (closes[i+horizon] - p0) if sig == "BUY" else (p0 - closes[i+horizon])
        
    pnl_usd = (pnl_m * lot_mul) - fric_usd
    trades.append({
        'time': times[i],
        'pnl': pnl_usd,
        'hit': hit if hit else 'TIMEOUT'
    })
    i += max(1, held)

tdf = pd.DataFrame(trades)
tdf['cum_pnl'] = tdf['pnl'].cumsum()

print("="*90)
print("ANALISIS TAHAP-DEMI-TAHAP PERJALANAN EKUITAS SKRIPSI 65F (LOT 0.01):")
print("="*90)
print(f"Total Transaksi Terkumpul: {len(tdf)} Trade dalam 52 Hari Bursa")
print(f"Trade   1 s/d 100 : {tdf.iloc[0]['time']} s/d {tdf.iloc[99]['time']}")
print(f"   Net PnL Blok 1 (Trade   1 - 100) : ${tdf.iloc[:100]['pnl'].sum():+.2f} USD")
print(f"   Akumulasi PnL di Trade 100       : ${tdf.iloc[99]['cum_pnl']:+.2f} USD")

if len(tdf) >= 200:
    print(f"\nTrade 101 s/d 200 : {tdf.iloc[100]['time']} s/d {tdf.iloc[199]['time']}")
    print(f"   Net PnL Blok 2 (Trade 101 - 200) : ${tdf.iloc[100:200]['pnl'].sum():+.2f} USD")
    print(f"   Akumulasi PnL di Trade 200       : ${tdf.iloc[199]['cum_pnl']:+.2f} USD")

if len(tdf) >= 300:
    print(f"\nTrade 201 s/d 300 : {tdf.iloc[200]['time']} s/d {tdf.iloc[299]['time']}")
    print(f"   Net PnL Blok 3 (Trade 201 - 300) : ${tdf.iloc[200:300]['pnl'].sum():+.2f} USD")
    print(f"   Akumulasi PnL di Trade 300       : ${tdf.iloc[299]['cum_pnl']:+.2f} USD")

if len(tdf) >= 400:
    print(f"\nTrade 301 s/d 400 : {tdf.iloc[300]['time']} s/d {tdf.iloc[399]['time']}")
    print(f"   Net PnL Blok 4 (Trade 301 - 400) : ${tdf.iloc[300:400]['pnl'].sum():+.2f} USD")
    print(f"   Akumulasi PnL di Trade 400       : ${tdf.iloc[399]['cum_pnl']:+.2f} USD")

sisa = tdf.iloc[400:]
if len(sisa) > 0:
    print(f"\nTrade 401 s/d {len(tdf)} : {sisa.iloc[0]['time']} s/d {sisa.iloc[-1]['time']}")
    print(f"   Net PnL Blok Sisa                : ${sisa['pnl'].sum():+.2f} USD")
    print(f"   Akumulasi PnL Akhir (52 Hari)    : ${tdf.iloc[-1]['cum_pnl']:+.2f} USD")

peak = tdf['cum_pnl'].max()
peak_idx = tdf['cum_pnl'].idxmax()
trough_after_peak = tdf.iloc[peak_idx:]['cum_pnl'].min()
print(f"\n🔍 Puncak Ekuitas Tertinggi Terjadi di Trade ke-{peak_idx+1} ({tdf.iloc[peak_idx]['time']}) : ${peak:+.2f} USD")
print(f"   Drawdown Terendah Setelah Puncak                   : ${trough_after_peak:+.2f} USD")
