import os, openpyxl, time

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

def clean_excel(fname, sheet_name, keep_rows, summary_sheet, stats):
    path = os.path.join(BASE_DIR, fname)
    for attempt in range(5):
        try:
            wb = openpyxl.load_workbook(path)
            ws = wb[sheet_name]
            max_r = ws.max_row
            if max_r > keep_rows:
                ws.delete_rows(keep_rows + 1, max_r - keep_rows)
                print(f"[OK] {fname}: Truncated row {keep_rows+1} to {max_r}. Kept {keep_rows-1} trades.")
            else:
                print(f"[OK] {fname}: Already at {max_r} rows.")
            
            if summary_sheet in wb.sheetnames:
                ws_s = wb[summary_sheet]
                for cell_ref, val in stats.items():
                    ws_s[cell_ref] = val
            wb.save(path)
            print(f"[OK] Saved {fname} successfully.")
            break
        except Exception as e:
            print(f"Attempt {attempt+1} failed: {e}. Retrying in 1s...")
            time.sleep(1)

# Skripsi Monolitik: Keep 12 rows (Header + 11 trades)
clean_excel(
    "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx",
    "Trade_History_Skripsi",
    12,
    "Ringkasan_Statistik_Skripsi",
    {"B4": 11, "B5": 6, "B6": 5, "B7": "54.55%", "B8": 18.81, "B9": 518.81, "B10": 1.58}
)

# PRO Monolitik: Keep 13 rows (Header + 12 trades)
clean_excel(
    "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx",
    "Trade_History_PRO",
    13,
    "Ringkasan_Statistik_PRO",
    {"B4": 12, "B5": 7, "B6": 5, "B7": "58.33%", "B8": 27.02, "B9": 527.02, "B10": 1.83}
)

