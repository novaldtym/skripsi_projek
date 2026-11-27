import joblib, os, sys
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
os.chdir(r"d:\SKRIPSI INFORMATIKA")
for fname in ["model_m15_skripsi_v27.pkl", "model_m15_pro_v27.pkl", "model_m15_skripsi_v27_oos_eval.pkl"]:
    if os.path.exists(fname):
        m = joblib.load(fname)
        print(f"=== {fname} ===")
        print("  model_id:", getattr(m, "model_id", None))
        print("  metadata:", getattr(m, "metadata", None))
        print("  rr:", getattr(m, "rr", None), "margin:", getattr(m, "margin_thr", None), "gk:", getattr(m, "gk_min", None))
