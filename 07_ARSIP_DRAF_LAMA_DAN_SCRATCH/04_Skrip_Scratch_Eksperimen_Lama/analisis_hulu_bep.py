import pandas as pd
import numpy as np
import MetaTrader5 as mt5

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
if not mt5.initialize(path=MT5_PATH): exit()
sym = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"

df_csv = pd.read_csv("Evaluasi_Skenario_Trade.csv")
beps = df_csv[df_csv["Hasil"].str.contains("BEP", na=False)].copy()

rates = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 5000)
df_rates = pd.DataFrame(rates)
df_rates["time"] = pd.to_datetime(df_rates["time"], unit="s")
df_rates.set_index("time", inplace=True)
mt5.shutdown()

print("=== FORENSIK HULU: BEDAH KARAKTERISTIK ENTRY 23 TRADE BEP ===")
entry_stats = []

for idx, row in beps.iterrows():
    t_open_server = pd.to_datetime(row["Waktu Open"]) - pd.Timedelta(hours=7)
    tipe = row["Tipe"]
    p_entry = float(row["Harga Entry"])
    
    sub = df_rates[df_rates.index <= t_open_server]
    if len(sub) < 5: continue
    signal_bar = sub.iloc[-1]
    
    sub_post = df_rates[df_rates.index >= t_open_server]
    if len(sub_post) < 2: continue
    next_bar = sub_post.iloc[1]
    
    bar_range = signal_bar["high"] - signal_bar["low"]
    body_size = abs(signal_bar["close"] - signal_bar["open"])
    body_ratio = body_size / (bar_range + 1e-6)
    
    if tipe == "BUY":
        retrace = p_entry - next_bar["low"]
        favorable = next_bar["high"] - p_entry
    else:
        retrace = next_bar["high"] - p_entry
        favorable = p_entry - next_bar["low"]
        
    entry_stats.append({
        "Waktu": row["Waktu Open"],
        "Tipe": tipe,
        "Entry": p_entry,
        "Signal Bar Range": round(bar_range, 2),
        "Body Ratio (%)": round(body_ratio * 100, 1),
        "Bar1 Retrace": round(retrace, 2),
        "Bar1 Max Fav": round(favorable, 2),
    })

df_es = pd.DataFrame(entry_stats)
print(df_es.to_string(index=False))
print("\nRATA-RATA PADA BAR PERTAMA SETELAH ENTRY:")
print(f"Rata-rata Retracement melawan posisi: {df_es['Bar1 Retrace'].mean():.2f}")
print(f"Rata-rata Pergerakan searah posisi  : {df_es['Bar1 Max Fav'].mean():.2f}")
print(f"Berapa kali Bar-1 langsung Retrace > $2.00?: {(df_es['Bar1 Retrace'] > 2.0).sum()} dari {len(df_es)} ({(df_es['Bar1 Retrace'] > 2.0).mean()*100:.1f}%)")
