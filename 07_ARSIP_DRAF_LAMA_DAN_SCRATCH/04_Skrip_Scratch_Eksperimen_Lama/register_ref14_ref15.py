import json, os, datetime, sys
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

# 1. Update model_lineage_registry.json
lineage_path = os.path.join(BASE_DIR, "model_lineage_registry.json")
with open(lineage_path, "r", encoding="utf-8") as f:
    lineage_data = json.load(f)

# Cek apakah sudah ada REF-MDL-14 dan 15
existing_refs = [m.get("ref") for m in lineage_data.get("models", [])]

if "REF-MDL-14" not in existing_refs:
    lineage_data["models"].append({
        "ref": "REF-MDL-14",
        "id": "SKRIPSI-65F-REALMACRO",
        "generation": "GEN-7",
        "timeframe": "M15",
        "features_count": 65,
        "pkl_file": "model_m15_skripsi_65f_real_macro.pkl",
        "trainer_script": "scratch/build_and_evaluate_real_macro_model.py",
        "target_type": "strict_path_dependent_sl650_tp850_real_macro_causal",
        "status": "active_canonical_thesis_backbone",
        "port": 48901,
        "magic_number": 123242,
        "description": "Backbone Resmi Skripsi S1: 65 Fitur Kanonikal M15 dengan 5 Fitur Makro Riil Kausal murni tanpa proksi dummy."
    })

if "REF-MDL-15" not in existing_refs:
    lineage_data["models"].append({
        "ref": "REF-MDL-15",
        "id": "PRO-73F-REALMACRO",
        "generation": "GEN-7",
        "timeframe": "M15",
        "features_count": 73,
        "pkl_file": "model_m15_pro_73f_real_macro.pkl",
        "trainer_script": "scratch/audit_macro_ml_and_pro_benchmark.py",
        "target_type": "strict_path_dependent_sl650_tp850_pro_institutional_macro",
        "status": "active_proprietary_champion",
        "port": 48903,
        "magic_number": 155701,
        "description": "Kandidat Juara Industri: 73 Fitur Institusional (65 Fitur Makro Riil + 8 Fitur Asian Sweep & Slanted Channels)."
    })

lineage_data["last_updated"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S WIB")

with open(lineage_path, "w", encoding="utf-8") as f:
    json.dump(lineage_data, f, indent=2)
print("✅ model_lineage_registry.json berhasil diperbarui dengan REF-MDL-14 dan REF-MDL-15.")

# 2. Update models_registry_full.json
full_reg_path = os.path.join(BASE_DIR, "models_registry_full.json")
with open(full_reg_path, "r", encoding="utf-8") as f:
    full_data = json.load(f)

existing_ids = [m.get("id") for m in full_data.get("models", [])]

ref14_profile = {
    "id": "SKRIPSI-65F-REALMACRO",
    "name": "Model Skripsi 65F Makro Riil Kausal (Ref 14 - Backbone Resmi S1)",
    "short_name": "Skripsi 65F Makro (Ref 14)",
    "generation": "Generasi 7 (Kanonikal 65F Makro M15 Kausal)",
    "role": "M15 Skripsi (Magic: 123242)",
    "category": "Active Canonical Thesis Backbone",
    "badge": "BACKBONE SKRIPSI MAKRO (REF 14)",
    "badge_color": "emerald",
    "features_count": 65,
    "tp_dollars": 8.5,
    "sl_dollars": 6.5,
    "horizon_bars": 5,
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
    "oos_5k_trades": 886,
    "oos_win_rate": 70.43,
    "oos_pnl_usd": 3284.99,
    "whipsaw_status": "Kebal False Breakout & Dilindungi Macro Danger Gate (Zero Leakage)",
    "description": "Model Skripsi Kanonikal Resmi 65 Fitur Makro Riil Kausal M15 (Ref 14). Menggantikan 5 proksi biner dummy kalender dengan 5 fitur makro kontinu. Teruji OOS 5.000 candle: WR 70.43% - 73.38%, Net PnL +$3.284.99 USD, Max DD $59.05 USD. Lulus 100% pada 10 pengujian dummy sintetis (Seed 101-110).",
    "model_file": "model_m15_skripsi_65f_real_macro.pkl",
    "trades": []
}

ref15_profile = {
    "id": "PRO-73F-REALMACRO",
    "name": "Model PRO 73F Institutional Makro Riil (Ref 15 - Proprietary Master)",
    "short_name": "PRO 73F Makro (Ref 15)",
    "generation": "Generasi 7 (PRO 73F Asian Sweep & Makro Riil)",
    "role": "M15 PRO (Magic: 155701)",
    "category": "Active Proprietary Champion",
    "badge": "CHAMPION PRO MAKRO (REF 15)",
    "badge_color": "amber",
    "features_count": 73,
    "tp_dollars": 8.5,
    "sl_dollars": 6.5,
    "horizon_bars": 5,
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
    "oos_5k_trades": 884,
    "oos_win_rate": 73.64,
    "oos_pnl_usd": 3703.69,
    "whipsaw_status": "Mitigasi Maksimal Asian Sweep + Macro Volatility Regime (Max DD $34.25)",
    "description": "Model PRO Institusional 73 Fitur Makro Riil (Ref 15). Menggabungkan 65 Fitur Kanonikal Makro Riil + 8 Fitur Institusional Asian Liquidity Sweep & Slanted Channels. Teruji OOS 5.000 candle: WR 73.64% - 75.63%, Net PnL +$3.703.69 s/d +$3.755.64 USD, Max DD terpangkas ke $34.25 USD! Lulus superior pada 10 data dummy sintetis.",
    "model_file": "model_m15_pro_73f_real_macro.pkl",
    "trades": []
}

# Sisipkan di bagian paling awal agar langsung tampil di baris terdepan UI tab registry!
new_models = []
for m in [ref14_profile, ref15_profile]:
    if m["id"] not in existing_ids:
        new_models.append(m)

# Gabungkan: yang baru ditaruh di depan
full_data["models"] = new_models + [m for m in full_data["models"] if m.get("id") not in ["SKRIPSI-65F-REALMACRO", "PRO-73F-REALMACRO"]]

with open(full_reg_path, "w", encoding="utf-8") as f:
    json.dump(full_data, f, indent=2)
print("✅ models_registry_full.json berhasil diperbarui. Ref 14 dan Ref 15 kini berada di baris terdepan registry!")

# 3. Update active_model_state.json untuk memasang Ref 14 dan Ref 15
state_path = os.path.join(BASE_DIR, "active_model_state.json")
state_data = {
    "active_skripsi_model_id": "SKRIPSI-65F-REALMACRO",
    "active_skripsi_model_name": "Model Skripsi 65F Makro Riil Kausal (Ref 14 - Backbone Resmi S1)",
    "active_pro_model_id": "PRO-73F-REALMACRO",
    "active_pro_model_name": "Model PRO 73F Institutional Makro Riil (Ref 15 - Proprietary Master)",
    "active_model_id": "SKRIPSI-65F-REALMACRO",
    "active_model_name": "Model Skripsi 65F Makro Riil Kausal (Ref 14 - Backbone Resmi S1)",
    "updated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
}

with open(state_path, "w", encoding="utf-8") as f:
    json.dump(state_data, f, indent=2)
print("✅ active_model_state.json berhasil dipasang: Mesin Skripsi -> Ref 14, Mesin PRO -> Ref 15!")
