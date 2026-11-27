import json, os, datetime

BASE = r"d:\SKRIPSI INFORMATIKA"
now_s = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# 1. Update active_model_state.json
state = {
    "active_skripsi_model_id": "SKRIPSI-V27",
    "active_skripsi_model_name": "Model Skripsi V27 Pure LightGBM 1-Stage NewDXY-97F Scale-Inv (Ref 27)",
    "active_pro_model_id": "PRO-V28",
    "active_pro_model_name": "Model PRO V28 Ensemble (60% LGBM + 40% XGBoost) 1-Stage NewDXY-97F Scale-Inv (Ref 28)",
    "active_model_id": "SKRIPSI-V27",
    "active_model_name": "Model Skripsi V27 Pure LightGBM 1-Stage NewDXY-97F Scale-Inv (Ref 27)",
    "updated_at": now_s,
}
with open(os.path.join(BASE, "active_model_state.json"), "w", encoding="utf-8") as f:
    json.dump(state, f, indent=2)

# 2. Update models_registry_full.json
reg_path = os.path.join(BASE, "models_registry_full.json")
with open(reg_path, "r", encoding="utf-8") as f:
    reg = json.load(f)

old_models = [m for m in reg.get("models", []) if m.get("id") not in ("SKRIPSI-V27", "PRO-V28")]
for m in old_models:
    mid = m.get("id", "")
    if mid.startswith("SKRIPSI-") or mid.startswith("PRO-"):
        if m.get("status") in ("ACTIVE_SKRIPSI", "ACTIVE_PRO", "ACTIVE"):
            m["status"] = "ARCHIVED"

v27_entry = {
    "id": "SKRIPSI-V27",
    "ref_id": "REF-27",
    "name": "Model Skripsi V27 Pure LightGBM 1-Stage NewDXY-97F Scale-Inv (Ref 27)",
    "short_name": "[REF-27] Skripsi V27 Pure LightGBM NewDXY-97F",
    "architecture": "Pure LightGBM 1-Stage 3-Class (NewDXY-97F: 85 Non-DXY + 12 Causal MTF DXY) + Scale-Invariant Zone-SL (cap 1.5xATR, floor 0.75xATR/$2.50, RR 1:2.0) + Margin>=0.08 + GK>=0.85",
    "features_count": 97,
    "horizon_bars": 48,
    "tp_usd": 0.0,
    "sl_usd": 0.0,
    "threshold": 54.5,
    "model_path": "model_m15_skripsi_v27.pkl",
    "model_file": "model_m15_skripsi_v27.pkl",
    "excel_path": "Laporan_Forward_Testing_Skripsi_V27.xlsx",
    "magic": 123242,
    "starting_balance": 500.0,
    "current_balance": 500.0,
    "net_pnl_usd": 0.0,
    "total_trades": 0,
    "wins": 0,
    "losses": 0,
    "beps": 0,
    "win_rate": 0.0,
    "profit_factor": 0.0,
    "max_drawdown": 0.0,
    "status": "ACTIVE_SKRIPSI",
    "generation": "Generasi 12 (Ref 27 - Pure LightGBM 1-Stage NewDXY-97F Scale-Inv)",
    "role": "M15 SKRIPSI (Magic: 123242)",
    "category": "Official Skripsi LightGBM Base Model",
    "badge": "SKRIPSI CHAMPION (REF 27)",
    "badge_color": "indigo",
    "description": "Juara Skripsi REF-27 (Pure LightGBM 1-Stage, NewDXY-97F + Opsi 1 Scale-Inv R:R 1:2.0). WFA 4/4+ (+$1.684.5), MC P(>0)=99.19% VaR95=$227.16 RoR=2.92%, 3/3+ Regime (Bull/Bear/Chop), 10/10 Dummy, Shock $2 +$334.68. OOS terbaru: 161tr WR 39.13% Net +$449.83 PF 1.40.",
    "oos_5k_trades": 161,
    "oos_win_rate": 39.13,
    "oos_pnl_usd": 449.83,
    "whipsaw_status": "Lulus 5 Tes Kestabilan (WFA 4/4+, 3/3 Regime+, MC 99.19%, 10/10 Dummy)",
    "trade_log": [],
}

v28_entry = {
    "id": "PRO-V28",
    "ref_id": "REF-28",
    "name": "Model PRO V28 Ensemble (60% LGBM + 40% XGBoost) 1-Stage NewDXY-97F Scale-Inv (Ref 28)",
    "short_name": "[REF-28] PRO V28 LGBM+XGB NewDXY-97F",
    "architecture": "Dual-Tree Ensemble 1-Stage (60% LightGBM + 40% XGBoost, NewDXY-97F) + Scale-Invariant Zone-SL (cap 1.5xATR, floor 0.75xATR/$2.50, RR 1:2.0) + Margin>=0.08 + GK>=0.85",
    "features_count": 97,
    "horizon_bars": 48,
    "tp_usd": 0.0,
    "sl_usd": 0.0,
    "threshold": 54.5,
    "model_path": "model_m15_pro_v28.pkl",
    "model_file": "model_m15_pro_v28.pkl",
    "excel_path": "Laporan_Forward_Testing_PRO_V28.xlsx",
    "magic": 155701,
    "starting_balance": 500.0,
    "current_balance": 500.0,
    "net_pnl_usd": 0.0,
    "total_trades": 0,
    "wins": 0,
    "losses": 0,
    "beps": 0,
    "win_rate": 0.0,
    "profit_factor": 0.0,
    "max_drawdown": 0.0,
    "status": "ACTIVE_PRO",
    "generation": "Generasi 12 (Ref 28 - PRO Ensemble 60/40 NewDXY-97F Scale-Inv)",
    "role": "M15 PRO (Magic: 155701)",
    "category": "Next-Gen PRO Ensemble Champion",
    "badge": "PRO CHAMPION (REF 28)",
    "badge_color": "emerald",
    "description": "Juara PRO REF-28 (60% LightGBM + 40% XGBoost, NewDXY-97F + Opsi 1 Scale-Inv R:R 1:2.0). WFA 4/4+ (+$1.087.7), CPCV 15/15+ MUTLAK (PBO=0.0%, Min +$9.7), MC P(>0)=97.90% VaR95=$245.05, 10/10 Dummy, 7-Hari MT5 +$15.00, OOS 130tr WR 41.54% Net +$484.87 PF 1.52.",
    "oos_5k_trades": 130,
    "oos_win_rate": 41.54,
    "oos_pnl_usd": 484.87,
    "whipsaw_status": "CPCV 15/15+ (PBO 0.0%), WFA 4/4+, 10/10 Dummy, 7-Hari MT5 +$15.00",
    "trade_log": [],
}

reg["models"] = [v27_entry, v28_entry] + old_models
with open(reg_path, "w", encoding="utf-8") as f:
    json.dump(reg, f, indent=2)

print("Updated active_model_state.json and models_registry_full.json successfully!")

