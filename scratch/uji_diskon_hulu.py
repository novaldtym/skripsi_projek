import pandas as pd
import numpy as np
import MetaTrader5 as mt5

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
if not mt5.initialize(path=MT5_PATH): exit()
sym = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"

rates = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 5000)
df_rates = pd.DataFrame(rates)
df_rates['time'] = pd.to_datetime(df_rates['time'], unit='s')
df_rates.set_index('time', inplace=True)
mt5.shutdown()

df_csv = pd.read_csv("Evaluasi_Skenario_Trade.csv")

def test_entry_upstream(df_trades, discount_usd=1.50):
    res_market = []
    res_discount = []
    
    for _, row in df_trades.iterrows():
        t_open = pd.to_datetime(row['Waktu Open']) - pd.Timedelta(hours=7)
        tipe = row['Tipe']
        p_entry = float(row['Harga Entry'])
        
        sub = df_rates[df_rates.index >= t_open]
        if len(sub) < 5: continue
        
        # 1. Market Order (Baseline tanpa trailing stop)
        sl_m = p_entry - 6.50 if tipe == 'BUY' else p_entry + 6.50
        tp_m = p_entry + 8.50 if tipe == 'BUY' else p_entry - 8.50
        
        hit_tp_m, hit_sl_m = False, False
        for i in range(5):
            bar = sub.iloc[i]
            if tipe == 'BUY':
                if bar['low'] <= sl_m: hit_sl_m = True; break
                if bar['high'] >= tp_m: hit_tp_m = True; break
            else:
                if bar['high'] >= sl_m: hit_sl_m = True; break
                if bar['low'] <= tp_m: hit_tp_m = True; break
                
        pnl_m = 8.50 if hit_tp_m else (-6.50 if hit_sl_m else ((sub.iloc[4]['close'] - p_entry) if tipe == 'BUY' else (p_entry - sub.iloc[4]['close'])))
        res_market.append(pnl_m)
        
        # 2. Discount / Pullback Entry
        p_disc = (p_entry - discount_usd) if tipe == 'BUY' else (p_entry + discount_usd)
        sl_d = p_disc - 6.50 if tipe == 'BUY' else p_disc + 6.50
        tp_d = p_disc + 8.50 if tipe == 'BUY' else p_disc - 8.50
        
        filled = False
        bar0 = sub.iloc[0]
        bar1 = sub.iloc[1] if len(sub) > 1 else bar0
        
        if tipe == 'BUY':
            if bar0['low'] <= p_disc or bar1['low'] <= p_disc: filled = True
        else:
            if bar0['high'] >= p_disc or bar1['high'] >= p_disc: filled = True
            
        if not filled:
            res_discount.append(0.0)
            continue
            
        hit_tp_d, hit_sl_d = False, False
        for i in range(5):
            bar = sub.iloc[i]
            if tipe == 'BUY':
                if bar['low'] <= sl_d: hit_sl_d = True; break
                if bar['high'] >= tp_d: hit_tp_d = True; break
            else:
                if bar['high'] >= sl_d: hit_sl_d = True; break
                if bar['low'] <= tp_d: hit_tp_d = True; break
                
        pnl_d = 8.50 if hit_tp_d else (-6.50 if hit_sl_d else ((sub.iloc[4]['close'] - p_disc) if tipe == 'BUY' else (p_disc - sub.iloc[4]['close'])))
        res_discount.append(pnl_d)
        
    return np.array(res_market), np.array(res_discount)

p_m, p_d = test_entry_upstream(df_csv, discount_usd=1.50)

def print_kpi(arr, name):
    wins = arr[arr > 0.50]
    losses = arr[arr < -0.50]
    total_pnl = arr.sum()
    gw = wins.sum()
    gl = abs(losses.sum())
    pf = gw / gl if gl > 0 else 999.0
    wr = len(wins) / (len(wins) + len(losses)) * 100 if (len(wins)+len(losses)) > 0 else 0
    cum = np.cumsum(arr)
    dd = np.maximum.accumulate(cum) - cum
    print(name + ":")
    print("  Net PnL       : USD " + str(round(total_pnl, 2)))
    print("  Win Trades    : " + str(len(wins)))
    print("  Loss Trades   : " + str(len(losses)))
    print("  Win Rate      : " + str(round(wr, 1)) + "%")
    print("  Profit Factor : " + str(round(pf, 2)))
    print("  Max Drawdown  : USD " + str(round(np.max(dd), 2)))

print_kpi(p_m, "1. Entry Market Saat Ini (Tanpa Diskon)")
print_kpi(p_d, "2. Entry Hulu Diskon Pullback USD 1.50 (Micro-Trigger)")
