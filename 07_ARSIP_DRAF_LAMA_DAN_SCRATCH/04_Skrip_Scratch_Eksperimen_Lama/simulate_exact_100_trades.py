import sys, os, warnings, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd
import MetaTrader5 as mt5

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("Gagal MT5")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 10000)
rates_h1 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 4000)
rates_h4 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 1500)
try: rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 10000)
except Exception: rates_dxy = None
mt5.shutdown()

df = pd.DataFrame(rates_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(rates_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4 = pd.DataFrame(rates_h4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_dxy = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65
df_65 = extract_65_features(df, df_h1, df_h4, df_dxy)

test_65 = df_65.iloc[-5000:].copy()
m_sk = joblib.load(os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl"))
probs = m_sk.predict_proba(test_65[FEATURES_65].values)

# Simulasi 100 Trade Pertama OOS
closes = test_65['close'].values; highs = test_65['high'].values; lows = test_65['low'].values
n = len(closes)

def simulate_100_trades(lot, tp_val=4.50, sl_val=6.50, hor=8):
    trades = []; i = 0
    lot_mul = lot / 0.01
    friction = 0.35 * lot_mul
    
    while i < n - hor - 1 and len(trades) < 100:
        pb = probs[i][1]; ps = probs[i][2]; pn = probs[i][0]
        sig = None
        if pb >= 0.45 and pb > ps and pb > pn: sig = "BUY"
        elif ps >= 0.45 and ps > pb and ps > pn: sig = "SELL"
        
        if sig is None:
            i += 1
            continue
            
        p0 = closes[i]; hit = None; held = 0
        for s in range(1, hor + 1):
            h = highs[i+s]; l = lows[i+s]; held = s
            if sig == "BUY":
                if l <= (p0 - sl_val): hit = "LOSS"; break
                if h >= (p0 + tp_val): hit = "WIN"; break
            else:
                if h >= (p0 + sl_val): hit = "LOSS"; break
                if l <= (p0 - tp_val): hit = "WIN"; break
                
        pnl_move = 0.0
        if hit == "WIN": pnl_move = tp_val
        elif hit == "LOSS": pnl_move = -sl_val
        else:
            diff = (closes[i+hor] - p0) if sig == "BUY" else (p0 - closes[i+hor])
            pnl_move = diff
            
        pnl_usd = (pnl_move * lot_mul) - friction
        trades.append({
            'pnl': pnl_usd,
            'hit': 'WIN' if pnl_usd > 0 else 'LOSS',
            'held_bars': held,
            'sig': sig
        })
        i += max(1, held)
        
    tdf = pd.DataFrame(trades)
    wins = len(tdf[tdf['pnl'] > 0])
    wr = (wins / len(tdf)) * 100
    tot_pnl = tdf['pnl'].sum()
    gw = tdf[tdf['pnl'] > 0]['pnl'].sum()
    gl = abs(tdf[tdf['pnl'] <= 0]['pnl'].sum())
    pf = gw / (gl + 1e-6)
    
    cum = tdf['pnl'].cumsum()
    peak = np.maximum.accumulate(cum)
    max_dd = (peak - cum).max()
    
    return {
        "trades": len(tdf),
        "wr": wr,
        "tot_pnl": tot_pnl,
        "pf": pf,
        "max_dd": max_dd,
        "gw": gw,
        "gl": gl
    }

print("="*100)
print("HASIL SIMULASI EXACT 100 TRADE PERTAMA PADA DATA TAK TERLIHAT (OOS):")
print("="*100)
for lot in [0.01, 0.02, 0.03]:
    r = simulate_100_trades(lot)
    print(f"📌 Lot {lot:.2f} (Modal Awal $500.00):")
    print(f"   Total Trade         : {r['trades']} Transaksi")
    print(f"   Win Rate            : {r['wr']:.1f}% ({int(r['wr'])} Menang, {100 - int(r['wr'])} Kalah)")
    print(f"   Total Gross Profit  : +${r['gw']:.2f}")
    print(f"   Total Gross Loss    : -${r['gl']:.2f}")
    print(f"   NET PROFIT BERSIH   : ${r['tot_pnl']:+.2f} USD")
    print(f"   ROI (% Modal $500)  : {r['tot_pnl']/500*100:+.1f}%")
    print(f"   Profit Factor       : {r['pf']:.2f}")
    print(f"   Max Drawdown        : -${r['max_dd']:.2f} ({(r['max_dd']/500)*100:.1f}% modal)\n")
