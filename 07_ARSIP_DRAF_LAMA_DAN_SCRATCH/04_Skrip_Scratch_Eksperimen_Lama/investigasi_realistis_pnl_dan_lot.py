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
from Eksekusi_Otomatis_Trading_Bot_M15_PRO import extract_77_features, FEATURES_89

print("⚙️ Ekstraksi Causal Zero-Leakage 10.000 candle...")
df_65 = extract_65_features(df, df_h1, df_h4, df_dxy)
df_89 = extract_77_features(df, df_h1, df_h4, df_dxy)

test_65 = df_65.iloc[-5000:].copy()
test_89 = df_89.iloc[-5000:].copy()

m_sk = joblib.load(os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl"))
m_pro = joblib.load(os.path.join(BASE_DIR, "model_m15_pro_pattern_aware.pkl"))

print("Prediksi probabilitas OOS...")
p_sk = m_sk.predict_proba(test_65[FEATURES_65].values)
p_pro = m_pro.predict_proba(test_89[FEATURES_89].values)

# Kita uji Skripsi & PRO pada berbagai gaya manajemen:
# 1. 5-Bar Strict Cut-off (Skripsi Kanonikal)
# 2. Unstrangled Trailing (PRO Style)
# Dengan Lot 0.01, 0.05, 0.10

def simulate_engine(test_df, probs, mode="5bar", tp_val=4.50, sl_val=6.50, max_bars=5, lot=0.01, friction_pip=0.35):
    closes = test_df['close'].values; highs = test_df['high'].values; lows = test_df['low'].values
    opens = test_df['open'].values
    n = len(closes)
    
    # Lot multiplier: In XAUUSD, $1.00 move per 0.01 lot = $1.00 USD.
    # So 0.01 lot = 1.0 multiplier. 0.05 lot = 5.0 multiplier. 0.10 lot = 10.0 multiplier.
    lot_multiplier = lot / 0.01
    friction_usd = friction_pip * lot_multiplier
    
    trades = []; i = 0
    while i < n - max_bars - 1:
        pb = probs[i][1]; ps = probs[i][2]; pn = probs[i][0]
        sig = None
        if pb >= 0.45 and pb > ps and pb > pn: sig = "BUY"
        elif ps >= 0.45 and ps > pb and ps > pn: sig = "SELL"
        
        if sig is None:
            i += 1
            continue
            
        p0 = closes[i]; held = 0; hit = None
        
        if mode == "5bar":
            for s in range(1, max_bars + 1):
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
                pnl_move = (closes[i+max_bars] - p0) if sig == "BUY" else (p0 - closes[i+max_bars])
                
            pnl_usd = (pnl_move * lot_multiplier) - friction_usd
            trades.append(pnl_usd)
            i += max(1, held)
            
        elif mode == "trailing":
            # Multi-tier Trailing Stop (Gaya PRO Unstrangled)
            # TP $8.50, SL $6.50, max hold 15 bars
            # Lock BEP +$0.50 saat floating >= +$2.50
            # Lock Win +$3.50 saat floating >= +$5.50
            cur_sl = (p0 - sl_val) if sig == "BUY" else (p0 + sl_val)
            target_tp = (p0 + tp_val) if sig == "BUY" else (p0 - tp_val)
            t1 = False; t2 = False
            pnl_move = 0.0
            
            for s in range(1, max_bars + 1):
                h = highs[i+s]; l = lows[i+s]; held = s
                if sig == "BUY":
                    fl = h - p0
                    if fl >= 5.50 and not t2: cur_sl = max(cur_sl, p0 + 3.50); t2 = True
                    elif fl >= 2.50 and not t1 and not t2: cur_sl = max(cur_sl, p0 + 0.50); t1 = True
                    
                    if h >= target_tp: pnl_move = tp_val; break
                    elif l <= cur_sl: pnl_move = cur_sl - p0; break
                else:
                    fl = p0 - l
                    if fl >= 5.50 and not t2: cur_sl = min(cur_sl, p0 - 3.50); t2 = True
                    elif fl >= 2.50 and not t1 and not t2: cur_sl = min(cur_sl, p0 - 0.50); t1 = True
                    
                    if l <= target_tp: pnl_move = tp_val; break
                    elif h >= cur_sl: pnl_move = p0 - cur_sl; break
            else:
                # Timeout
                pnl_move = (closes[i+max_bars] - p0) if sig == "BUY" else (p0 - closes[i+max_bars])
                
            pnl_usd = (pnl_move * lot_multiplier) - friction_usd
            trades.append(pnl_usd)
            i += max(1, held)

    tdf = pd.Series(trades)
    n_t = len(tdf)
    if n_t == 0: return {}
    wins = len(tdf[tdf > 0])
    losses = len(tdf[tdf < 0])
    wr = (wins / (wins + losses)) * 100.0 if (wins + losses) > 0 else 0
    tot_pnl = tdf.sum()
    gross_win = tdf[tdf > 0].sum()
    gross_loss = abs(tdf[tdf < 0].sum())
    pf = gross_win / (gross_loss + 1e-6)
    
    cum = tdf.cumsum()
    peak = np.maximum.accumulate(cum)
    dd = peak - cum
    max_dd = dd.max()
    
    return {
        "trades": n_t,
        "wr": wr,
        "tot_pnl": tot_pnl,
        "pf": pf,
        "max_dd": max_dd,
        "net_pips": tot_pnl / lot_multiplier * 10
    }

print("\n" + "="*110)
print("HASIL SIMULASI MURNI ZERO-LEAKAGE DENGAN BERBAGAI UKURAN LOT DAN MANAJEMEN TRANSAKSI:")
print("="*110)

scenarios = [
    # Mode, TP, SL, MaxBars, Lot, Nama
    ("5bar", 4.50, 6.50, 5, 0.01, "Skripsi 65F (5-Bar Cut-Off, TP $4.50) - Lot 0.01 (Mikro / $100-$300)"),
    ("5bar", 4.50, 6.50, 5, 0.05, "Skripsi 65F (5-Bar Cut-Off, TP $4.50) - Lot 0.05 (Mini / $500-$1000)"),
    ("5bar", 4.50, 6.50, 5, 0.10, "Skripsi 65F (5-Bar Cut-Off, TP $4.50) - Lot 0.10 (Standard Mini / $2000)"),
    ("trailing", 8.50, 6.50, 15, 0.01, "PRO 89F (15-Bar Trailing, TP $8.50) - Lot 0.01 (Mikro)"),
    ("trailing", 8.50, 6.50, 15, 0.05, "PRO 89F (15-Bar Trailing, TP $8.50) - Lot 0.05 (Mini)"),
    ("trailing", 8.50, 6.50, 15, 0.10, "PRO 89F (15-Bar Trailing, TP $8.50) - Lot 0.10 (Standard Mini)"),
]

for mode, tp, sl, mb, lot, title in scenarios:
    res = simulate_engine(test_65 if "Skripsi" in title else test_89, 
                          p_sk if "Skripsi" in title else p_pro,
                          mode=mode, tp_val=tp, sl_val=sl, max_bars=mb, lot=lot)
    print(f"\n📌 {title}")
    print(f"   Trades: {res['trades']} | WR: {res['wr']:.1f}% | Net PnL: ${res['tot_pnl']:.2f} USD | Net Pips: +{res['net_pips']:.1f} pip | PF: {res['pf']:.2f} | Max DD: -${res['max_dd']:.2f}")

