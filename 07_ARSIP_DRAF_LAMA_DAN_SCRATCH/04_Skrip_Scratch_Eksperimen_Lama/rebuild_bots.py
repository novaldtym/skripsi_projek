import os
import sys

BASE_DIR = r"D:\SKRIPSI INFORMATIKA"

def rebuild_skripsi_bot():
    bot_path = os.path.join(BASE_DIR, "Eksekusi_Otomatis_Trading_Bot.py")
    with open(bot_path, "r", encoding="utf-8") as f:
        text = f.read()

    idx = text.find("def log_m15(msg):")
    if idx == -1:
        raise ValueError("def log_m15 not found")
    body = text[idx:]

    header = '''"""
=============================================================================
ROBOT TRADING KANONIKAL M15 - 65 FITUR & AI ADAPTIVE SNIPER (v5.2 UNIFIED)
=============================================================================
Single Model Utama Penelitian Skripsi S1 Informatika UPN Veteran Yogyakarta:
- Peneliti: Nouval Ditya Maheswara (NIM: 123230165)
- Algoritma: LightGBM Tuned (65 Fitur Kausal: Spasial SMC + MTF H1/H4 + DXY + Volatilitas)
- Horizon Prediksi: 75 Menit (5 Candle M15 / T+5)
- Arsitektur: Full AI End-to-End Decision
- Seleksi Sinyal: Selective Prediction (>= 60% Normal Entry, >= 65% Sniper High-Precision)
- Eksekusi: Lot 0.01 Standard, SL Ketat -$6.50, TP Adaptif +$8.50 s/d +$11.00
- Manajemen Exit: Multi-Tier Trailing Lock, BEP Impas (+ $0.20), & 75-Min Horizon Close
- Sinkronisasi: Terhubung langsung dengan Web Dashboard & Auto-Logger Excel
=============================================================================
"""

import os
import sys
import time
import socket
import json
import joblib
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import MetaTrader5 as mt5
import warnings
import traceback
warnings.filterwarnings('ignore')

# Reconfigure stdout/stderr for Windows CMD safety (CP1252 / CP437)
if hasattr(sys.stdout, 'reconfigure'):
    try: sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
if hasattr(sys.stderr, 'reconfigure'):
    try: sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass

# Auto-Logger forward testing Excel
from Auto_Logger_Forward_Testing import sync_mt5_trades_to_excel

_lock_socket = None
INSTANCE_PORT = 48901

def acquire_single_instance_lock():
    global _lock_socket
    try:
        _lock_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        _lock_socket.bind(('127.0.0.1', INSTANCE_PORT))
        _lock_socket.listen(1)
        return True
    except socket.error:
        return False

class _SafeStream:
    def __init__(self, log_name="bot_m15_unified.log"):
        self.log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), log_name)
    def write(self, s):
        if not s: return
        try:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(s)
        except Exception: pass
    def flush(self): pass

if sys.stdout is None: sys.stdout = _SafeStream()
if sys.stderr is None: sys.stderr = _SafeStream()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TELEMETRY_M15_PATH = os.path.join(BASE_DIR, "telemetry_m15.json")
TELEMETRY_PRO_PATH = os.path.join(BASE_DIR, "telemetry_m15_pro.json")
EXCEL_M15_PATH     = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx")

MODEL_PATH_PRIMARY  = os.path.join(BASE_DIR, "model_m15_skripsi_65f_real_macro_v19.npz")
MODEL_PATH_FALLBACK = os.path.join(BASE_DIR, "model_m15_skripsi_65f_real_macro.pkl")

# Terminal MT5 Exness Utama (Akun 463897979 / Exness-MT5Trial17)
MT5_EXNESS = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
ACTIVE_MT5_PATH = MT5_EXNESS

SYMBOL = "XAUUSD"
MAGIC_M15 = 123242      # Magic Utama Skripsi v4.2
ACTIVE_MAGICS = [MAGIC_M15, 123230]

LOT_SIZE = 0.01

# Manajemen Resiko & Target
SL_POINTS_FIXED   = 65.0   # Stop Loss Ketat $6.50
TP_NORMAL_POINTS  = 85.0   # Take Profit Normal $8.50 (RRR 1:1.31)
TP_SNIPER_POINTS  = 110.0  # Take Profit Sniper $11.00 (RRR 1:1.69)

CONF_ENTRY_MIN    = 60.0   # Threshold Selective Entry (60%)
CONF_SNIPER_MIN   = 65.0   # Threshold Sniper High-Precision (65%)

# Parameter Trailing & BEP (Hasil Analisis Kausal Counterfactual)
TIER1_TRIGGER_USD = 2.50   # Floating +$2.50 (+25 pips) -> Kunci BEP +$0.20
TIER1_LOCK_USD    = 0.20
TIER2_TRIGGER_USD = 4.50   # Floating +$4.50 (+45 pips) -> Kunci minimal +$2.00
TIER2_LOCK_USD    = 2.00
TIER3_TRIGGER_USD = 7.00   # Floating +$7.00 (+70 pips) -> Kunci minimal +$4.50
TIER3_LOCK_USD    = 4.50
TIER4_TRIGGER_USD = 10.00  # Floating >= $10.00 -> Trailing $2.50 di bawah puncak
TIER4_TRAILING_BUFFER = 2.50

ENABLE_HYBRID_SMART_EXIT = True
ENABLE_75M_HORIZON_CLOSE = True
ENABLE_AI_CUTLOSS        = True
AI_CUTLOSS_REV_PROB      = 65.0

peak_profits = {}

class NativeNumpyLGBMModel:
    """Zero C++ DLL, Zero AVX, Zero Crash on AMD/Old CPUs Pure NumPy Engine"""
    def __init__(self, npz_path):
        data = np.load(npz_path)
        self.split_feat = data['split_feat']
        self.threshold = data['threshold']
        self.left = data['left']
        self.right = data['right']
        self.leaf = data['leaf']
        self.tree_starts = data['tree_starts']
        self.num_trees = len(self.tree_starts) - 1
        self.num_classes = int(data['num_classes'])
        self.n_features_in_ = int(data['num_features'])

    def predict_proba(self, X):
        if hasattr(X, 'values'):
            X = X.values
        X = np.asarray(X, dtype=np.float32)
        if len(X.shape) == 1:
            X = X.reshape(1, -1)
        
        n_samples = X.shape[0]
        results = np.zeros((n_samples, self.num_classes), dtype=np.float32)
        
        split_feat = self.split_feat
        threshold = self.threshold
        left = self.left
        right = self.right
        leaf = self.leaf
        tree_starts = self.tree_starts
        num_classes = self.num_classes
        num_trees = self.num_trees
        
        for s in range(n_samples):
            row = X[s]
            raw = np.zeros(num_classes, dtype=np.float32)
            for t in range(num_trees):
                c = t % num_classes
                base = tree_starts[t]
                curr = 0
                while split_feat[base + curr] != -1:
                    val = row[split_feat[base + curr]]
                    if np.isnan(val) or val <= threshold[base + curr]:
                        curr = left[base + curr]
                    else:
                        curr = right[base + curr]
                raw[c] += leaf[base + curr]
            
            # Softmax
            raw -= np.max(raw)
            exp_r = np.exp(raw)
            results[s] = exp_r / np.sum(exp_r)
            
        return results

    def predict(self, X):
        return self.predict_proba(X)

    def set_params(self, **kwargs):
        pass

def load_universal_lgbm_model(path):
    # 1. Paling Prioritas: Pure NumPy .npz (Zero C++ DLL, 100% Anti-Crash di Semua CPU)
    npz_path = os.path.splitext(path)[0] + ".npz"
    if os.path.exists(npz_path):
        try:
            return NativeNumpyLGBMModel(npz_path), npz_path
        except Exception:
            pass
    if path.endswith(".npz") and os.path.exists(path):
        try:
            return NativeNumpyLGBMModel(path), path
        except Exception:
            pass
    # 2. Universal Text .txt
    txt_path = os.path.splitext(path)[0] + ".txt"
    if os.path.exists(txt_path):
        try:
            import lightgbm as lgb
            b = lgb.Booster(model_file=txt_path)
            return b, txt_path
        except Exception:
            pass
    # 3. Fallback Pickle .pkl
    if os.path.exists(path):
        try:
            import joblib
            m = joblib.load(path)
            try: m.set_params(n_jobs=1)
            except Exception: pass
            return m, path
        except Exception:
            pass
    return None, None

def get_active_skripsi_config():
    """Membaca konfigurasi model Skripsi aktif secara dinamis dari active_model_state.json (Hot-Reloadable)."""
    state_file = os.path.join(BASE_DIR, "active_model_state.json")
    default_cfg = {
        "model_id": "SKRIPSI-65F-V19",
        "model_name": "Model Skripsi 65F Boundary-Aware (Ref 19 - Ceiling Exhaustion & Support Reversal)",
        "model_path": os.path.join(BASE_DIR, "model_m15_skripsi_65f_real_macro_v19.npz"),
        "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V19.xlsx"),
        "sheet_title": "Trade_History_Skripsi",
        "summary_sheet_title": "Ringkasan_Statistik_Skripsi",
        "start_date": datetime(2026, 11, 4, 23, 45, 0),
        "threshold_entry": 54.5,
        "is_off": False
    }
    if not os.path.exists(state_file):
        return default_cfg
    try:
        with open(state_file, "r", encoding="utf-8") as f:
            s = json.load(f)
        active_id = s.get("active_skripsi_model_id", "SKRIPSI-65F-V19")
        if active_id in ["OFF", "NONE"]:
            default_cfg["is_off"] = True
            default_cfg["model_id"] = "OFF"
            return default_cfg
        elif active_id == "SKRIPSI-65F-V19":
            default_cfg["model_id"] = "SKRIPSI-65F-V19"
            default_cfg["model_name"] = "Model Skripsi 65F Boundary-Aware (Ref 19 - Ceiling Exhaustion & Support Reversal)"
            default_cfg["model_path"] = os.path.join(BASE_DIR, "model_m15_skripsi_65f_real_macro_v19.npz")
            default_cfg["excel_path"] = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V19.xlsx")
            default_cfg["start_date"] = datetime(2026, 11, 4, 23, 45, 0)
            default_cfg["threshold_entry"] = 54.5
        elif active_id == "SKRIPSI-65F-REALMACRO":
            default_cfg["model_id"] = "SKRIPSI-65F-REALMACRO"
            default_cfg["model_name"] = "Model Skripsi 65F Makro Riil Kausal (Ref 14 - Backbone Resmi S1)"
            default_cfg["model_path"] = os.path.join(BASE_DIR, "model_m15_skripsi_65f_real_macro.pkl")
            default_cfg["excel_path"] = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_RealMacro.xlsx")
            default_cfg["start_date"] = datetime(2026, 11, 4, 18, 0, 0)
        return default_cfg
    except Exception:
        return default_cfg

def get_skripsi_sync_params():
    cfg = get_active_skripsi_config()
    return {
        "excel_path": cfg["excel_path"],
        "model_label": cfg["model_name"],
        "sheet_title": cfg["sheet_title"],
        "summary_sheet_title": cfg["summary_sheet_title"],
        "start_date": cfg["start_date"]
    }

import real_macro_pipeline as rmp
from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features

# 65 FITUR RESMI MODEL BARU IN-MODEL INTELLIGENCE (LENGKAP DENGAN DXY, H1, H4, SESI, & VOLATILITAS)
FEATURES_65 = CANONICAL_65
FEATURES_50 = CANONICAL_65
FEATURES_57 = CANONICAL_65

'''
    with open(bot_path, "w", encoding="utf-8") as f:
        f.write(header + body)
    print("rebuild_skripsi_bot: SUCCESS")

def rebuild_pro_bot():
    bot_path = os.path.join(BASE_DIR, "Eksekusi_Otomatis_Trading_Bot_M15_PRO.py")
    with open(bot_path, "r", encoding="utf-8") as f:
        text = f.read()

    idx = text.find("def log_pro(msg):")
    if idx == -1:
        raise ValueError("def log_pro not found")
    body = text[idx:]

    header = '''"""
=============================================================================
ROBOT TRADING M15 PRO - 77 FITUR & MODEL V5.4 MASTER STANDALONE
=============================================================================
Model Proprietary Komersial & Hak Paten:
- Algoritma: LightGBM Tuned (77 Fitur: 65 Kausal Skripsi + 12 Institusional)
- Target Labeling: Triple-Barrier Dynamic Volatility (Target TP +$8.50 vs SL -$6.50 dalam 25 Bar)
- Eksekusi: Dual-Engine Micro Sniper (SL -$5.00 Ketat, TP +$9.50 s/d +$12.50 Ekspansif)
- Trailing / Lock 2-Tier:
    * Tier 1 (BEP Lock): Floating >= +$2.20 -> Kunci SL ke Entry +$0.30
    * Tier 2 (Profit Lock): Floating >= +$5.50 -> Kunci SL ke Entry +$3.00
- Micro-Trigger Sumbu: Bonus 35% Wick untuk optimalisasi harga masuk
- Magic Number: 155701 (Hedging mode, zero collision dengan Skripsi 123242)
- Port Socket Lock: 48903
=============================================================================
"""

import os
import sys
import time
import socket
import json
import joblib
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import MetaTrader5 as mt5
import warnings
import traceback
warnings.filterwarnings('ignore')

# Reconfigure stdout/stderr for Windows CMD safety (CP1252 / CP437)
if hasattr(sys.stdout, 'reconfigure'):
    try: sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
if hasattr(sys.stderr, 'reconfigure'):
    try: sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass

# Auto-Logger forward testing Excel
from Auto_Logger_Forward_Testing import sync_mt5_trades_to_excel

_lock_socket = None
INSTANCE_PORT = 48903

def acquire_single_instance_lock():
    global _lock_socket
    try:
        _lock_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        _lock_socket.bind(('127.0.0.1', INSTANCE_PORT))
        _lock_socket.listen(1)
        return True
    except socket.error:
        return False

class _SafeStream:
    def __init__(self, log_name="bot_m15_pro.log"):
        self.log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), log_name)
    def write(self, s):
        if not s: return
        try:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(s)
        except Exception: pass
    def flush(self): pass

if sys.stdout is None: sys.stdout = _SafeStream()
if sys.stderr is None: sys.stderr = _SafeStream()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TELEMETRY_PATH = os.path.join(BASE_DIR, "telemetry_m15_pro.json")
EXCEL_PRO_PATH  = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO.xlsx")
MODEL_PATH      = os.path.join(BASE_DIR, "model_m15_pro_73f_real_macro_v20.npz")
META_PATH       = os.path.join(BASE_DIR, "model_m15_pro_77_features_meta.pkl")

# Path MT5
MT5_FALLBACK = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
ACTIVE_MT5_PATH = MT5_FALLBACK

SYMBOL = "XAUUSD"
MAGIC_M15_PRO = 155701
LOT_SIZE = 0.01

# PARAMETER MODEL V5.4 MASTER RESMI:
SL_POINTS_FIXED  = 50.0   # Stop Loss Ketat $5.00
TP_NORMAL_POINTS = 95.0   # Take Profit Normal $9.50 (RRR 1:1.90)
TP_SNIPER_POINTS = 125.0  # Take Profit Sniper $12.50 (RRR 1:2.50)

CONF_ENTRY_MIN  = 60.0    # Ambang batas eksekusi (60%)
CONF_SNIPER_MIN = 65.0    # Ambang batas target sniper (65%)

from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features
import real_macro_pipeline as rmp

# 77 FITUR RESMI MODEL V5.4 MASTER
FEATURES_77 = [
    # 65 FITUR SKRIPSI KAUSAL MURNI
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio',
    'FVG_Bull', 'FVG_Bear', 'Dist_Support', 'Dist_Resistance',
    'BOS_Bull', 'BOS_Bear', 'CHoCH_Bull', 'CHoCH_Bear',
    'Liquidity_Sweep_High', 'Liquidity_Sweep_Low',
    'Order_Block_Bull', 'Order_Block_Bear',
    'Fibo_Pos_100', 'Fibo_Dist_382', 'Fibo_Dist_500', 'Fibo_Dist_618',
    'RSI_14', 'BB_Bandwidth', 'BB_Pos',
    'XAU_Return_1', 'XAU_Return_3', 'XAU_Return_5',
    'Consecutive_Bull', 'Consecutive_Bear',
    'ATR_14', 'ADX_14', 'Volume_Ratio', 'Swing_High_20',
    'Zone_A_Bounce_Bull', 'Zone_A_Bounce_Bear',
    'Zone_B_Prox_Bull', 'Zone_B_Prox_Bear',
    'Zone_Clearance_Safe_Bull', 'Zone_Clearance_Safe_Bear',
    'EMA_9_Cross_26_Bull', 'Dist_EMA9_M15', 'Dist_EMA26_M15', 'Spread_EMA_9_26',
    'Pullback_EMA_Bull', 'Pullback_EMA_Bear',
    'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
    'DXY_Dist_Resistance', 'DXY_Dist_Support',
    'DXY_At_Supply_POI', 'DXY_At_Demand_POI',
    'DXY_RSI_14', 'DXY_BOS_Bull', 'DXY_BOS_Bear',
    'SMT_Divergence_Bull', 'SMT_Divergence_Bear',
    'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50',
    'Trend_H4_Bull', 'Trend_H4_Strong', 'H4_Dist_EMA50',
    'Is_NFP_Week', 'Is_CPI_Day', 'Is_FOMC_Week',
    # 12 FITUR INSTITUSIONAL ENHANCEMENT
    'Rejection_Resist_Index', 'Rejection_Support_Index',
    'Stoch_RSI_K', 'Stoch_RSI_D',
    'Stoch_RSI_Overbought', 'Stoch_RSI_Oversold',
    'Institutional_Flow_Index', 'Wyckoff_Spring_Test',
    'Pressure_Ratio', 'Spread_Volatility_Ratio',
    'SMC_Premium_Discount_Zone', 'Micro_Wick_Advantage'
]

class NativeNumpyLGBMModel:
    """Zero C++ DLL, Zero AVX, Zero Crash on AMD/Old CPUs Pure NumPy Engine"""
    def __init__(self, npz_path):
        data = np.load(npz_path)
        self.split_feat = data['split_feat']
        self.threshold = data['threshold']
        self.left = data['left']
        self.right = data['right']
        self.leaf = data['leaf']
        self.tree_starts = data['tree_starts']
        self.num_trees = len(self.tree_starts) - 1
        self.num_classes = int(data['num_classes'])
        self.n_features_in_ = int(data['num_features'])

    def predict_proba(self, X):
        if hasattr(X, 'values'):
            X = X.values
        X = np.asarray(X, dtype=np.float32)
        if len(X.shape) == 1:
            X = X.reshape(1, -1)
        
        n_samples = X.shape[0]
        results = np.zeros((n_samples, self.num_classes), dtype=np.float32)
        
        split_feat = self.split_feat
        threshold = self.threshold
        left = self.left
        right = self.right
        leaf = self.leaf
        tree_starts = self.tree_starts
        num_classes = self.num_classes
        num_trees = self.num_trees
        
        for s in range(n_samples):
            row = X[s]
            raw = np.zeros(num_classes, dtype=np.float32)
            for t in range(num_trees):
                c = t % num_classes
                base = tree_starts[t]
                curr = 0
                while split_feat[base + curr] != -1:
                    val = row[split_feat[base + curr]]
                    if np.isnan(val) or val <= threshold[base + curr]:
                        curr = left[base + curr]
                    else:
                        curr = right[base + curr]
                raw[c] += leaf[base + curr]
            
            # Softmax
            raw -= np.max(raw)
            exp_r = np.exp(raw)
            results[s] = exp_r / np.sum(exp_r)
            
        return results

    def predict(self, X):
        return self.predict_proba(X)

    def set_params(self, **kwargs):
        pass

def load_universal_lgbm_model(path):
    # 1. Paling Prioritas: Pure NumPy .npz (Zero C++ DLL, 100% Anti-Crash di Semua CPU)
    npz_path = os.path.splitext(path)[0] + ".npz"
    if os.path.exists(npz_path):
        try:
            return NativeNumpyLGBMModel(npz_path), npz_path
        except Exception:
            pass
    if path.endswith(".npz") and os.path.exists(path):
        try:
            return NativeNumpyLGBMModel(path), path
        except Exception:
            pass
    # 2. Universal Text .txt
    txt_path = os.path.splitext(path)[0] + ".txt"
    if os.path.exists(txt_path):
        try:
            import lightgbm as lgb
            b = lgb.Booster(model_file=txt_path)
            return b, txt_path
        except Exception:
            pass
    # 3. Fallback Pickle .pkl
    if os.path.exists(path):
        try:
            import joblib
            m = joblib.load(path)
            try: m.set_params(n_jobs=1)
            except Exception: pass
            return m, path
        except Exception:
            pass
    return None, None

'''
    with open(bot_path, "w", encoding="utf-8") as f:
        f.write(header + body)
    print("rebuild_pro_bot: SUCCESS")

if __name__ == "__main__":
    rebuild_skripsi_bot()
    rebuild_pro_bot()

