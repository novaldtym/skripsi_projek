import json

reg_file = "models_registry_full.json"
with open(reg_file, "r", encoding="utf-8") as f:
    data = json.load(f)

# Cek apakah PRO-V27 sudah ada
existing_ids = [m["id"] for m in data.get("models", [])]
if "PRO-V27" not in existing_ids:
    pro_v27_model = {
        "id": "PRO-V27",
        "ref_id": "REF-27-PRO",
        "name": "Model PRO V27 Single LightGBM 97F Dynamic Zone-SL R:R 1:2.2 (Max Cuan PRO)",
        "short_name": "[PRO-V27] Single LGBM Dynamic Zone-SL R:R 1:2.2",
        "architecture": "Pure LightGBM 1-Stage (NewDXY-97F Causal) + Dynamic Zone-SL (R:R 1:2.2) + Margin>=0.07 + Pure Probabilistic (GK>=0.00)",
        "features_count": 97,
        "horizon_bars": 48,
        "tp_usd": 15.0,
        "sl_usd": 6.8,
        "tp_dollars": 15.0,
        "sl_dollars": 6.8,
        "tp_sl_label": "Dynamic Zone-SL (R:R 1:2.2, Margin 0.07)",
        "start_date": "2026-11-16 01:35:00",
        "threshold": 54.5,
        "model_path": "model_m15_pro_v27.pkl",
        "model_file": "model_m15_pro_v27.pkl",
        "excel_path": "Laporan_Forward_Testing_M15_PRO.xlsx",
        "magic": 155701,
        "starting_balance": 500.0,
        "current_balance": 500.0,
        "net_pnl_usd": 0.0,
        "net_pnl_idr": 0,
        "loss_win_ratio": 0.0,
        "total_trades": 0,
        "wins": 0,
        "losses": 0,
        "beps": 0,
        "win_rate": 0.0,
        "profit_factor": 0.0,
        "max_drawdown": 0.0,
        "status": "ACTIVE_PRO",
        "generation": "Generasi 12 (Ref 27 - Pure LightGBM 1-Stage NewDXY-97F Scale-Inv PRO)",
        "role": "M15 PRO (Magic: 155701)",
        "category": "Champion PRO Single LightGBM",
        "badge": "PRO CHAMPION (V27)",
        "badge_color": "emerald",
        "description": "Model PRO V27 Menggunakan Bobot Single LightGBM REF-27 dengan Eksekusi Dynamic Zone-SL R:R 1:2.2 (Margin>=0.07). OOS 5.000 Candle: 282 trade, WR 57.8%, Net PnL +$2,428.05 USD, PF 3.05, Max DD $58.44 USD.",
        "oos_5k_trades": 282,
        "oos_win_rate": 57.8,
        "oos_pnl_usd": 2428.05,
        "whipsaw_status": "Teruji 5.000 OOS Candle Bebas Leakage (PnL +$2,428.05, PF 3.05, DD $58.44)",
        "trade_log": [],
        "execution_protocol": "MARKET_DYNAMIC",
        "execution_name": "Dynamic Zone-SL Market Protocol (R:R 1:2.2, Margin 0.07)"
    }
    # Sisipkan di index 1 (tepat setelah SKRIPSI-V27)
    data["models"].insert(1, pro_v27_model)
    with open(reg_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print("Berhasil mendaftarkan PRO-V27 ke models_registry_full.json!")
else:
    print("PRO-V27 sudah ada di models_registry_full.json.")
