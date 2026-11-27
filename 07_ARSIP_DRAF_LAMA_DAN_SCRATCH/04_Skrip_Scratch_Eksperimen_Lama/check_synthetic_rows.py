import pandas as pd
path = r"d:\SKRIPSI INFORMATIKA\data_synthetic_10x\DATA_SYNTHETIC_QUARTER_3M_SEED_101.csv"
df = pd.read_csv(path)
print("Total rows in Seed 101:", len(df))
print("Start date:", df['time'].iloc[0], "End date:", df['time'].iloc[-1])
print("Price range:", df['close'].min(), "to", df['close'].max())
