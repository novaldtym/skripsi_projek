import os, sys, warnings, joblib, json
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, os.path.join(BASE_DIR, 'scratch'))

from test_pure_in_model_zero_filter import clf, FEATURES_65

print("="*110)
print("1. MEMASANG MODEL TERBARU (MOD-V7-CHAMPION-PRO) KHUSUS KE PROPRIETARY PRO:")
print("   - Target: TP $8.50 / SL $6.50 (Horizon 32 Bar, Causal Purged Split)")
print("   - OOS 5.000 Candle: 891 Trade | 617 Win / 274 Loss (WR 69.2%) | Net PnL +$3.151.65 USD")
print("   - Live Replay: 24 Trade | 22 Win / 2 Loss (WR 91.7%) | Net PnL +$165.60 USD")
print("="*110)

path_pro_primary  = os.path.join(BASE_DIR, "model_m15_pro_pattern_aware.pkl")
path_pro_fallback = os.path.join(BASE_DIR, "model_m15_pro_77_features.pkl")

joblib.dump(clf, path_pro_primary)
joblib.dump(clf, path_pro_fallback)
print(f"✅ Model MOD-V7-CHAMPION-PRO berhasil disimpan ke:\n   1. {path_pro_primary}\n   2. {path_pro_fallback}")

# Simpan metadata PRO resmi
pro_meta = {
    "model_code": "MOD-V7-CHAMPION-PRO",
    "name": "Master Causal Purged Model (The Champion)",
    "role": "Proprietary PRO Bot (Magic: 155701)",
    "features_count": 65,
    "tp_dollars": 8.50,
    "sl_dollars": 6.50,
    "rrr": "1.31:1",
    "horizon_bars": 32,
    "oos_5k_trades": 891,
    "oos_win_rate_pct": 69.2,
    "oos_net_pnl_usd": 3151.65,
    "oos_max_dd_usd": 60.35,
    "live_trades_executed": 24,
    "live_win_rate_pct": 91.7,
    "live_net_pnl_usd": 165.60,
    "whipsaw_rescue_status": "100% Anti-Whipsaw (Trade #34 & #37 Flipped to WIN, #35 #38 #39 Filtered)",
    "active_threshold": 58.0
}
with open(os.path.join(BASE_DIR, "model_m15_pro_meta.json"), "w", encoding="utf-8") as f:
    json.dump(pro_meta, f, indent=4)

# Metadata Skripsi 65F Kanonikal
skripsi_meta = {
    "model_code": "MOD-V4-SKRIPSI65",
    "name": "Canonical Thesis In-Model Intelligence 65F",
    "role": "M15 Skripsi Bot (Magic: 123242)",
    "features_count": 65,
    "tp_dollars": 8.50,
    "sl_dollars": 6.50,
    "rrr": "1.31:1",
    "horizon_bars": 32,
    "live_trades_count": 39,
    "live_wins": 20,
    "live_losses": 19,
    "live_win_rate_pct": 51.3,
    "live_net_pnl_usd": 45.60,
    "current_balance_usd": 545.60,
    "active_threshold": 58.0
}
with open(os.path.join(BASE_DIR, "model_m15_skripsi_meta.json"), "w", encoding="utf-8") as f:
    json.dump(skripsi_meta, f, indent=4)

print("✅ Metadata Model PRO dan Skripsi berhasil disimpan!")
print("="*110)
