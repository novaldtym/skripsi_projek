import openpyxl
import os

for fname in ["Laporan_Forward_Testing_Skripsi_65F_V19.xlsx", "Laporan_Forward_Testing_PRO_73F_V20.xlsx", "Laporan_Forward_Testing_PRO_79F_V21.xlsx"]:
    if not os.path.exists(fname): 
        continue
    wb = openpyxl.load_workbook(fname, data_only=True)
    print("=" * 60)
    print("FILE:", fname)
    print("=" * 60)
    for s in wb.sheetnames:
        if "Trade" in s:
            ws = wb[s]
            headers = [str(ws.cell(1, c).value or "") for c in range(1, ws.max_column+1)]
            for r in range(2, ws.max_row+1):
                row_data = {headers[c-1]: ws.cell(r, c).value for c in range(1, ws.max_column+1) if c-1 < len(headers)}
                print(f"#{row_data.get('Trade Ke-')} | {row_data.get('Waktu Open')} -> {row_data.get('Waktu Close')} | {row_data.get('Tipe')} | In: {row_data.get('Harga Entry')} Out: {row_data.get('Harga Exit')} | PnL: ${row_data.get('Profit ($ USD)')} | {row_data.get('Hasil')} | Reason: {row_data.get('Keterangan / Alasan Exit')}")
        elif "Ringkasan" in s:
            ws = wb[s]
            print(f"--- {s} ---")
            for r in range(1, ws.max_row+1):
                k = ws.cell(r, 1).value
                v = ws.cell(r, 2).value
                if k in ["Nama Model", "Saldo Terkini", "Total Trade Otomatis Selesai", "Jumlah Trade WIN (Murni)", "Jumlah Trade LOSS (Rugi)", "Win Rate Murni (%) [Win/(Win+Loss)]", "Total Akumulasi Profit ($ USD)"]:
                    print(f"  {k}: {v}")

