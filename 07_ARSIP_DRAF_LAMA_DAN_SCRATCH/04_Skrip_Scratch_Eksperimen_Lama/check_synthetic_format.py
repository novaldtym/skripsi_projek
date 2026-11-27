import pandas as pd
import os

path = r"d:\SKRIPSI INFORMATIKA\data_synthetic_10x\DATA_SYNTHETIC_QUARTER_3M_SEED_101.csv"
if os.path.exists(path):
    df = pd.read_csv(path, nrows=5)
    print("Columns in synthetic seed 101:")
    print(df.columns.tolist())
    print(df.head())
else:
    print("File not found:", path)
