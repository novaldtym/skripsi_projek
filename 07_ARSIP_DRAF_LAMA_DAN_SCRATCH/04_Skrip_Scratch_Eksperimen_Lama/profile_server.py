import time, os, pandas as pd, openpyxl
import sys
sys.path.append(r'd:\SKRIPSI INFORMATIKA')
import Web_Dashboard_Server as wds

t0 = time.time()
excel_sk, excel_pro = wds.get_active_excel_paths()
print(f"[{time.time()-t0:.3f}s] get_active_excel_paths -> sk={excel_sk}, pro={excel_pro}")

t0 = time.time()
CSV_EVAL_PATH = wds.CSV_EVAL_PATH
eval_map = {}
if os.path.exists(CSV_EVAL_PATH):
    df_eval = pd.read_csv(CSV_EVAL_PATH)
    print(f"[{time.time()-t0:.3f}s] read CSV_EVAL ({len(df_eval)} rows)")

configs = [
    (excel_sk, "Trade_History_Skripsi", "Skripsi"),
    (excel_sk, "Trade Log Pure 100 (v4.2)", "Skripsi"),
    (excel_pro, "Trade_History_PRO", "PRO"),
    (excel_pro, "Trade_Log_PRO", "PRO")
]

unique_paths = list(dict.fromkeys([p for p, _, _ in configs if p and os.path.exists(p)]))
for p in unique_paths:
    t0 = time.time()
    wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
    print(f"[{time.time()-t0:.3f}s] openpyxl open {os.path.basename(p)}")
    for _, sheet, _ in [c for c in configs if c[0] == p]:
        if sheet in wb.sheetnames:
            t1 = time.time()
            ws = wb[sheet]
            rows = list(ws.iter_rows(values_only=True))
            print(f"  [{time.time()-t1:.3f}s] iter_rows {sheet} ({len(rows)} rows)")
    wb.close()

