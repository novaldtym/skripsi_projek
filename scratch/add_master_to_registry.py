import json, os, sys
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

path = r"d:\SKRIPSI INFORMATIKA\models_registry_full.json"
with open(path, "r", encoding="utf-8") as f:
    data = json.load(f)

# Check if MASTER-65F-HORIZON32 already exists
models = data.get("models", [])
existing_idx = None
for idx, m in enumerate(models):
    if m.get("id") == "MASTER-65F-HORIZON32":
        existing_idx = idx
        break

master_model_entry = {
    "id": "MASTER-65F-HORIZON32",
    "name": "Model Master 65F Causal Purged (Horizon 32 - In-Model Intelligence)",
    "short_name": "Master 65F (Horizon 32)",
    "generation": "Generasi 5 (Master In-Model AI)",
    "role": "Universal (Skripsi / PRO Engine)",
    "category": "Active Master Champion",
    "badge": "CHAMPION MASTER 65F",
    "badge_color": "emerald",
    "features_count": 65,
    "tp_dollars": 8.5,
    "sl_dollars": 6.5,
    "horizon_bars": 32,
    "starting_balance": 500.0,
    "current_balance": 500.0,
    "net_pnl_usd": 0.0,
    "net_pnl_idr": 0,
    "total_trades": 0,
    "wins": 0,
    "beps": 0,
    "losses": 0,
    "win_rate": 0.0,
    "loss_win_ratio": 0.0,
    "oos_5k_trades": 876,
    "oos_win_rate": 69.5,
    "oos_pnl_usd": 3134.40,
    "whipsaw_status": "Kebal False Breakout & Ofensif BUY (100% Loss 27 Okt Dieliminasi)",
    "description": "Model master in-model intelligence 65 fitur kanonikal causal purged dengan horizon 32 lilin M15. Terbukti meraih Win Rate 69.5% - 72.4% di OOS 5.000 candle (+ $3.134.40 USD / Rp 56.419.200) dan mengeliminasi 100% loss beruntun 27 Oktober dengan serangan ofensif BUY pada breakout ignition.",
    "model_file": "model_m15_zone_integrated_50.pkl",
    "trades": []
}

if existing_idx is not None:
    models[existing_idx] = master_model_entry
else:
    # Insert at position 0 or right before other models
    models.insert(0, master_model_entry)

data["models"] = models

with open(path, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)

print(f"✅ Successfully registered MASTER-65F-HORIZON32 in models_registry_full.json! Total models: {len(models)}")
