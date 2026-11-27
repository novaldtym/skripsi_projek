for fpath in [
    r"D:\SKRIPSI INFORMATIKA\mempermudah\Eksekusi_Otomatis_Trading_Bot.py",
    r"D:\SKRIPSI INFORMATIKA\Eksekusi_Otomatis_Trading_Bot.py"
]:
    with open(fpath, "r", encoding="utf-8") as f:
        c = f.read()
    if "MODEL_PATH_PRIMARY =" not in c:
        anchor = "def load_canonical_model():"
        vars_code = 'MODEL_PATH_PRIMARY  = os.path.join(BASE_DIR, "model_m15_skripsi_65f_real_macro_v19.npz")\nMODEL_PATH_FALLBACK = os.path.join(BASE_DIR, "model_m15_skripsi_65f_real_macro_v19.pkl")\n\n'
        c = c.replace(anchor, vars_code + anchor)
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(c)
        print(f"Added MODEL_PATH_PRIMARY to {fpath}!")

