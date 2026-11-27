LOG_PRO_CODE = '''def log_pro(msg):
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S WIB")
    formatted = f"[{now_str}] [PRO 77F MASTER] {msg}"
    print(formatted, flush=True)
'''

for fpath in [
    r"D:\SKRIPSI INFORMATIKA\mempermudah\Eksekusi_Otomatis_Trading_Bot_M15_PRO.py",
    r"D:\SKRIPSI INFORMATIKA\Eksekusi_Otomatis_Trading_Bot_M15_PRO.py"
]:
    with open(fpath, "r", encoding="utf-8") as f:
        c = f.read()
    
    idx = c.find("def get_active_pro_config():")
    if idx != -1:
        c = c[:idx] + LOG_PRO_CODE + "\n" + c[idx:]
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(c)
        print(f"Added log_pro to {fpath}!")

