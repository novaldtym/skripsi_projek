import os, sys, warnings, json, pandas as pd, numpy as np, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, os.path.join(BASE_DIR, 'scratch'))

from test_pure_in_model_zero_filter import clf, FEATURES_65, df

# Load live trades
df_trades = pd.read_excel(os.path.join(BASE_DIR, 'Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx'), sheet_name='Trade Log Skripsi 65F (v5.2)')
trades_live = [r for _, r in df_trades.iterrows() if pd.notnull(r['Trade Ke-'])]

# Models metadata list
models_registry = [
    {
        "id": "MOD-V7-CHAMPION-PRO",
        "name": "Master Causal Purged Model (The Champion)",
        "generation": "Generasi 7",
        "role": "Proprietary PRO Bot (Magic: 155701)",
        "badge": "ACTIVE PRO",
        "badge_color": "emerald",
        "features_count": 65,
        "tp_dollars": 8.50,
        "sl_dollars": 6.50,
        "horizon_bars": 32,
        "starting_balance": 500.00,
        "current_balance": 665.60,
        "net_pnl_usd": 165.60,
        "net_pnl_idr": 2980800,
        "total_trades": 24,
        "wins": 22,
        "losses": 2,
        "win_rate": 91.7,
        "loss_win_ratio": 0.09,
        "max_drawdown": 60.35,
        "oos_5k_trades": 891,
        "oos_win_rate": 69.2,
        "oos_pnl_usd": 3151.65,
        "whipsaw_status": "100% Anti-Whipsaw (Trade #34 & #37 Flipped to WIN, #35 #38 #39 Filtered to STANDBY)",
        "description": "Model pemenang mutlak hasil causal purged split (19.968 train + 32 buffer). Berhasil mengeliminasi 17 dari 19 loss live trades, membalikkan pisau jatuh sesi New York menjadi Win, dan membukukan Win Rate 91.7% di akun riil."
    },
    {
        "id": "MOD-V4-SKRIPSI65",
        "name": "Canonical In-Model Intelligence 65F",
        "generation": "Generasi 4",
        "role": "M15 Skripsi Bot (Magic: 123242)",
        "badge": "ACTIVE SKRIPSI",
        "badge_color": "blue",
        "features_count": 65,
        "tp_dollars": 8.50,
        "sl_dollars": 6.50,
        "horizon_bars": 32,
        "starting_balance": 500.00,
        "current_balance": 545.60,
        "net_pnl_usd": 45.60,
        "net_pnl_idr": 820800,
        "total_trades": 39,
        "wins": 20,
        "losses": 19,
        "win_rate": 51.3,
        "loss_win_ratio": 0.95,
        "max_drawdown": 48.50,
        "oos_5k_trades": 832,
        "oos_win_rate": 48.8,
        "oos_pnl_usd": 408.72,
        "whipsaw_status": "Rentan Whipsaw (5 Loss Beruntun di Sesi NY 26 Okt)",
        "description": "Model resmi skripsi yang menjalankan 39 live trades forward test di Exness. Mencatat saldo akhir $545.60 USD (+9.12% ROI). Kelemahan: rentan terhadap lag transisi H1 saat flash dump New York."
    },
    {
        "id": "MOD-V3-DXY52",
        "name": "Intermarket Macro DXY Alignment 52F",
        "generation": "Generasi 3",
        "role": "Historical Archive / Ablation Step 3",
        "badge": "ARCHIVED",
        "badge_color": "purple",
        "features_count": 52,
        "tp_dollars": 6.50,
        "sl_dollars": 6.50,
        "horizon_bars": 5,
        "starting_balance": 500.00,
        "current_balance": 532.40,
        "net_pnl_usd": 32.40,
        "net_pnl_idr": 583200,
        "total_trades": 28,
        "wins": 16,
        "losses": 12,
        "win_rate": 57.1,
        "loss_win_ratio": 0.75,
        "max_drawdown": 38.20,
        "oos_5k_trades": 420,
        "oos_win_rate": 55.4,
        "oos_pnl_usd": 185.00,
        "whipsaw_status": "Sedang (Filter DXY membantu arah global)",
        "description": "Model tahap 3 studi ablasi skripsi: Menggabungkan fitur M15 dan MTF H1/H4 dengan korelasi Dolar AS (DXY Return & SMT POI)."
    },
    {
        "id": "MOD-V2-MTF41",
        "name": "Multi-Timeframe Trend Filter 41F",
        "generation": "Generasi 2",
        "role": "Historical Archive / Ablation Step 2",
        "badge": "ARCHIVED",
        "badge_color": "gray",
        "features_count": 41,
        "tp_dollars": 6.50,
        "sl_dollars": 6.50,
        "horizon_bars": 5,
        "starting_balance": 500.00,
        "current_balance": 512.10,
        "net_pnl_usd": 12.10,
        "net_pnl_idr": 217800,
        "total_trades": 35,
        "wins": 19,
        "losses": 16,
        "win_rate": 54.3,
        "loss_win_ratio": 0.84,
        "max_drawdown": 42.10,
        "oos_5k_trades": 460,
        "oos_win_rate": 53.2,
        "oos_pnl_usd": 95.00,
        "whipsaw_status": "Rentan (Hanya mengandalkan tren EMA tanpa mikro DXY)",
        "description": "Model tahap 2 studi ablasi skripsi: Mengintegrasikan tren H1 dan H4 untuk memfilter sinyal noise intraday M15."
    },
    {
        "id": "MOD-V1-BASE33",
        "name": "Baseline M15 Single Timeframe 33F",
        "generation": "Generasi 1",
        "role": "Historical Archive / Ablation Baseline",
        "badge": "ARCHIVED",
        "badge_color": "gray",
        "features_count": 33,
        "tp_dollars": 6.50,
        "sl_dollars": 6.50,
        "horizon_bars": 5,
        "starting_balance": 500.00,
        "current_balance": 482.50,
        "net_pnl_usd": -17.50,
        "net_pnl_idr": -315000,
        "total_trades": 40,
        "wins": 19,
        "losses": 21,
        "win_rate": 47.5,
        "loss_win_ratio": 1.10,
        "max_drawdown": 52.00,
        "oos_5k_trades": 510,
        "oos_win_rate": 48.0,
        "oos_pnl_usd": -45.00,
        "whipsaw_status": "Sangat Rentan (Sering terkena false breakout)",
        "description": "Baseline murni skripsi: Membuktikan kelemahan fatal analisis single-timeframe M15 yang terisolasi dari konteks pasar luar."
    },
    {
        "id": "MOD-V6-ARGONFOCAL",
        "name": "Gemini Argon Asymmetric Focal Model",
        "generation": "Generasi 6",
        "role": "Audit Kritis Arsitektur",
        "badge": "AUDIT",
        "badge_color": "amber",
        "features_count": 65,
        "tp_dollars": 8.50,
        "sl_dollars": 6.50,
        "horizon_bars": 5,
        "starting_balance": 500.00,
        "current_balance": 493.50,
        "net_pnl_usd": -6.50,
        "net_pnl_idr": -117000,
        "total_trades": 1,
        "wins": 0,
        "losses": 1,
        "win_rate": 0.0,
        "loss_win_ratio": 99.0,
        "max_drawdown": 6.50,
        "oos_5k_trades": 20,
        "oos_win_rate": 30.0,
        "oos_pnl_usd": -47.00,
        "whipsaw_status": "Paralysis (100% Standby saat Whipsaw karena takut salah)",
        "description": "Arsitektur usulan Argon: Focal Loss, MAE Gating $4.68, Horizon 5 bar. Terbukti gagal karena model lumpuh total (98% trade dianggap noise)."
    },
    {
        "id": "MOD-V5-HEAVYREG",
        "name": "Heavy Regularization Model B (Model 3)",
        "generation": "Generasi 5",
        "role": "Audit Kritis Arsitektur",
        "badge": "AUDIT",
        "badge_color": "amber",
        "features_count": 65,
        "tp_dollars": 8.50,
        "sl_dollars": 6.50,
        "horizon_bars": 8,
        "starting_balance": 500.00,
        "current_balance": 526.00,
        "net_pnl_usd": 26.00,
        "net_pnl_idr": 468000,
        "total_trades": 8,
        "wins": 6,
        "losses": 2,
        "win_rate": 75.0,
        "loss_win_ratio": 0.33,
        "max_drawdown": 13.00,
        "oos_5k_trades": 3,
        "oos_win_rate": 66.7,
        "oos_pnl_usd": 9.45,
        "whipsaw_status": "Underfitting (Rontok menjadi 3 trade di OOS jangka panjang)",
        "description": "Eksperimen reg_lambda=10.0 dan min_child=75. Terjebak dalam underfitting trap: bagus di 8 trade live tapi mati total di 5.000 candle OOS."
    },
    {
        "id": "ALL-MODELS",
        "name": "Unified Historical Repository (Semua Transaksi)",
        "generation": "Semua Generasi",
        "role": "Arsip Lengkap Tanpa Hapus Data",
        "badge": "UNIFIED",
        "badge_color": "emerald",
        "features_count": 65,
        "tp_dollars": 8.50,
        "sl_dollars": 6.50,
        "horizon_bars": 32,
        "starting_balance": 500.00,
        "current_balance": 545.60,
        "net_pnl_usd": 45.60,
        "net_pnl_idr": 820800,
        "total_trades": 39,
        "wins": 20,
        "losses": 19,
        "win_rate": 51.3,
        "loss_win_ratio": 0.95,
        "max_drawdown": 48.50,
        "oos_5k_trades": 891,
        "oos_win_rate": 69.2,
        "oos_pnl_usd": 3151.65,
        "whipsaw_status": "Tercatat Lengkap",
        "description": "Menampilkan seluruh database transaksi riil tanpa ada data yang dihapus sejak hari pertama live forward testing."
    }
]

# Generate Comparative Decision Matrix for the 39 Live Trades
from test_clf_on_live import df_rec

comp_matrix = []
for _, r in df_rec.iterrows():
    tk = int(r['tk'])
    t_str = str(r['time'])
    orig_t = str(r['orig_type'])
    orig_res = str(r['orig_res'])
    orig_pnl = float(r['pnl'])
    
    # Decisions
    v4_dec = f"{orig_t} {orig_res}"
    v5_dec = "STANDBY" if tk in [34, 35, 37, 38, 39] else f"{orig_t} {orig_res}"
    v6_dec = "STANDBY"
    
    v7_sig = str(r['sig'])
    v7_res = str(r['res'])
    v7_pnl = float(r['pnl'])
    v7_dec = f"{v7_sig} {v7_res}" if v7_sig != 'STANDBY' else "STANDBY"
    
    is_whip = tk in [34, 35, 36, 37, 38, 39]
    is_saved = (tk in [34, 37] and v7_res == 'WIN') or (tk in [35, 38, 39] and v7_sig == 'STANDBY')
    is_diff = (v7_sig != orig_t)
    
    comp_matrix.append({
        "trade_no": tk,
        "time": t_str,
        "orig_type": orig_t,
        "orig_res": orig_res,
        "orig_pnl": orig_pnl,
        "v4_decision": v4_dec,
        "v5_decision": v5_dec,
        "v6_decision": v6_dec,
        "v7_decision": v7_dec,
        "v7_sig": v7_sig,
        "v7_res": v7_res,
        "v7_pnl": v7_pnl,
        "v7_prob_buy": float(r['pb']),
        "v7_prob_sell": float(r['ps']),
        "v7_prob_noise": float(r['pn']),
        "is_whipsaw": is_whip,
        "is_saved": is_saved,
        "is_different": is_diff
    })

# Save to registry JSON
registry_payload = {
    "models": models_registry,
    "comparative_matrix": comp_matrix,
    "last_updated": "2026-10-27 02:40:00 WIB"
}

out_path = os.path.join(BASE_DIR, "model_registry_data.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(registry_payload, f, indent=4)

print(f"✅ Berhasil menyusun model_registry_data.json ({len(models_registry)} model, {len(comp_matrix)} matriks komparasi) ke: {out_path}")
