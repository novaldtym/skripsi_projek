import os

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
server_file = os.path.join(BASE_DIR, "Web_Dashboard_Server.py")

with open(server_file, "r", encoding="utf-8") as f:
    code = f.read()

old_fallback = """    # Fallback jika Excel kosong atau terkunci: muat dari Evaluasi_Skenario_Trade.csv
    if len(records) == 0 and os.path.exists(EXCEL_EVAL_PATH.replace('.xlsx', '.csv')):"""

new_fallback = """    # Fallback hanya jika file Excel utama sama sekali tidak ada di disk
    if len(records) == 0 and not os.path.exists(excel_sk) and not os.path.exists(excel_pro) and os.path.exists(EXCEL_EVAL_PATH.replace('.xlsx', '.csv')):"""

code_norm = code.replace("\r\n", "\n")
if old_fallback in code_norm:
    code_norm = code_norm.replace(old_fallback, new_fallback)
    with open(server_file, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(code_norm)
    print("Fallback removed successfully!")
else:
    print("Warning: old_fallback not found!")

