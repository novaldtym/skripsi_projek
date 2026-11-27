import pandas as pd
import numpy as np

df = pd.read_csv("Evaluasi_Skenario_Trade.csv")
print("=== AUDIT FAKTOR HULU: APA YANG MEMBEDAKAN WIN vs LOSS/BEP? ===")
print("Total Trades:", len(df))

# 1. Analisis Probabilitas Model
df["Prob_Bin"] = pd.cut(df["Probabilitas Model (%)"], bins=[50, 60, 65, 70, 100], labels=["50-60%", "60-65%", "65-70%", ">70%"])
print("\n--- 1. BERDASARKAN AMBANG BATAS PROBABILITAS (CONFIDENCE) ---")
prob_group = df.groupby("Prob_Bin", observed=False)["Hasil"].value_counts(normalize=True).unstack().fillna(0) * 100
prob_pnl = df.groupby("Prob_Bin", observed=False)["Profit ($ USD)"].agg(["count", "sum", "mean"])
print(pd.concat([prob_pnl, prob_group], axis=1))

# 2. Analisis Sesi Waktu Trading (Jam UTC / Jam WIB)
df["Hour_WIB"] = pd.to_datetime(df["Waktu Open"]).dt.hour
def get_session(h):
    if 5 <= h < 13: return "1. Asia (05:00 - 13:00 WIB)"
    elif 13 <= h < 19: return "2. London (13:00 - 19:00 WIB)"
    else: return "3. New York (19:00 - 05:00 WIB)"
df["Sesi"] = df["Hour_WIB"].apply(get_session)

print("\n--- 2. BERDASARKAN SESI PERDAGANGAN (ASIA vs LONDON vs NY) ---")
sesi_pnl = df.groupby("Sesi", observed=False)["Profit ($ USD)"].agg(["count", "sum", "mean"])
sesi_group = df.groupby("Sesi", observed=False)["Hasil"].value_counts(normalize=True).unstack().fillna(0) * 100
print(pd.concat([sesi_pnl, sesi_group], axis=1))

# 3. Analisis Arah (BUY vs SELL)
print("\n--- 3. BERDASARKAN ARAH ENTRY (BUY vs SELL) ---")
tipe_pnl = df.groupby("Tipe")["Profit ($ USD)"].agg(["count", "sum", "mean"])
tipe_group = df.groupby("Tipe")["Hasil"].value_counts(normalize=True).unstack().fillna(0) * 100
print(pd.concat([tipe_pnl, tipe_group], axis=1))

# 4. Analisis Skenario Entry / Zona
print("\n--- 4. BERDASARKAN SKENARIO ENTRY ---")
sc_pnl = df.groupby("Skenario Entry")["Profit ($ USD)"].agg(["count", "sum", "mean"])
sc_group = df.groupby("Skenario Entry")["Hasil"].value_counts(normalize=True).unstack().fillna(0) * 100
print(pd.concat([sc_pnl, sc_group], axis=1))

# 5. Analisis Validasi 75M
print("\n--- 5. BERDASARKAN VALIDASI MODEL 75M ---")
val_pnl = df.groupby("Validasi Model 75M")["Profit ($ USD)"].agg(["count", "sum", "mean"])
val_group = df.groupby("Validasi Model 75M")["Hasil"].value_counts(normalize=True).unstack().fillna(0) * 100
print(pd.concat([val_pnl, val_group], axis=1))
