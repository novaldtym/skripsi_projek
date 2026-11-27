import sys, os, warnings, joblib
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
import pandas as pd, numpy as np
import MetaTrader5 as mt5
import real_macro_pipeline as rmp

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)

rates_m15 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 700)
rates_h1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1, 0, 350)
rates_h4  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4, 0, 150)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 700)
mt5.shutdown()

def to_df(r):
    d = pd.DataFrame(r); d['time'] = pd.to_datetime(d['time'], unit='s'); d.set_index('time', inplace=True)
    return d

df_m = to_df(rates_m15); df_1 = to_df(rates_h1); df_4 = to_df(rates_h4); df_x = to_df(rates_dxy)
df_real = rmp.extract_real_macro_features(df_m, df_1, df_4, df_x)

# Filter from Nov 1 22:00 to now
df_test = df_real[df_real.index >= pd.Timestamp('2026-11-01 22:00:00')].copy()

m_sk_macro = joblib.load('model_m15_skripsi_65f_real_macro.pkl')
m_pro_macro = joblib.load('model_m15_pro_73f_real_macro.pkl')

TP_USD = 8.50
SL_USD = 6.50
LOT = 0.01

def simulate_engine(model, feat_cols, name):
    pos = None # {'type': 'BUY'/'SELL', 'entry': p, 'open_idx': i}
    trades = []
    
    for i in range(len(df_test) - 1):
        cur_row = df_test.iloc[i]
        next_row = df_test.iloc[i+1] # Bar where order would execute or trade moves
        
        # Check active position
        if pos is not None:
            # Check high/low of next_row
            hi = next_row['high']
            lo = next_row['low']
            ent = pos['entry']
            closed = False
            pnl = 0.0
            
            if pos['type'] == 'BUY':
                if lo <= ent - SL_USD:
                    pnl = -SL_USD
                    closed = True
                    trades.append({'time': df_test.index[i], 'type': 'BUY', 'res': 'LOSS', 'pnl': pnl})
                elif hi >= ent + TP_USD:
                    pnl = TP_USD
                    closed = True
                    trades.append({'time': df_test.index[i], 'type': 'BUY', 'res': 'WIN', 'pnl': pnl})
            elif pos['type'] == 'SELL':
                if hi >= ent + SL_USD:
                    pnl = -SL_USD
                    closed = True
                    trades.append({'time': df_test.index[i], 'type': 'SELL', 'res': 'LOSS', 'pnl': pnl})
                elif lo <= ent - TP_USD:
                    pnl = TP_USD
                    closed = True
                    trades.append({'time': df_test.index[i], 'type': 'SELL', 'res': 'WIN', 'pnl': pnl})
            
            if closed:
                pos = None
                continue
            else:
                # Still holding position (max_pos=1), cannot open new trade
                continue
                
        # If no position, evaluate entry signal on closed candle i
        vec = df_test[feat_cols].iloc[i:i+1]
        probs = model.predict_proba(vec)[0]
        pn, pb, ps = probs[0]*100, probs[1]*100, probs[2]*100
        
        sig = None
        if ps >= 54.5 and ps > pb and ps > pn:
            sig = 'SELL'
        elif pb >= 54.5 and pb > ps and pb > pn:
            sig = 'BUY'
            
        if sig is not None:
            pos = {'type': sig, 'entry': next_row['open'], 'open_idx': i+1}
            
    df_tr = pd.DataFrame(trades)
    print(f"\n=== SIMULASI MURNI KONTINU (Nov 2 - Nov 4): {name} ===")
    if len(df_tr) == 0:
        print("Tidak ada trade tertutup.")
        return
    wins = (df_tr['res'] == 'WIN').sum()
    losses = (df_tr['res'] == 'LOSS').sum()
    total = len(df_tr)
    wr = wins / total * 100
    pnl = df_tr['pnl'].sum()
    print(f"Total Trade : {total}")
    print(f"Win / Loss  : {wins} WIN / {losses} LOSS")
    print(f"Win Rate    : {wr:.1f}%")
    print(f"Net PnL     : ${pnl:+.2f} USD")
    print(f"Saldo Akhir : ${500.0 + pnl:.2f} USD")
    print("\nDetail Transaksi:")
    for _, t in df_tr.iterrows():
        print(f"  {str(t['time'])[:16]} | {t['type']} | {t['res']:<4} | PnL: {t['pnl']:+5.2f}")

simulate_engine(m_sk_macro, rmp.FEATS_SKRIPSI_65, "SKRIPSI REF 14 (Real Macro 65F)")
simulate_engine(m_pro_macro, rmp.FEATS_PRO_73, "PRO REF 15 (Real Macro 73F)")

