import pandas as pd
df = pd.read_excel('Laporan_Forward_Testing_Skripsi_65F_V19.xlsx', sheet_name='Trade_History_Skripsi')
for i, r in df.iterrows():
    p = r.get('Profit ($ USD)')
    print(f"Trade #{r.get('Trade Ke-')} | Open: {r.get('Waktu Open')} | Close: {r.get('Waktu Close')} | Profit: {p}")

