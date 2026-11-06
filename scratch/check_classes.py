import sys, os, joblib

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
model_sk = joblib.load(os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl"))
model_pro = joblib.load(os.path.join(BASE_DIR, "model_m15_pro_pattern_aware.pkl"))

print("SKRIPSI model classes_:", model_sk.classes_)
print("PRO model classes_:", model_pro.classes_)

# Cek skrip retrain_and_deploy_both_triple_barrier_models.py
# Bagaimana label Y dibuat?
