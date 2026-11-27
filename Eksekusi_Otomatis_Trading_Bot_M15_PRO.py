"""
=============================================================================
ROBOT TRADING M15 PRO - 79 FITUR QUANT-TRADER HYBRID (REF 23 - PURE CAUSAL)
=============================================================================
Arsitektur Proprietary Pure-ML Zero-Leakage:
- Algoritma: LightGBM Regularized (79 Fitur: 65 Kausal Skripsi + 8 Institusional + 6 Quant-Trader)
- Target Labeling: Unweighted Triple-Barrier 24-Bar (TP +$8.50 vs SL -$6.50)
- Manajemen Exit: Murni Server Fixed TP ($8.50) & Fixed SL ($6.50) ONLY
  (MUTLAK TANPA BEP, TANPA TRAILING STOP, TANPA HORIZON CLOSE, TANPA CUT-LOSS)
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
MODEL_PATH      = os.path.join(BASE_DIR, "model_m15_pro_v28.pkl")
META_PATH       = os.path.join(BASE_DIR, "model_m15_pro_77_features_meta.pkl")

import real_macro_pipeline as _rmp_check
import ref25_ref26_engine as r26
import ref29_pro_engine as r29
import ref30_pro_engine as r30
import ref31_engine as r31

# Path MT5
MT5_FALLBACK = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
ACTIVE_MT5_PATH = MT5_FALLBACK

SYMBOL = "XAUUSD"
MAGIC_M15_PRO = 155701
LOT_SIZE = 0.01
peak_profits_pro = {}
_last_pro_auto_sync_ts = 0
_last_pro_active_pos_count = 0

# PARAMETER MODEL PRO REF 23 RESMI (PURE TP/SL ONLY):
SL_POINTS_FIXED  = 65.0   # Stop Loss Fixed $6.50
TP_NORMAL_POINTS = 85.0   # Take Profit Fixed $8.50 (RRR 1:1.31)
TP_SNIPER_POINTS = 85.0   # Seragam Pure TP $8.50 (Zero modifikasi TP/SL dinamis)

CONF_ENTRY_MIN  = 54.5    # Ambang batas eksekusi terkalibrasi Purged CV (54.5%)
CONF_SNIPER_MIN = 60.0    # Ambang diagnostik high-confidence (60.0%)

# Parameter Exit PRO Murni: FIXED TP ($8.50) & FIXED SL ($6.50) ONLY
# MUTLAK: ZERO BEP, ZERO TRAILING, ZERO HORIZON CLOSE, ZERO EARLY CUT-LOSS.
# Posisi dibiarkan berjalan 100% sampai tersentuh Take Profit atau Stop Loss oleh server MT5.

from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features
import real_macro_pipeline as rmp

# 77 FITUR RESMI MODEL V5.4 MASTER
# Jam Sesi Toksik & Moderat & Fallback Helpers
TOXIC_HOURS = [6, 9, 10, 13, 16, 19, 20, 21, 22]
MODERATE_HOURS = [8, 14, 17, 18]
macro_news = None
FEATURES_65 = CANONICAL_65
PRO_73_FEATS = rmp.FEATS_PRO_73
CLEAN_CAUSAL_FEATS = rmp.FEATS_PRO_73
extract_73_pro_features = rmp.extract_real_macro_features
extract_54_causal_clean_features = rmp.extract_real_macro_features
extract_65_features = rmp.extract_real_macro_features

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
    """Zero C++ DLL, Zero AVX, Zero Crash on AMD/Old CPUs Pure NumPy Engine (Float64 Precision)"""
    def __init__(self, npz_path):
        data = np.load(npz_path)
        self.split_feat = data['split_feat']
        self.threshold = data['threshold'].astype(np.float64)
        self.left = data['left']
        self.right = data['right']
        self.leaf = data['leaf'].astype(np.float64)
        self.tree_starts = data['tree_starts']
        self.num_trees = len(self.tree_starts) - 1
        self.num_classes = int(data['num_classes'])
        self.n_features_in_ = int(data['num_features'])

    def predict_proba(self, X):
        if hasattr(X, 'values'):
            X = X.values
        X = np.asarray(X, dtype=np.float64)
        if len(X.shape) == 1:
            X = X.reshape(1, -1)
        
        n_samples = X.shape[0]
        results = np.zeros((n_samples, self.num_classes), dtype=np.float64)
        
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
            raw = np.zeros(num_classes, dtype=np.float64)
            for t in range(num_trees):
                c = t % num_classes
                curr = tree_starts[t]
                while split_feat[curr] != -1:
                    val = row[split_feat[curr]]
                    if np.isnan(val) or val <= threshold[curr]:
                        curr = left[curr]
                    else:
                        curr = right[curr]
                raw[c] += leaf[curr]
            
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
        except Exception as e:
            try: log_pro(f"[LOAD WARN] Gagal unpickle {os.path.basename(path)}: {e}")
            except Exception: pass
    return None, None

def log_pro(msg):
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S WIB")
    formatted = f"[{now_str}] [PRO 77F MASTER] {msg}"
    print(formatted, flush=True)

def get_active_pro_config():
    """Membaca konfigurasi model PRO aktif secara dinamis dari active_model_state.json & models_registry_full.json (Hot-Reloadable)."""
    state_file = os.path.join(BASE_DIR, "active_model_state.json")
    active_id = "PRO-V28"
    if os.path.exists(state_file):
        try:
            with open(state_file, "r", encoding="utf-8") as f:
                s = json.load(f)
            active_id = s.get("active_pro_model_id", "PRO-V28")
        except Exception:
            pass
            
    if active_id == "PRO-V31-67F":
        default_cfg = {
            "model_id": "PRO-V31-67F",
            "model_name": "Model PRO V31 67F Pure LightGBM Dual Binary (Core-67F REF-31)",
            "model_path": os.path.join(BASE_DIR, "model_m15_pro_v31.pkl"),
            "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_V31.xlsx"),
            "sheet_title": "Trade_History_PRO",
            "summary_sheet_title": "Ringkasan_Statistik_PRO",
            "start_date": datetime(2026, 11, 26, 23, 54, 36),
            "threshold_entry": 36.0,
            "magic": 155731,
            "is_off": False
        }
    elif active_id == "PRO-V30-117F":
        default_cfg = {
            "model_id": "PRO-V30-117F",
            "model_name": "Model PRO V30 117F Pure LightGBM Binary + LDN/NY Open Range",
            "model_path": os.path.join(BASE_DIR, "model_m15_pro_v30.pkl"),
            "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_V30.xlsx"),
            "sheet_title": "Trade_History_PRO",
            "summary_sheet_title": "Ringkasan_Statistik_PRO",
            "start_date": datetime(2026, 11, 26, 18, 6, 18),
            "threshold_entry": 36.0,
            "magic": 155730,
            "is_off": False
        }
    elif active_id == "PRO-V29-LABA":
        default_cfg = {
            "model_id": "PRO-V29-LABA",
            "model_name": "Model PRO V29 Laba Pure LightGBM Binary 113F (B1_RR1.50 DynRR CD6)",
            "model_path": os.path.join(BASE_DIR, "model_m15_pro_v29.pkl"),
            "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_V29.xlsx"),
            "sheet_title": "Trade_History_PRO",
            "summary_sheet_title": "Ringkasan_Statistik_PRO",
            "start_date": datetime(2026, 11, 26, 1, 36, 34),
            "threshold_entry": 36.0,
            "magic": 155729,
            "is_off": False
        }
    elif active_id == "PRO-V27":
        default_cfg = {
            "model_id": "PRO-V27",
            "model_name": "Model PRO V27 Single LightGBM 97F Dynamic Zone-SL R:R 1:2.2 (Max Cuan PRO)",
            "model_path": os.path.join(BASE_DIR, "model_m15_pro_v27.pkl"),
            "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO.xlsx"),
            "sheet_title": "Trade_History_PRO",
            "summary_sheet_title": "Ringkasan_Statistik_PRO",
            "start_date": datetime(2026, 11, 12, 23, 25, 0),
            "threshold_entry": 54.5,
            "magic": 155701,
            "is_off": False
        }
    else:
        default_cfg = {
            "model_id": active_id,
            "model_name": "Model PRO V28 Ensemble (60% LGBM + 40% XGBoost) 1-Stage NewDXY-97F Scale-Inv (Ref 28)",
            "model_path": os.path.join(BASE_DIR, "model_m15_pro_v28.pkl"),
            "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_V28.xlsx"),
            "sheet_title": "Trade_History_PRO",
            "summary_sheet_title": "Ringkasan_Statistik_PRO",
            "start_date": datetime(2026, 11, 12, 23, 25, 0),
            "threshold_entry": 54.5,
            "magic": 155701,
            "is_off": (active_id in ["OFF", "NONE"])
        }
    
    reg_file = os.path.join(BASE_DIR, "models_registry_full.json")
    if os.path.exists(reg_file):
        try:
            with open(reg_file, "r", encoding="utf-8") as f:
                reg_data = json.load(f)
            for m in reg_data.get("models", []):
                if m.get("id") == active_id:
                    default_cfg["model_name"] = m.get("name", default_cfg["model_name"])
                    if m.get("magic") is not None:
                        default_cfg["magic"] = int(m["magic"])
                    if m.get("model_path"):
                        default_cfg["model_path"] = os.path.join(BASE_DIR, m["model_path"])
                    elif m.get("model_file"):
                        default_cfg["model_path"] = os.path.join(BASE_DIR, m["model_file"])
                    if m.get("excel_path"):
                        default_cfg["excel_path"] = os.path.join(BASE_DIR, m["excel_path"])
                    if m.get("start_date"):
                        try:
                            default_cfg["start_date"] = datetime.strptime(m["start_date"], "%Y-%m-%d %H:%M:%S")
                        except Exception:
                            pass
                    if m.get("threshold"):
                        default_cfg["threshold_entry"] = float(m["threshold"])
                    break
        except Exception:
            pass

    return default_cfg

def get_pro_sync_params():
    cfg = get_active_pro_config()
    return {
        "excel_path": cfg["excel_path"],
        "model_label": cfg["model_name"],
        "sheet_title": cfg["sheet_title"],
        "summary_sheet_title": cfg["summary_sheet_title"],
        "start_date": cfg["start_date"]
    }

def load_pro_model(model_path=None):
    if not model_path:
        cfg = get_active_pro_config()
        model_path = cfg["model_path"]
    m, loaded_path = load_universal_lgbm_model(model_path)
    if m is None:
        alt_candidates = [
            os.path.join(BASE_DIR, "model_m15_pro_v27.pkl"),
            os.path.join(BASE_DIR, "model_m15_pro_v28.pkl"),
            os.path.join(BASE_DIR, "model_m15_pro_73f_real_macro_v20.npz")
        ]
        for alt_path in alt_candidates:
            if os.path.exists(alt_path) and alt_path != model_path:
                log_pro(f"[FALLBACK] Mencoba model alternatif: {os.path.basename(alt_path)}...")
                m, loaded_path = load_universal_lgbm_model(alt_path)
                if m is not None:
                    break
    if m is not None:
        n_f = getattr(m, 'n_features_in_', 0)
        log_pro(f"[OK] Model PRO {n_f} Fitur Berhasil Dimuat dari: {os.path.basename(loaded_path)}")
        return m
    else:
        log_pro(f"Gagal memuat {model_path}")
    log_pro(f"[ERROR] ERROR: Model PRO tidak ditemukan di {model_path}!")
    sys.exit(1)


def write_telemetry_pro(data):
    try:
        temp_path = TELEMETRY_PATH + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        os.replace(temp_path, TELEMETRY_PATH)
    except Exception:
        pass

def get_best_filling_mode():
    try:
        s_info = mt5.symbol_info(SYMBOL)
        if s_info:
            if s_info.filling_mode == 1:
                return mt5.ORDER_FILLING_FOK
            elif s_info.filling_mode == 2:
                return mt5.ORDER_FILLING_IOC
            elif s_info.filling_mode == 4:
                return mt5.ORDER_FILLING_RETURN
    except Exception:
        pass
    return mt5.ORDER_FILLING_IOC

def connect_mt5_pro():
    global SYMBOL
    log_pro("Menghubungkan ke Terminal MetaTrader 5...")
    if not mt5.initialize():
        if not mt5.initialize(path=ACTIVE_MT5_PATH):
            log_pro(f"GAGAL Inisialisasi MT5: {mt5.last_error()}")
            return False

    acc = mt5.account_info()
    if acc:
        log_pro(f"[OK] TERHUBUNG MT5 PRO! Akun: {acc.login} | Server: {acc.server} | Saldo: ${acc.balance:.2f} {acc.currency}")
    
    if not mt5.symbol_info(SYMBOL):
        if mt5.symbol_info("XAUUSDm"):
            SYMBOL = "XAUUSDm"
        elif mt5.symbol_info("GOLD"):
            SYMBOL = "GOLD"
    mt5.symbol_select(SYMBOL, True)
    return True

_last_pro_auto_sync_ts = 0
_last_pro_active_pos_count = 0

def get_pro29_cooldown_state(magic_number, start_date, current_bar_time):
    """Membaca histori deal tertutup MT5 (khusus magic_number PRO-V29) untuk cooldown 2-strike 6-bar kausal."""
    try:
        from_dt = (start_date - timedelta(hours=1)) if start_date else (datetime.now() - timedelta(days=14))
        deals = mt5.history_deals_get(from_dt, datetime.now() + timedelta(hours=1))
        if not deals:
            return 0, 0, 999
        pos_map = {}
        for d in deals:
            if not d.position_id:
                continue
            rec = pos_map.setdefault(d.position_id, {"in": None, "out": None})
            if d.entry == 0:
                rec["in"] = d
            elif d.entry in [1, 2]:
                rec["out"] = d
        closed = []
        for rec in pos_map.values():
            d_in, d_out = rec["in"], rec["out"]
            if d_in is None or d_out is None:
                continue
            if int(d_in.magic) != int(magic_number):
                continue
            if start_date and datetime.fromtimestamp(d_in.time) < start_date:
                continue
            closed.append((int(d_out.time), 1 if d_in.type == 0 else -1, float(d_out.profit + d_out.swap + d_out.commission)))
        closed.sort(key=lambda x: x[0])
        last_dir, streak, last_loss_ts = 0, 0, None
        for out_ts, d_dir, net in closed:
            if net <= 0.0:
                streak = (streak + 1) if last_dir == d_dir else 1
                last_dir = d_dir
                last_loss_ts = out_ts
            else:
                last_dir, streak, last_loss_ts = 0, 0, None
        if last_loss_ts is None:
            return 0, 0, 999
        bars_since = max(0, (int(current_bar_time) - int(last_loss_ts)) // 900)
        return last_dir, streak, bars_since
    except Exception:
        return 0, 0, 999


def manage_active_positions_pro(prob_up, prob_down, current_excel_path=None, current_model_name=None, start_date=None, active_magic=None, enable_timecut_48=False):
    """
    Manajemen Posisi PRO terisolasi berdasarkan active_magic.
    - Untuk model PRO V27/V28 (Magic 155701): pure server TP/SL tanpa time-cut.
    - Untuk model PRO-V29-LABA (Magic 155729): pure TP/SL + 48-bar (12h) kausal Time-Cut H_MAX=48.
    """
    global _last_pro_auto_sync_ts, _last_pro_active_pos_count
    target_magic = int(active_magic) if active_magic is not None else MAGIC_M15_PRO
    target_excel = current_excel_path or EXCEL_PRO_PATH
    target_label = current_model_name or "PRO 77F Master (Balanced Triple-Barrier)"
    now_ts = time.time()
    positions = mt5.positions_get(symbol=SYMBOL)
    my_positions = [p for p in (positions or []) if p.magic == target_magic]

    orders = mt5.orders_get(symbol=SYMBOL)
    my_orders = [o for o in (orders or []) if o.magic == target_magic]

    # Auto-sync jika posisi baru saja tertutup atau secara berkala
    if (len(my_positions) < _last_pro_active_pos_count) or (now_ts - _last_pro_auto_sync_ts >= 25):
        _last_pro_auto_sync_ts = now_ts
        try:
            sync_mt5_trades_to_excel(
                excel_path=target_excel,
                magic_number=target_magic,
                model_label=target_label,
                sheet_title="Trade_History_PRO",
                summary_sheet_title="Ringkasan_Statistik_PRO",
                start_date=start_date,
                silent=True
            )
        except Exception:
            pass
    _last_pro_active_pos_count = len(my_positions)

    if not my_positions:
        return 0, 0.0, len(my_orders)

    tick = mt5.symbol_info_tick(SYMBOL)
    if not tick:
        return len(my_positions), 0.0, len(my_orders)

    rates_check = mt5.copy_rates_from(SYMBOL, mt5.TIMEFRAME_M15, int(now_ts), 70) if enable_timecut_48 else None
    total_float = 0.0
    remaining_positions = 0
    for pos in my_positions:
        is_buy = (pos.type == mt5.ORDER_TYPE_BUY)
        cur_p = tick.bid if is_buy else tick.ask
        entry_p = pos.price_open
        profit_usd = (cur_p - entry_p) * pos.volume * 100.0 if is_buy else (entry_p - cur_p) * pos.volume * 100.0

        if enable_timecut_48 and rates_check is not None and len(rates_check) >= 2:
            entry_bar_time = (pos.time // 900) * 900
            closed_bars = rates_check[:-1]
            bars_elapsed = sum(1 for r in closed_bars if r['time'] > entry_bar_time)
            if bars_elapsed >= 48:
                close_type = mt5.ORDER_TYPE_SELL if is_buy else mt5.ORDER_TYPE_BUY
                close_px = tick.bid if is_buy else tick.ask
                close_req = {
                    "action": mt5.TRADE_ACTION_DEAL,
                    "symbol": SYMBOL,
                    "volume": pos.volume,
                    "type": close_type,
                    "position": pos.ticket,
                    "price": close_px,
                    "deviation": 30,
                    "magic": target_magic,
                    "comment": "PRO29_TIME_EXIT_48",
                    "type_time": mt5.ORDER_TIME_GTC,
                    "type_filling": get_best_filling_mode(),
                }
                res_close = mt5.order_send(close_req)
                if res_close and res_close.retcode == mt5.TRADE_RETCODE_DONE:
                    log_pro(f"⏰ [TIME-CUT PRO29] Ticket #{pos.ticket} ditutup pada bar ke-{bars_elapsed} (H=48) PnL ${profit_usd:+.2f}")
                    try:
                        sync_mt5_trades_to_excel(
                            excel_path=target_excel,
                            magic_number=target_magic,
                            model_label=target_label,
                            sheet_title="Trade_History_PRO",
                            summary_sheet_title="Ringkasan_Statistik_PRO",
                            start_date=start_date,
                            silent=True
                        )
                    except Exception:
                        pass
                    continue

        total_float += profit_usd
        remaining_positions += 1

    return remaining_positions, total_float, len(my_orders)


def cancel_stale_pending_orders_pro(active_magic=None):
    """Membatalkan pending limit order lama jika lilin baru terbentuk dan order belum terjemput."""
    try:
        target_magic = int(active_magic) if active_magic is not None else MAGIC_M15_PRO
        orders = mt5.orders_get(symbol=SYMBOL)
        if not orders:
            return 0
        cancelled = 0
        for o in orders:
            if o.magic == target_magic:
                req = {
                    "action": mt5.TRADE_ACTION_REMOVE,
                    "order": o.ticket
                }
                res = mt5.order_send(req)
                if res and res.retcode == mt5.TRADE_RETCODE_DONE:
                    ot_str = "BUY_LIMIT" if o.type == mt5.ORDER_TYPE_BUY_LIMIT else ("SELL_LIMIT" if o.type == mt5.ORDER_TYPE_SELL_LIMIT else f"ORDER_{o.type}")
                    log_pro(f"🧹 [CANCEL STALE LIMIT PRO] Pending order #{o.ticket} ({ot_str} @ ${o.price_open:.2f}) dibatalkan otomatis karena lilin M15 baru telah terbentuk.")
                    cancelled += 1
                else:
                    err = res.comment if res else mt5.last_error()
                    log_pro(f"⚠️ Gagal membatalkan pending order PRO #{o.ticket}: {err}")
        return cancelled
    except Exception as e:
        log_pro(f"⚠️ Error saat memeriksa pending order PRO: {e}")
        return 0


def execute_smart_pullback_order_pro(signal_type, closed_bar_close, atr_usd, reason_desc, current_excel_path=None, current_model_name=None, start_date=None, active_magic=None):
    """
    Eksekusi Protokol B: Smart Pullback Sniper Retest (REF-28B / Skenario 6 & 8)
    - Diskon Retrace: 0.35 * ATR M15 (kebal cambukan retest normal $7.80-$8.80)
    - Stop Loss Ketat: $6.50 dari titik harga retrace (total bantalan ~$10.00 dari puncak lilin)
    - Take Profit: +$8.50 dari titik retrace (R:R 1:1.31)
    - Jika harga pasar sudah berada di level diskon, langsung hajar Market Order.
    - Jika belum, pasang Pending Limit Order di level diskon.
    """
    target_magic = int(active_magic) if active_magic is not None else MAGIC_M15_PRO
    target_excel = current_excel_path or EXCEL_PRO_PATH
    target_label = current_model_name or "Model PRO V28 Ensemble 97F (Protokol REF-28B Smart Pullback Retest)"
    tick = mt5.symbol_info_tick(SYMBOL)
    if not tick:
        log_pro("Gagal mengambil harga pasar terkini dari terminal MT5!")
        return False

    is_buy = (signal_type == "BUY")
    safe_atr = float(atr_usd) if (atr_usd and atr_usd > 0.5) else 5.0
    retrace_usd = round(0.35 * safe_atr, 2)
    retrace_usd = max(1.50, min(retrace_usd, 8.00))

    # PARAMETER PILIHAN A AUDITOR-CERTIFIED (PULLBACK LIMIT RETEST):
    # SL Fixed $16.00, TP Fixed $20.00 dari harga limit order
    SL_USD_PB = 16.00
    TP_USD_PB = 20.00

    if is_buy:
        limit_price = round(closed_bar_close - retrace_usd, 2)
        sl_price = round(limit_price - SL_USD_PB, 2)
        tp_price = round(limit_price + TP_USD_PB, 2)
    else:
        limit_price = round(closed_bar_close + retrace_usd, 2)
        sl_price = round(limit_price + SL_USD_PB, 2)
        tp_price = round(limit_price - TP_USD_PB, 2)

    volume_to_use = LOT_SIZE
    cfg_file = os.path.join(BASE_DIR, "custom_trade_config.json")
    if os.path.exists(cfg_file):
        try:
            with open(cfg_file, 'r', encoding='utf-8') as f:
                c_data = json.load(f)
            pro_cfg = c_data.get('pro', {})
            if pro_cfg.get('enabled', False):
                volume_to_use = float(pro_cfg.get('volume', LOT_SIZE))
        except Exception:
            pass

    market_hit = False
    if is_buy and (tick.ask <= limit_price):
        market_hit = True
        exec_price = tick.ask
    elif (not is_buy) and (tick.bid >= limit_price):
        market_hit = True
        exec_price = tick.bid

    if market_hit:
        order_type = mt5.ORDER_TYPE_BUY if is_buy else mt5.ORDER_TYPE_SELL
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": SYMBOL,
            "volume": volume_to_use,
            "type": order_type,
            "price": exec_price,
            "sl": sl_price,
            "tp": tp_price,
            "deviation": 20,
            "magic": target_magic,
            "comment": f"PRO_{signal_type}_PB",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": get_best_filling_mode(),
        }
        log_pro(f"🎯 [SMART PULLBACK PRO - INSTANT HIT] Harga pasar sudah di level diskon (${exec_price:.2f})! Mengirim Market Order {signal_type} | SL: ${sl_price:.2f} (-${SL_USD_PB:.2f}) | TP: ${tp_price:.2f} (+${TP_USD_PB:.2f}) | {reason_desc}")
    else:
        order_type = mt5.ORDER_TYPE_BUY_LIMIT if is_buy else mt5.ORDER_TYPE_SELL_LIMIT
        request = {
            "action": mt5.TRADE_ACTION_PENDING,
            "symbol": SYMBOL,
            "volume": volume_to_use,
            "type": order_type,
            "price": limit_price,
            "sl": sl_price,
            "tp": tp_price,
            "deviation": 20,
            "magic": target_magic,
            "comment": f"PRO_{signal_type}_PB",
            "type_time": mt5.ORDER_TIME_GTC,
        }
        log_pro(f"🎯 [SMART PULLBACK RETEST PRO] Memasang {signal_type} LIMIT @ ${limit_price:.2f} (Diskon ${retrace_usd:.2f} = 0.35x ATR) | SL: ${sl_price:.2f} (-${SL_USD_PB:.2f}) | TP: ${tp_price:.2f} (+${TP_USD_PB:.2f}, R:R 1:1.25) | {reason_desc}")

    result = mt5.order_send(request)
    if result and result.retcode == mt5.TRADE_RETCODE_DONE:
        tag = "DEAL" if market_hit else "PENDING LIMIT"
        log_pro(f"[OK] ORDER {signal_type} PRO {tag} BERHASIL DIPASANG! Ticket: #{result.order}")
        try:
            sync_mt5_trades_to_excel(
                excel_path=target_excel,
                magic_number=target_magic,
                model_label=target_label,
                sheet_title="Trade_History_PRO",
                summary_sheet_title="Ringkasan_Statistik_PRO",
                start_date=start_date
            )
        except Exception as e:
            log_pro(f"Error sync Excel PRO: {e}")
        return True
    else:
        err = result.comment if result else mt5.last_error()
        log_pro(f"[ERROR] ORDER PRO GAGAL: {err} (Retcode: {getattr(result, 'retcode', 'None')})")
        return False


def execute_market_order_pro(signal_type, tp_points, sl_points, reason_desc, current_excel_path=None, current_model_name=None, start_date=None, active_magic=None, order_comment=None):
    target_magic = int(active_magic) if active_magic is not None else MAGIC_M15_PRO
    target_excel = current_excel_path or EXCEL_PRO_PATH
    target_label = current_model_name or "PRO 77F Master (Balanced Triple-Barrier)"
    tick = mt5.symbol_info_tick(SYMBOL)
    if not tick:
        log_pro("Gagal mengambil harga pasar terkini!")
        return False

    is_buy = (signal_type == "BUY")
    price = tick.ask if is_buy else tick.bid
    order_type = mt5.ORDER_TYPE_BUY if is_buy else mt5.ORDER_TYPE_SELL

    # Cek Konfigurasi Custom Trade PRO (Auto vs Manual Target)
    volume_to_use = LOT_SIZE
    cfg_file = os.path.join(BASE_DIR, "custom_trade_config.json")
    if os.path.exists(cfg_file):
        try:
            with open(cfg_file, 'r', encoding='utf-8') as f:
                c_data = json.load(f)
            pro_cfg = c_data.get('pro', {})
            if pro_cfg.get('enabled', False):
                volume_to_use = float(pro_cfg.get('volume', LOT_SIZE))
                mode = pro_cfg.get('mode', 'auto')
                if mode == 'custom':
                    tp_points = int(float(pro_cfg.get('tp_usd', 8.5)) * 10)
                    sl_points = int(float(pro_cfg.get('sl_usd', 6.5)) * 10)
                    log_pro(f"⚙️ [CUSTOM TRADE PRO AKTIF] Vol: {volume_to_use} Lot | TP: +${tp_points/10:.2f} | SL: -${sl_points/10:.2f}")
                else:
                    if not tp_points or tp_points <= 0:
                        tp_points = 85
                    if not sl_points or sl_points <= 0:
                        sl_points = 65
                    log_pro(f"⚡ [CUSTOM TRADE PRO AUTO] Vol: {volume_to_use} Lot | TP: +${tp_points/10:.2f} | SL: -${sl_points/10:.2f}")
        except Exception as e:
            log_pro(f"⚠️ Gagal membaca custom_trade_config.json: {e}")

    point = 0.1  # XAUUSD 1 pt = $0.10
    sl_price = round(price - (sl_points * point) if is_buy else price + (sl_points * point), 2)
    tp_price = round(price + (tp_points * point) if is_buy else price - (tp_points * point), 2)

    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": SYMBOL,
        "volume": volume_to_use,
        "type": order_type,
        "price": price,
        "sl": sl_price,
        "tp": tp_price,
        "deviation": 20,
        "magic": target_magic,
        "comment": order_comment or f"PRO_{signal_type}",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": get_best_filling_mode(),
    }

    log_pro(f"🚀 MENGIRIM ORDER PRO {signal_type} @ ${price:.2f} | SL: ${sl_price:.2f} (-${sl_points/10:.2f}) | TP: ${tp_price:.2f} (+${tp_points/10:.2f}) | Magic: {target_magic} | {reason_desc}")
    result = mt5.order_send(request)

    if result and result.retcode == mt5.TRADE_RETCODE_DONE:
        log_pro(f"[OK] ORDER {signal_type} PRO BERHASIL DIEKSEKUSI! Ticket: #{result.order}")
        try:
            sync_mt5_trades_to_excel(
                excel_path=target_excel,
                magic_number=target_magic,
                model_label=target_label,
                sheet_title="Trade_History_PRO",
                summary_sheet_title="Ringkasan_Statistik_PRO",
                start_date=start_date
            )
        except Exception as e:
            log_pro(f"Error sync Excel PRO: {e}")
        return True
    else:
        err = result.comment if result else mt5.last_error()
        log_pro(f"[ERROR] ORDER PRO GAGAL: {err}")
        return False


def run_m15_pro_loop():
    if not acquire_single_instance_lock():
        log_pro("⚠️ Bot M15 PRO sudah aktif berjalan di latar belakang (port 48903 terkunci). Proses ini keluar otomatis.")
        sys.exit(0)

    active_cfg = get_active_pro_config()
    current_model_id = active_cfg["model_id"]
    current_excel_path = active_cfg["excel_path"]
    current_model_name = active_cfg["model_name"]
    current_start_date = active_cfg.get("start_date")
    current_model_path = active_cfg["model_path"]
    current_magic = active_cfg.get("magic", MAGIC_M15_PRO)
    conf_entry = active_cfg.get("threshold_entry", CONF_ENTRY_MIN)
    conf_sniper = active_cfg.get("threshold_sniper", CONF_SNIPER_MIN)

    log_pro("="*80)
    log_pro("🏆 BOT M15 PRO AKTIF — DYNAMIC HOT-RELOADABLE MODEL ENGINE")
    log_pro(f"Model Awal: {current_model_name} (ID: {current_model_id})")
    log_pro(f"Bobot Model: {os.path.basename(current_model_path)} | Excel: {os.path.basename(current_excel_path)}")
    log_pro(f"Akun Khusus MT5 PRO: Magic {current_magic} | Port Lock: 48903")
    log_pro("="*80)

    if not connect_mt5_pro():
        log_pro("Menunggu 5 detik sebelum coba koneksi ulang...")
        time.sleep(5)
        return

    model = load_pro_model(current_model_path)
    last_eval_time = None
    _last_hot_check_ts = 0

    while True:
        try:
            # Hot-Reload Checker: Cek active_model_state.json setiap 2 detik
            now_check_ts = time.time()
            if now_check_ts - _last_hot_check_ts >= 2:
                _last_hot_check_ts = now_check_ts
                latest_cfg = get_active_pro_config()
                if latest_cfg["model_id"] != current_model_id:
                    log_pro(f"🔄 [HOT-RELOAD TERDETEKSI] Beralih dari {current_model_id} ke {latest_cfg['model_id']}!")
                    if latest_cfg.get("is_off") or latest_cfg["model_id"] in ["OFF", "NONE"]:
                        current_model_id = "OFF"
                        current_model_name = "NONAKTIF (OFF)"
                        log_pro("⏸️ [MESIN PRO DINONAKTIFKAN (OFF)] Bot dalam kondisi standby & tidak mengeksekusi order.")
                    else:
                        try:
                            new_m, _ = load_universal_lgbm_model(latest_cfg["model_path"]) if latest_cfg["model_path"] else (None, None)
                            model = new_m
                            current_model_id = latest_cfg["model_id"]
                            current_excel_path = latest_cfg["excel_path"]
                            current_model_name = latest_cfg["model_name"]
                            current_start_date = latest_cfg.get("start_date")
                            current_model_path = latest_cfg["model_path"]
                            current_magic = latest_cfg.get("magic", MAGIC_M15_PRO)
                            conf_entry = latest_cfg.get("threshold_entry", CONF_ENTRY_MIN)
                            conf_sniper = latest_cfg.get("threshold_sniper", CONF_SNIPER_MIN)
                            log_pro(f"[OK] [HOT-RELOAD BERHASIL] Bobot model baru dimuat ke memori bot: {os.path.basename(current_model_path)} | Target Excel: {os.path.basename(current_excel_path)} | Magic: {current_magic}")
                        except Exception as err:
                            log_pro(f"[ERROR] [HOT-RELOAD GAGAL] Tidak dapat memuat model baru: {err}")

            if current_model_id in ["OFF", "NONE"]:
                time.sleep(2)
                continue

            if mt5.terminal_info() is None:
                log_pro("Koneksi MT5 terputus, mencoba menyambungkan kembali...")
                connect_mt5_pro()
                time.sleep(2)
                continue

            rates_m15 = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_M15, 0, 1200)
            if rates_m15 is None or len(rates_m15) < 500:
                time.sleep(2)
                continue

            last_bar = rates_m15[-1]
            current_bar_time = last_bar['time']
            cur_price = last_bar['close']

            # STARTUP GUARD: Pastikan bot tidak langsung mengeksekusi order di tengah lilin yang sedang berjalan saat baru dinyalakan
            if last_eval_time is None:
                last_eval_time = current_bar_time
                log_pro(f"[GUARD] [STARTUP GUARD] Sinkronisasi bar M15 ({datetime.fromtimestamp(current_bar_time).strftime('%H:%M:%S')}). Bot standby menunggu lilin M15 berikutnya tertutup sempurna...")
                time.sleep(2)
                continue

            now_ts = int(time.time())
            seconds_in_bar = now_ts % 900
            seconds_left = 900 - seconds_in_bar
            mins_left = seconds_left // 60
            secs_left = seconds_left % 60

            # Ekstrak Fitur Kausal Murni (Sinkron Pelatihan 1200/1000/800/1200 bar)
            rates_h1 = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_H1, 0, 1000)
            rates_h4 = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_H4, 0, 800)
            rates_d1 = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_D1, 0, 100)
            try: rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 1200)
            except Exception: rates_dxy = None
            try: rates_dxy_h1 = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_H1, 0, 600)
            except Exception: rates_dxy_h1 = None
            try: rates_dxy_h4 = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_H4, 0, 300)
            except Exception: rates_dxy_h4 = None

            df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
            df_1 = pd.DataFrame(rates_h1) if rates_h1 is not None else None
            if df_1 is not None: df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
            df_4 = pd.DataFrame(rates_h4) if rates_h4 is not None else None
            if df_4 is not None: df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
            df_d = pd.DataFrame(rates_d1) if rates_d1 is not None else None
            if df_d is not None: df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
            df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
            if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)
            df_xh1 = pd.DataFrame(rates_dxy_h1) if rates_dxy_h1 is not None else None
            if df_xh1 is not None: df_xh1['time'] = pd.to_datetime(df_xh1['time'], unit='s'); df_xh1.set_index('time', inplace=True)
            df_xh4 = pd.DataFrame(rates_dxy_h4) if rates_dxy_h4 is not None else None
            if df_xh4 is not None: df_xh4['time'] = pd.to_datetime(df_xh4['time'], unit='s'); df_xh4.set_index('time', inplace=True)

            is_v31_pro = (current_model_id == "PRO-V31-67F") or isinstance(model, r31.ProV31DualBinaryBundle)
            is_v30_pro = (not is_v31_pro) and ((current_model_id == "PRO-V30-117F") or isinstance(model, r30.ProV30OrBundle))
            is_v29_pro = (not is_v31_pro) and (not is_v30_pro) and ((current_model_id == "PRO-V29-LABA") or isinstance(model, r29.ProV29LabaBundle))
            is_v27_pro = (not is_v31_pro) and (not is_v30_pro) and (not is_v29_pro) and (current_model_id == "PRO-V27")
            is_v28_bundle = (not is_v31_pro) and (not is_v30_pro) and (not is_v29_pro) and ((current_model_id in ["PRO-V28", "PRO-V27"]) or isinstance(model, r26.SingleStageScaleInvBundle))
            is_v26_bundle = (not is_v31_pro) and (not is_v30_pro) and (not is_v29_pro) and ((current_model_id == "PRO-V26") or isinstance(model, r26.DualStageDynRRBundle))
            if is_v31_pro or is_v30_pro or is_v29_pro or is_v28_bundle or is_v26_bundle:
                df_x_al = (
                    pd.merge_asof(
                        pd.DataFrame({"time": df_m.index}).sort_values("time"),
                        df_x.rename_axis("dt").reset_index().sort_values("dt"),
                        left_on="time", right_on="dt", direction="backward"
                    ).set_index("time")[["open", "high", "low", "close", "tick_volume"]]
                    if df_x is not None else None
                )
                if is_v31_pro:
                    df_feats, feats_to_use, _, _, _ = r31.extract_ref31_67_features(
                        df_m, df_h1=df_1, df_h4=df_4, df_dxy=df_x_al, df_dxy_h1=df_xh1, df_dxy_h4=df_xh4
                    )
                    cd_dir, cd_streak, cd_bars = get_pro29_cooldown_state(current_magic, current_start_date, current_bar_time)
                    dec_closed = model.decide_trade(df_feats, row_idx=-2, last_loss_dir=cd_dir, streak_losses=cd_streak, bars_since_last_loss=cd_bars)
                    dec_live   = model.decide_trade(df_feats, row_idx=-1, last_loss_dir=cd_dir, streak_losses=cd_streak, bars_since_last_loss=cd_bars)
                elif is_v30_pro:
                    df_feats, feats_to_use, _, _, _ = r30.extract_ref30_117_features(
                        df_m, df_h1=df_1, df_h4=df_4, df_dxy=df_x_al, df_dxy_h1=df_xh1, df_dxy_h4=df_xh4
                    )
                    cd_dir, cd_streak, cd_bars = get_pro29_cooldown_state(current_magic, current_start_date, current_bar_time)
                    dec_closed = model.decide_trade(df_feats, row_idx=-2, last_loss_dir=cd_dir, streak_losses=cd_streak, bars_since_last_loss=cd_bars)
                    dec_live   = model.decide_trade(df_feats, row_idx=-1, last_loss_dir=cd_dir, streak_losses=cd_streak, bars_since_last_loss=cd_bars)
                elif is_v29_pro:
                    df_feats, feats_to_use, _, _, _ = r29.extract_ref29_113_features(
                        df_m, df_h1=df_1, df_h4=df_4, df_dxy=df_x_al, df_dxy_h1=df_xh1, df_dxy_h4=df_xh4
                    )
                    cd_dir, cd_streak, cd_bars = get_pro29_cooldown_state(current_magic, current_start_date, current_bar_time)
                    dec_closed = model.decide_trade(df_feats, row_idx=-2, last_loss_dir=cd_dir, streak_losses=cd_streak, bars_since_last_loss=cd_bars)
                    dec_live   = model.decide_trade(df_feats, row_idx=-1, last_loss_dir=cd_dir, streak_losses=cd_streak, bars_since_last_loss=cd_bars)
                elif is_v28_bundle:
                    df_feats, feats_to_use, _, _, _ = r26.extract_ref27_ref28_features(
                        df_m, df_h1=df_1, df_h4=df_4, df_dxy=df_x_al, df_dxy_h1=df_xh1, df_dxy_h4=df_xh4
                    )
                    if is_v27_pro:
                        # KONFIGURASI PRO-V27 SINGLE LGBM MAX CUAN (> SKRIPSI):
                        # Dynamic Zone-SL R:R 1:2.2, Margin 0.07, GK 0.00 (PnL +$2,428.05, PF 3.05, DD $58.44)
                        model.margin_thr = 0.07
                        model.gk_min = 0.00
                        model.rr = 2.2
                    else:
                        # Setel Parameter Pilihan A Terverifikasi Auditor (Margin 0.05, GK 0.70)
                        model.margin_thr = 0.05
                        model.gk_min = 0.70
                    dec_closed = model.decide_trade(df_feats, row_idx=-2)
                    dec_live   = model.decide_trade(df_feats, row_idx=-1)
                else:
                    df_feats, feats_to_use, _, _, _ = r26.extract_ref25_ref26_features(df_m, df_h1=df_1, df_h4=df_4, df_dxy=df_x_al)
                    dec_closed = model.decide_trade(df_feats, row_idx=-2)
                    dec_live   = model.decide_trade(df_feats, row_idx=-1)
                p_noise_closed   = round(dec_closed["noise_pct"], 1)
                prob_up_closed   = round(dec_closed["buy_pct"], 1)
                prob_down_closed = round(dec_closed["sell_pct"], 1)
                p_noise_live     = round(dec_live["noise_pct"], 1)
                prob_up_live     = round(dec_live["buy_pct"], 1)
                prob_down_live   = round(dec_live["sell_pct"], 1)
            else:
                if current_model_id in ["PRO-79F-V23", "PRO-79F-QUANT"] or "V23" in current_model_id:
                    df_feats = rmp.extract_real_macro_features(df_m, df_1, df_4, df_x, df_d)
                    feats_to_use = getattr(rmp, 'FEATS_REF_23', rmp.FEATS_PRO_79)
                elif current_model_id in ["PRO-79F-V21", "PRO-79F-SLANTED"] or "79F" in current_model_id or "V21" in current_model_id:
                    df_feats = rmp.extract_real_macro_features(df_m, df_1, df_4, df_x, df_d)
                    feats_to_use = rmp.FEATS_PRO_79
                elif current_model_id in ["PRO-73F-V20", "PRO-73F-REALMACRO"] or "V18" in current_model_id:
                    df_feats = rmp.extract_real_macro_features(df_m, df_1, df_4, df_x, df_d)
                    feats_to_use = rmp.FEATS_PRO_73
                elif current_model_id == "PRO-73F-CHAMPION" or "73F" in current_model_id:
                    df_feats = extract_73_pro_features(df_m, df_1, df_4, df_x, df_d)
                    feats_to_use = PRO_73_FEATS
                elif current_model_id == "PRO-54F-CAUSAL-CLEAN":
                    df_feats = extract_54_causal_clean_features(df_m, df_1, df_4, df_x, df_d)
                    feats_to_use = CLEAN_CAUSAL_FEATS
                else:
                    df_feats = extract_65_features(df_m, df_1, df_4, df_x, df_d)
                    feats_to_use = FEATURES_65
                vector_closed = df_feats[feats_to_use].iloc[-2:-1].copy()
                vector_live   = df_feats[feats_to_use].iloc[-1:].copy()

                probs_closed = model.predict_proba(vector_closed)[0]
                if len(probs_closed) == 3:
                    p_noise_closed   = round(float(probs_closed[0]) * 100, 1)
                    prob_up_closed   = round(float(probs_closed[1]) * 100, 1)
                    prob_down_closed = round(float(probs_closed[2]) * 100, 1)
                else:
                    p_noise_closed   = 0.0
                    prob_up_closed   = round(float(probs_closed[1]) * 100, 1)
                    prob_down_closed = round(float(probs_closed[0]) * 100, 1)

                probs_live = model.predict_proba(vector_live)[0]
                if len(probs_live) == 3:
                    p_noise_live   = round(float(probs_live[0]) * 100, 1)
                    prob_up_live   = round(float(probs_live[1]) * 100, 1)
                    prob_down_live = round(float(probs_live[2]) * 100, 1)
                else:
                    p_noise_live   = 0.0
                    prob_up_live   = round(float(probs_live[1]) * 100, 1)
                    prob_down_live = round(float(probs_live[0]) * 100, 1)

            # Informasi Pola Geometris Lilin Tertutup
            pat_pos_closed = float(df_feats['Slanted_Channel_Pos'].iloc[-2]) if 'Slanted_Channel_Pos' in df_feats.columns else 0.5
            lw_closed      = float(df_feats['Lower_Wick_Ratio'].iloc[-2])
            uw_closed      = float(df_feats['Upper_Wick_Ratio'].iloc[-2])
            is_rw_closed   = int(df_feats['Is_Rising_Wedge'].iloc[-2]) if 'Is_Rising_Wedge' in df_feats.columns else 0
            is_fw_closed   = int(df_feats['Is_Falling_Wedge'].iloc[-2]) if 'Is_Falling_Wedge' in df_feats.columns else 0
            is_uc_closed   = int(df_feats['Is_Ascending_Channel'].iloc[-2]) if 'Is_Ascending_Channel' in df_feats.columns else 0
            is_dc_closed   = int(df_feats['Is_Descending_Channel'].iloc[-2]) if 'Is_Descending_Channel' in df_feats.columns else 0
            
            p_desc_closed = "Kanal Netral/Range"
            if is_rw_closed: p_desc_closed = "Baji Naik (Rising Wedge)"
            elif is_fw_closed: p_desc_closed = "Baji Turun (Falling Wedge)"
            elif is_uc_closed: p_desc_closed = "Kanal Miring Naik (Ascending Channel)"
            elif is_dc_closed: p_desc_closed = "Kanal Miring Turun (Descending Channel)"

            # Kelola Posisi Aktif PRO
            holding_trades, floating_pnl, pending_orders_count = manage_active_positions_pro(
                prob_up_live, prob_down_live,
                current_excel_path=current_excel_path,
                current_model_name=current_model_name,
                start_date=current_start_date,
                active_magic=current_magic,
                enable_timecut_48=(is_v31_pro or is_v30_pro or is_v29_pro)
            )

            # Logika AI Adaptive Selective Prediction Berdasarkan Triple-Barrier 3-Class & Geometri Struktural
            signal_candidate = "STANDBY"
            status_str = f"STANDBY (Noise: {p_noise_closed:.1f}% | Buy: {prob_up_closed:.1f}% | Sell: {prob_down_closed:.1f}%)"
            tp_pts = TP_NORMAL_POINTS
            sl_pts = SL_POINTS_FIXED

            m15_sup = round(float(df_feats['Swing_Low_20'].iloc[-2]), 2)
            m15_res = round(float(df_feats['Swing_High_20'].iloc[-2]), 2)
            adx_val = round(float(df_feats['ADX_14'].iloc[-2]), 1)
            h1_trend_str = "BULLISH" if df_feats['Trend_H1_Bull'].iloc[-2] > 0 else "BEARISH"
            closed_bar_close = round(float(df_feats['close'].iloc[-2]), 2)

            # Session Rollover Protection (Hanya jam 00:00 MT5 / 04:00-05:00 WIB saat spread Exness melebar)
            cur_dt = df_feats.index[-2]
            cur_hr = cur_dt.hour
            pen_extra = 5.0 if cur_hr in [21, 22] else 0.0  # Jam 21-22 UTC (rollover 04-05 WIB)
            eff_th = conf_entry + pen_extra

            target_tp = 8.50
            target_sl = 6.50
            rrr = target_tp / target_sl

            if is_v31_pro or is_v30_pro or is_v29_pro:
                signal_candidate = dec_closed["signal"]
                status_str = dec_closed["reason"]
                tp_pts = max(25, int(round(dec_closed["tp_usd"] * 10)))
                sl_pts = max(100, int(round(dec_closed["sl_usd"] * 10)))
            elif is_v27_pro:
                signal_candidate = dec_closed["signal"]
                status_str = dec_closed["reason"]
                tp_pts = max(25, int(round(dec_closed["tp_usd"] * 10)))
                sl_pts = max(25, int(round(dec_closed["sl_usd"] * 10)))
            elif is_v28_bundle:
                signal_candidate = dec_closed["signal"]
                status_str = dec_closed["reason"]
                tp_pts = 200  # Pilihan A: Fixed TP $20.00 (200 pips)
                sl_pts = 160  # Pilihan A: Fixed SL $16.00 (160 pips)
            elif is_v26_bundle:
                signal_candidate = dec_closed["signal"]
                status_str = dec_closed["reason"]
                tp_pts = max(25, int(round(dec_closed["tp_usd"] * 10)))
                sl_pts = max(25, int(round(dec_closed["sl_usd"] * 10)))
                if signal_candidate in ["BUY", "SELL"] and cur_hr in [21, 22] and dec_closed["best_ev"] < 1.20:
                    signal_candidate = "STANDBY"
                    status_str = f"ROLLOVER GUARD PRO (EV=${dec_closed['best_ev']:+.2f} < +$1.20)"
            elif prob_up_closed >= eff_th and prob_up_closed > prob_down_closed and prob_up_closed > p_noise_closed:
                signal_candidate = "BUY"
                tp_pts = 85
                sl_pts = 65
                status_str = f"[BUY] PRO CHAMPION BUY: Prob {prob_up_closed:.1f}% (Th: {eff_th:.1f}%) | TP +$8.50 | SL -$6.50 (RRR 1:1.31)"

            elif prob_down_closed >= eff_th and prob_down_closed > prob_up_closed and prob_down_closed > p_noise_closed:
                signal_candidate = "SELL"
                tp_pts = 85
                sl_pts = 65
                status_str = f"[SELL] PRO CHAMPION SELL: Prob {prob_down_closed:.1f}% (Th: {eff_th:.1f}%) | TP +$8.50 | SL -$6.50 (RRR 1:1.31)"

            # Eksekusi jika candle baru terkonfirmasi (Smart Pullback Retest REF-28B)
            if last_eval_time != current_bar_time:
                last_eval_time = current_bar_time
                closed_bar_close = round(float(df_feats['close'].iloc[-2]), 2)
                log_pro(f"Lilin M15 Tertutup: Close ${closed_bar_close:.2f} | AI 3-Class -> Buy: {prob_up_closed:.1f}%, Sell: {prob_down_closed:.1f}%, Noise: {p_noise_closed:.1f}% | Pola: {p_desc_closed} | {status_str}")

                # Batalkan pending order limit lilin sebelumnya jika tidak terjemput
                cancel_stale_pending_orders_pro(active_magic=current_magic)

                # Ambil nilai ATR lilin tertutup dalam USD
                atr_usd = 5.0
                if "ATR_Pct" in df_feats.columns:
                    atr_usd = float(df_feats['ATR_Pct'].iloc[-2]) * closed_bar_close
                elif "ATR_14" in df_feats.columns:
                    atr_usd = float(df_feats['ATR_14'].iloc[-2])

                if signal_candidate in ["BUY", "SELL"]:
                    if holding_trades == 0:
                        if is_v31_pro or is_v30_pro or is_v29_pro or is_v27_pro:
                            execute_market_order_pro(
                                signal_type=signal_candidate,
                                tp_points=tp_pts,
                                sl_points=sl_pts,
                                reason_desc=status_str,
                                current_excel_path=current_excel_path,
                                current_model_name=current_model_name,
                                start_date=current_start_date,
                                active_magic=current_magic,
                                order_comment=(f"PRO31_{signal_candidate}" if is_v31_pro else (f"PRO30_{signal_candidate}" if is_v30_pro else (f"PRO29_{signal_candidate}" if is_v29_pro else f"PRO_{signal_candidate}")))
                            )
                        else:
                            execute_smart_pullback_order_pro(
                                signal_candidate, closed_bar_close, atr_usd, status_str,
                                current_excel_path=current_excel_path,
                                current_model_name=current_model_name,
                                start_date=current_start_date,
                                active_magic=current_magic
                            )
                    else:
                        log_pro(f"Posisi {signal_candidate} ditahan karena ada {holding_trades} trade PRO yang sedang berjalan.")

            # Status makro untuk telemetri dashboard
            news_status_desc = "NORMAL"
            if macro_news:
                try:
                    f_active, f_desc, _ = macro_news.check_news_guard(window_before_min=30, window_after_min=30)
                    if f_active:
                        news_status_desc = f_desc
                except Exception:
                    pass

            active_head_label = (
                "PRO V31-67F (Pure LightGBM Dual Binary Core-67F)" if is_v31_pro
                else ("PRO V30-117F (Pure LightGBM Binary 117F + OR_LdnNY)" if is_v30_pro
                else ("PRO V29-LABA (Pure LightGBM Binary 113F)" if is_v29_pro
                else ("PRO V27 (Single LightGBM 97F)" if is_v27_pro
                else ("PRO V28 (60% LGBM + 40% XGB)" if is_v28_bundle
                else ("PRO V26 (LGBM+XGB+MLP)" if is_v26_bundle
                else ("PRO 79F QUANT-TRADER" if "V23" in current_model_id else ("PRO 79F SLANTED-RAY" if "V21" in current_model_id else "PRO 73F MULTI-ZONE")))))))
            )
            # Tulis Telemetri Real-Time ke Dashboard PRO
            telemetry_data = {
                "timeframe": f"M15 PRO ({len(feats_to_use)}F Hybrid)",
                "engine_version": current_model_name,
                "active_model_id": current_model_id,
                "magic": current_magic,
                "model_file": os.path.basename(current_model_path),
                "excel_target": os.path.basename(current_excel_path),
                "is_real_new_model": False,
                "features_count": len(feats_to_use),
                "active_head": active_head_label,
                "regime_name": "DUAL BINARY LGBM 67F (REF-31 B1_RR1.50 CD6)" if is_v31_pro else ("BINARY LGBM 117F (B1_RR1.50 DynRR CD6 + OR)" if is_v30_pro else ("BINARY LGBM 113F (B1_RR1.50 DynRR CD6)" if is_v29_pro else ("1-STAGE SCALE-INV (R:R 1:2.0)" if is_v28_bundle else "TRIPLE-BARRIER BALANCED"))),
                "prob_buy": prob_up_live,
                "prob_sell": prob_down_live,
                "prob_noise": p_noise_live,
                "prob_buy_closed": prob_up_closed,
                "prob_sell_closed": prob_down_closed,
                "prob_noise_closed": p_noise_closed,
                "chart_pattern": p_desc_closed,
                "slanted_pos": round(pat_pos_closed, 2),
                "adx": adx_val,
                "h1_trend": h1_trend_str,
                "mins_left": mins_left,
                "secs_left": secs_left,
                "seconds_left": seconds_left,
                "status_str": status_str,
                "stoch_k": round(float(df_feats['RSI_14'].iloc[-1]), 1),
                "ask_p": round(cur_price + 0.15, 2),
                "bid_p": round(cur_price, 2),
                "m15_sup": m15_sup,
                "m15_res": m15_res,
                "holding_trades": holding_trades,
                "floating_pnl": round(floating_pnl, 2),
                "news_guard": news_status_desc,
                "is_pro": True,
                "timestamp": time.time()
            }
            write_telemetry_pro(telemetry_data)

            time.sleep(1)

        except Exception as e:
            log_pro(f"Error loop PRO: {e}")
            time.sleep(2)

if __name__ == "__main__":
    run_m15_pro_loop()
