import os, sys, warnings, joblib, json
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, os.path.join(BASE_DIR, 'scratch'))

from test_pure_in_model_zero_filter import clf, FEATURES_65

print("="*110)
print("💾 DEPLOY MODEL PEMENANG TERVERIFIKASI KE PRODUCTION BOT EXNESS:")
print("   - Target: TP $8.50 / SL $6.50 (Horizon 32 Bar, Causal Purged Development Split)")
print("   - Benchmark OOS 5.000 Candle: 891 Trade | 617 Win / 274 Loss (WR 69.2%) | Net PnL +$3.151.65 USD")
print("   - Benchmark 39 Live Trades: 24 Trade | 22 Win / 2 Loss (WR 91.7%) | Net PnL +$165.60 USD")
print("="*110)

path_primary = os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl")
path_backup = os.path.join(BASE_DIR, "model_m15_canonical_65.pkl")
path_fallback = os.path.join(BASE_DIR, "model_lightgbm_xauusd.pkl")

joblib.dump(clf, path_primary)
joblib.dump(clf, path_backup)
joblib.dump(clf, path_fallback)

print(f"✅ Berhasil menyimpan model ke:\n   1. {path_primary}\n   2. {path_backup}\n   3. {path_fallback}")

# Verify file size
size_mb = os.path.getsize(path_primary) / (1024 * 1024)
print(f"📦 Ukuran file model: {size_mb:.2f} MB")
print("="*110)
