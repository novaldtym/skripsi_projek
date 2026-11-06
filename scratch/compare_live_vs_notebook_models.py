import sys, os, joblib
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd
from datetime import datetime

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
p_live = os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl")
p_nb   = os.path.join(BASE_DIR, "model_m15_canonical_65.pkl")

m_live = joblib.load(p_live)
m_nb   = joblib.load(p_nb)

print("="*80)
print("🔍 KOMPARASI ARSITEKTUR & BOBOT KEDUA MODEL:")
print("="*80)
print(f"1. Model Bot Live ({os.path.basename(p_live)}):")
print(f"   - Ukuran File : {os.path.getsize(p_live):,} bytes (~5.08 MB)")
print(f"   - Fitur Input : {m_live.n_features_in_} Fitur")
print(f"   - Jumlah Pohon: {m_live.booster_.num_trees()} pohon (500 iterasi x 3 kelas)")
print(f"   - Class Weight: {getattr(m_live, 'class_weight', None)}")

print(f"\n2. Model Master Notebook ({os.path.basename(p_nb)}):")
print(f"   - Ukuran File : {os.path.getsize(p_nb):,} bytes (~996 KB)")
print(f"   - Fitur Input : {m_nb.n_features_in_} Fitur")
print(f"   - Jumlah Pohon: {m_nb.booster_.num_trees()} pohon (119 iterasi x 3 kelas - Early Stopping)")
print(f"   - Class Weight: {getattr(m_nb, 'class_weight', None)}")

# Generate dummy / realistic feature inputs to compare probability distributions
np.random.seed(42)
sample_X = np.random.randn(100, 65)

probs_live = m_live.predict_proba(sample_X)
probs_nb   = m_nb.predict_proba(sample_X)

preds_live = np.argmax(probs_live, axis=1)
preds_nb   = np.argmax(probs_nb, axis=1)

agreement = np.mean(preds_live == preds_nb) * 100
print("\n" + "="*80)
print(f"📊 HASIL UJI KORELASI & KONSISTENSI PREDIKSI:")
print(f"   - Tingkat Kesamaan Prediksi Kelas Arah (Concordance): {agreement:.1f}%")
print(f"   - Rata-rata Probabilitas Max Live: {np.mean(np.max(probs_live, axis=1))*100:.2f}%")
print(f"   - Rata-rata Probabilitas Max Notebook: {np.mean(np.max(probs_nb, axis=1))*100:.2f}%")
print("="*80)
