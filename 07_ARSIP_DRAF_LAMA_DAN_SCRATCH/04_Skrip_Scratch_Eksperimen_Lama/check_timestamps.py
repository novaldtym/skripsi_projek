import pandas as pd
df_s = pd.read_excel('Laporan_Forward_Testing_Skripsi_65F_V19.xlsx')
df_p = pd.read_excel('Laporan_Forward_Testing_PRO_73F_V20.xlsx')
print('=== SKRIPSI ===')
for i, r in df_s.iterrows():
    print(f"{r['Trade Ke-']}: Open={r['Waktu Open']} Close={r['Waktu Close']} Tipe={r['Tipe']} Entry={r['Harga Entry']} Exit={r['Harga Exit']} Profit={r['Profit ($ USD)']} {r['Hasil']}")
print('\n=== PRO ===')
for i, r in df_p.iterrows():
    print(f"{r['Trade Ke-']}: Open={r['Waktu Open']} Close={r['Waktu Close']} Tipe={r['Tipe']} Entry={r['Harga Entry']} Exit={r['Harga Exit']} Profit={r['Profit ($ USD)']} {r['Hasil']}")

