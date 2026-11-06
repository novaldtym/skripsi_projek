"""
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
MODEL_PATH      = os.path.join(BASE_DIR, "model_m15_pro_79f_slanted_v21.npz")
META_PATH       = os.path.join(BASE_DIR, "model_m15_pro_77_features_meta.pkl")

# Path MT5
MT5_FALLBACK = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
ACTIVE_MT5_PATH = MT5_FALLBACK

SYMBOL = "XAUUSD"
MAGIC_M15_PRO = 155701
LOT_SIZE = 0.01
peak_profits_pro = {}
_last_pro_auto_sync_ts = 0
_last_pro_active_pos_count = 0

# PARAMETER MODEL V5.4 MASTER RESMI:
SL_POINTS_FIXED  = 50.0   # Stop Loss Ketat $5.00
TP_NORMAL_POINTS = 95.0   # Take Profit Normal $9.50 (RRR 1:1.90)
TP_SNIPER_POINTS = 125.0  # Take Profit Sniper $12.50 (RRR 1:2.50)

CONF_ENTRY_MIN  = 50.0    # Ambang batas eksekusi (50.0% Mayoritas Absolut 3-Class)
CONF_SNIPER_MIN = 60.0    # Ambang batas target sniper (60.0%)

# Parameter Trailing & Multi-Tier Exit PRO
ENABLE_STEPPED_LOCK = False
TIER1_TRIGGER_USD = 2.50
TIER1_LOCK_USD    = 0.40
TIER2_TRIGGER_USD = 4.00
TIER2_LOCK_USD    = 2.00
TIER3_TRIGGER_USD = 6.00
TIER3_LOCK_USD    = 4.00
TIER4_TRIGGER_USD = 10.00
TIER4_TRAILING_BUFFER = 2.50
ENABLE_HYBRID_SMART_EXIT = True
ENABLE_75M_HORIZON_CLOSE = True
ENABLE_AI_CUTLOSS        = True
AI_CUTLOSS_REV_PROB      = 65.0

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

def log_pro(msg):
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S WIB")
    formatted = f"[{now_str}] [PRO 77F MASTER] {msg}"
    print(formatted, flush=True)

def get_active_pro_config():
    """Membaca konfigurasi model PRO aktif secara dinamis dari active_model_state.json & models_registry_full.json (Hot-Reloadable)."""
    state_file = os.path.join(BASE_DIR, "active_model_state.json")
    active_id = "PRO-79F-V21"
    if os.path.exists(state_file):
        try:
            with open(state_file, "r", encoding="utf-8") as f:
                s = json.load(f)
            active_id = s.get("active_pro_model_id", "PRO-79F-V21")
        except Exception:
            pass
            
    default_cfg = {
        "model_id": active_id,
        "model_name": "Model PRO 79F In-Model Slanted Ray & Breaker Retest (Ref 21)",
        "model_path": os.path.join(BASE_DIR, "model_m15_pro_79f_slanted_v21.npz"),
        "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_79F_V21.xlsx"),
        "sheet_title": "Trade_History_PRO",
        "summary_sheet_title": "Ringkasan_Statistik_PRO",
        "start_date": datetime(2026, 11, 5, 23, 20, 0),
        "threshold_entry": 50.0,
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
                    if m.get("model_path"):
                        default_cfg["model_path"] = os.path.join(BASE_DIR, m["model_path"])
                    elif m.get("model_file"):
                        default_cfg["model_path"] = os.path.join(BASE_DIR, m["model_file"])
                    if m.get("excel_path"):
                        default_cfg["excel_path"] = os.path.join(BASE_DIR, m["excel_path"])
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

def close_position_market_pro(pos, reason="Market Close"):
    tick = mt5.symbol_info_tick(SYMBOL)
    if not tick: return False
    is_buy = (pos.type == mt5.ORDER_TYPE_BUY)
    price = tick.bid if is_buy else tick.ask
    order_type = mt5.ORDER_TYPE_SELL if is_buy else mt5.ORDER_TYPE_BUY

    req = {
        "action": mt5.TRADE_ACTION_DEAL,
        "position": pos.ticket,
        "symbol": SYMBOL,
        "volume": pos.volume,
        "type": order_type,
        "price": price,
        "deviation": 20,
        "magic": pos.magic,
        "comment": f"Close_{reason[:20]}",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": get_best_filling_mode(),
    }
    res = mt5.order_send(req)
    if res and res.retcode == mt5.TRADE_RETCODE_DONE:
        log_pro(f"🎯 POSISI PRO #{pos.ticket} DITUTUP: {reason} | Harga: ${price:.2f}")
        return True
    return False

_last_pro_auto_sync_ts = 0
_last_pro_active_pos_count = 0

def manage_active_positions_pro(prob_up, prob_down, current_excel_path=None, current_model_name=None, start_date=None):
    """Manajemen Exit Real-Time: BEP Lock (+ $0.50), Tier 2 (+ $3.50), Trailing, & Horizon Close"""
    global peak_profits_pro, _last_pro_auto_sync_ts, _last_pro_active_pos_count
    target_excel = current_excel_path or EXCEL_PRO_PATH
    target_label = current_model_name or "PRO 77F Master (Balanced Triple-Barrier)"
    now_ts = time.time()
    positions = mt5.positions_get(symbol=SYMBOL)
    my_positions = [p for p in (positions or []) if p.magic == MAGIC_M15_PRO]

    # Auto-sync jika posisi baru saja tertutup atau secara berkala
    if (len(my_positions) < _last_pro_active_pos_count) or (now_ts - _last_pro_auto_sync_ts >= 25):
        _last_pro_auto_sync_ts = now_ts
        try:
            sync_mt5_trades_to_excel(
                excel_path=target_excel,
                magic_number=MAGIC_M15_PRO,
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
        peak_profits_pro.clear()
        return 0, 0.0

    tick = mt5.symbol_info_tick(SYMBOL)
    if not tick:
        return len(my_positions), 0.0

    total_float = 0.0
    now_ts = time.time()

    for pos in my_positions:
        is_buy = (pos.type == mt5.ORDER_TYPE_BUY)
        cur_p = tick.bid if is_buy else tick.ask
        entry_p = pos.price_open
        sl = pos.sl

        profit_usd = (cur_p - entry_p) * pos.volume * 100.0 if is_buy else (entry_p - cur_p) * pos.volume * 100.0
        total_float += profit_usd

        # Update peak profit
        if pos.ticket not in peak_profits_pro:
            peak_profits_pro[pos.ticket] = profit_usd
        else:
            if profit_usd > peak_profits_pro[pos.ticket]:
                peak_profits_pro[pos.ticket] = profit_usd

        cur_peak = peak_profits_pro[pos.ticket]
        age_min = (now_ts - pos.time) / 60.0

        # 1. Stepped Profit Lock (Opsional, Default False agar posisi bebas bernapas)
        if ENABLE_STEPPED_LOCK and cur_peak >= 6.50:
            target_sl = (entry_p + 2.50) if is_buy else (entry_p - 2.50)
            should_update = False
            if is_buy and (sl < target_sl):
                should_update = True
            elif not is_buy and (sl == 0 or sl > target_sl):
                should_update = True

            if should_update:
                req_sl = {
                    "action": mt5.TRADE_ACTION_SLTP,
                    "position": pos.ticket,
                    "symbol": SYMBOL,
                    "sl": round(target_sl, 2),
                    "tp": pos.tp
                }
                res_sl = mt5.order_send(req_sl)
                if res_sl and res_sl.retcode == mt5.TRADE_RETCODE_DONE:
                    log_pro(f"[GUARD] [STEPPED-LOCK] Tiket PRO #{pos.ticket} dikunci profit +$2.50 @ ${target_sl:.2f} (Peak: +${cur_peak:.2f})")

        # Multi-Tier Dynamic Trailing & BEP Lock (Opsional, Default OFF)
        if ENABLE_HYBRID_SMART_EXIT:
            target_sl = None
            tier_label = ""

            # Tier 4: Peak >= $10.00 (+100 pips) -> Trailing $2.50 Buffer di bawah peak
            if cur_peak >= TIER4_TRIGGER_USD:
                target_sl = (cur_p - TIER4_TRAILING_BUFFER) if is_buy else (cur_p + TIER4_TRAILING_BUFFER)
                tier_label = f"Tier 4 Trailing ($2.50 Buffer) @ ${target_sl:.2f}"
            # Tier 3: Peak >= $6.00 (+60 pips) -> Kunci profit minimal +$4.00 (+40 pips)
            elif cur_peak >= TIER3_TRIGGER_USD:
                target_sl = (entry_p + TIER3_LOCK_USD) if is_buy else (entry_p - TIER3_LOCK_USD)
                tier_label = f"Tier 3 Lock (+${TIER3_LOCK_USD:.2f}) @ ${target_sl:.2f}"
            # Tier 2: Peak >= $4.00 (+40 pips) -> Kunci profit minimal +$2.00 (+20 pips)
            elif cur_peak >= TIER2_TRIGGER_USD:
                target_sl = (entry_p + TIER2_LOCK_USD) if is_buy else (entry_p - TIER2_LOCK_USD)
                tier_label = f"Tier 2 Lock (+${TIER2_LOCK_USD:.2f}) @ ${target_sl:.2f}"
            # Tier 1: Peak >= $2.50 (+25 pips) -> Pindahkan ke BEP (+ $0.40 buffer penyelamat profit)
            elif cur_peak >= TIER1_TRIGGER_USD:
                target_sl = (entry_p + TIER1_LOCK_USD) if is_buy else (entry_p - TIER1_LOCK_USD)
                tier_label = f"Tier 1 BEP (+${TIER1_LOCK_USD:.2f}) @ ${target_sl:.2f}"

            if target_sl is not None:
                should_update = False
                if is_buy and (sl < target_sl):
                    should_update = True
                elif not is_buy and (sl == 0 or sl > target_sl):
                    should_update = True

                if should_update:
                    req_sl = {
                        "action": mt5.TRADE_ACTION_SLTP,
                        "position": pos.ticket,
                        "symbol": SYMBOL,
                        "sl": round(target_sl, 2),
                        "tp": pos.tp
                    }
                    res_sl = mt5.order_send(req_sl)
                    if res_sl and res_sl.retcode == mt5.TRADE_RETCODE_DONE:
                        log_pro(f"[GUARD] [SL-LOCK] Tiket PRO #{pos.ticket} diperbarui: {tier_label} | Floating: +${profit_usd:.2f}")

        # 2. Protocol Horizon 75-Minute Auto-Close (5 Candle M15)
        if ENABLE_75M_HORIZON_CLOSE and age_min >= 74.0 and profit_usd > 0.50:
            if close_position_market_pro(pos, f"Master 75M Horizon Exit (+${profit_usd:.2f}) [Candle 5 ({int(age_min)}m)]"):
                peak_profits_pro.pop(pos.ticket, None)
                continue

        # 3. Smart AI Early Cut-Loss (Sinyal Berbalik Tajam >= 65%)
        if ENABLE_AI_CUTLOSS and profit_usd < -2.00:
            if is_buy and prob_down >= AI_CUTLOSS_REV_PROB:
                if close_position_market_pro(pos, f"AI Cut-Loss (Reversal SELL {prob_down:.1f}%)"):
                    peak_profits_pro.pop(pos.ticket, None)
                    continue
            elif not is_buy and prob_up >= AI_CUTLOSS_REV_PROB:
                if close_position_market_pro(pos, f"AI Cut-Loss (Reversal BUY {prob_up:.1f}%)"):
                    peak_profits_pro.pop(pos.ticket, None)
                    continue

    return len(my_positions), total_float

def execute_market_order_pro(signal_type, tp_points, sl_points, reason_desc, current_excel_path=None, current_model_name=None, start_date=None):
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
                    tp_points = 85
                    sl_points = 65
                    log_pro(f"⚡ [CUSTOM TRADE PRO AUTO] Vol: {volume_to_use} Lot | TP: +$8.50 | SL: -$6.50")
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
        "magic": MAGIC_M15_PRO,
        "comment": f"PRO_{signal_type}",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": get_best_filling_mode(),
    }

    log_pro(f"🚀 MENGIRIM ORDER PRO {signal_type} @ ${price:.2f} | SL: ${sl_price:.2f} (-${sl_points/10:.2f}) | TP: ${tp_price:.2f} (+${tp_points/10:.2f}) | {reason_desc}")
    result = mt5.order_send(request)

    if result and result.retcode == mt5.TRADE_RETCODE_DONE:
        log_pro(f"[OK] ORDER {signal_type} PRO BERHASIL DIEKSEKUSI! Ticket: #{result.order}")
        try:
            sync_mt5_trades_to_excel(
                excel_path=target_excel,
                magic_number=MAGIC_M15_PRO,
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
    conf_entry = active_cfg.get("threshold_entry", CONF_ENTRY_MIN)
    conf_sniper = active_cfg.get("threshold_sniper", CONF_SNIPER_MIN)

    log_pro("="*80)
    log_pro("🏆 BOT M15 PRO AKTIF — DYNAMIC HOT-RELOADABLE MODEL ENGINE")
    log_pro(f"Model Awal: {current_model_name} (ID: {current_model_id})")
    log_pro(f"Bobot Model: {os.path.basename(current_model_path)} | Excel: {os.path.basename(current_excel_path)}")
    log_pro("Akun Khusus MT5 PRO: Magic 155701 | Port Lock: 48903")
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
                            conf_entry = latest_cfg.get("threshold_entry", CONF_ENTRY_MIN)
                            conf_sniper = latest_cfg.get("threshold_sniper", CONF_SNIPER_MIN)
                            log_pro(f"[OK] [HOT-RELOAD BERHASIL] Bobot model baru dimuat ke memori bot: {os.path.basename(current_model_path)} | Target Excel: {os.path.basename(current_excel_path)}")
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

            rates_m15 = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_M15, 0, 350)
            if rates_m15 is None or len(rates_m15) < 310:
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

            # Ekstrak 65 Fitur Kanonikal Resmi
            rates_h1 = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_H1, 0, 600)
            rates_h4 = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_H4, 0, 600)
            rates_d1 = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_D1, 0, 100)
            try: rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 600)
            except Exception: rates_dxy = None

            df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
            df_1 = pd.DataFrame(rates_h1) if rates_h1 is not None else None
            if df_1 is not None: df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
            df_4 = pd.DataFrame(rates_h4) if rates_h4 is not None else None
            if df_4 is not None: df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
            df_d = pd.DataFrame(rates_d1) if rates_d1 is not None else None
            if df_d is not None: df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
            df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
            if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

            if current_model_id in ["PRO-79F-V21", "PRO-79F-SLANTED"] or "79F" in current_model_id or "V21" in current_model_id:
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
            # Vector lilin tertutup sempurna (iloc[-2]) dan lilin berjalan (iloc[-1])
            vector_closed = df_feats[feats_to_use].iloc[-2:-1].copy()
            vector_live   = df_feats[feats_to_use].iloc[-1:].copy()

            # Prediksi Probabilitas Pure AI PRO
            probs_closed = model.predict_proba(vector_closed)[0]
            if len(probs_closed) == 3:
                p_noise_closed   = round(float(probs_closed[0]) * 100, 1)
                prob_up_closed   = round(float(probs_closed[1]) * 100, 1)
                prob_down_closed = round(float(probs_closed[2]) * 100, 1)
            else:
                p_noise_closed   = 0.0
                prob_up_closed   = round(float(probs_closed[1]) * 100, 1)
                prob_down_closed = round(float(probs_closed[0]) * 100, 1)

            # Prediksi lilin live untuk telemetri dashboard real-time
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
            holding_trades, floating_pnl = manage_active_positions_pro(
                prob_up_live, prob_down_live,
                current_excel_path=current_excel_path,
                current_model_name=current_model_name,
                start_date=current_start_date
            )

            # Logika AI Adaptive Selective Prediction Berdasarkan Triple-Barrier 3-Class & Geometri Struktural
            signal_candidate = "STANDBY"
            status_str = f"STANDBY (Noise: {p_noise_closed:.1f}% | Buy: {prob_up_closed:.1f}% | Sell: {prob_down_closed:.1f}%)"
            tp_pts = TP_NORMAL_POINTS
            sl_pts = SL_POINTS_FIXED

            m15_sup = round(float(df_feats['Swing_Low_20'].iloc[-2]), 2)
            m15_res = round(float(df_feats['Swing_High_20'].iloc[-2]), 2)
            adx_val = round(float(df_feats['ADX_14'].iloc[-2]), 1)
            h1_trend_str = "BULLISH" if df_feats['Trend_H1_Bull'].iloc[-2] == 1 else "BEARISH"
            closed_bar_close = round(float(df_feats['close'].iloc[-2]), 2)

            # Session Rollover Protection (Hanya jam 00:00 MT5 / 04:00-05:00 WIB saat spread Exness melebar)
            cur_dt = df_feats.index[-2]
            cur_hr = cur_dt.hour
            pen_extra = 5.0 if cur_hr in [21, 22] else 0.0  # Jam 21-22 UTC (rollover 04-05 WIB)
            eff_th = conf_entry + pen_extra

            target_tp = 8.50
            target_sl = 6.50
            rrr = target_tp / target_sl

            if prob_up_closed >= eff_th and prob_up_closed > prob_down_closed and prob_up_closed > p_noise_closed:
                signal_candidate = "BUY"
                tp_pts = 85
                sl_pts = 65
                status_str = f"[BUY] PRO CHAMPION BUY: Prob {prob_up_closed:.1f}% (Th: {eff_th:.1f}%) | TP +$8.50 | SL -$6.50 (RRR 1:1.31)"

            elif prob_down_closed >= eff_th and prob_down_closed > prob_up_closed and prob_down_closed > p_noise_closed:
                signal_candidate = "SELL"
                tp_pts = 85
                sl_pts = 65
                status_str = f"[SELL] PRO CHAMPION SELL: Prob {prob_down_closed:.1f}% (Th: {eff_th:.1f}%) | TP +$8.50 | SL -$6.50 (RRR 1:1.31)"

            # Eksekusi jika candle baru terkonfirmasi
            if last_eval_time != current_bar_time:
                last_eval_time = current_bar_time
                closed_bar_close = df_feats['close'].iloc[-2]
                log_pro(f"Lilin M15 Tertutup: Close ${closed_bar_close:.2f} | AI 3-Class -> Buy: {prob_up_closed:.1f}%, Sell: {prob_down_closed:.1f}%, Noise: {p_noise_closed:.1f}% | Pola: {p_desc_closed} | {status_str}")

                if signal_candidate in ["BUY", "SELL"]:
                    # PRICE ACTION & CANDLE PATTERN GUARD (Anti-Suicide Entry)
                    c_open = float(df_feats['open'].iloc[-2])
                    c_close = float(df_feats['close'].iloc[-2])
                    c_high = float(df_feats['high'].iloc[-2])
                    c_low = float(df_feats['low'].iloc[-2])
                    c_range = max(c_high - c_low, 0.01)
                    c_body = abs(c_close - c_open)
                    
                    pa_blocked = False
                    pa_reason = ""
                    
                    # 1. Anti-Marubozu Rocket Sell: Dilarang SELL jika candle M15 roket hijau marubozu tanpa sumbu atas
                    if signal_candidate == "SELL":
                        if (c_close > c_open) and (c_body >= 0.70 * c_range) and ((c_high - c_close) <= 0.15 * c_range) and (c_range >= 2.5):
                            pa_blocked = True
                            pa_reason = f"Lilin M15 terakhir adalah Bullish Rocket (+${c_range:.2f}). Hindari counter-trend sell pucuk tanpa konfirmasi rejection wick!"
                        elif abs(c_close - m15_sup) < 0.8 and (c_close > c_open):
                            pa_blocked = True
                            pa_reason = f"Harga baru saja memantul di Support M15 (${m15_sup:.2f}). Hindari sell di lantai support!"

                    # 2. Anti-Marubozu Waterfall Buy: Dilarang BUY jika candle M15 dump merah marubozu tanpa sumbu bawah
                    elif signal_candidate == "BUY":
                        if (c_close < c_open) and (c_body >= 0.70 * c_range) and ((c_close - c_low) <= 0.15 * c_range) and (c_range >= 2.5):
                            pa_blocked = True
                            pa_reason = f"Lilin M15 terakhir adalah Bearish Dump (-${c_range:.2f}). Hindari buy pisau jatuh tanpa konfirmasi rejection wick!"
                        elif abs(c_close - m15_res) < 0.8 and (c_close < c_open):
                            pa_blocked = True
                            pa_reason = f"Harga baru saja tertolak di Resisten M15 (${m15_res:.2f}). Hindari buy di atap resisten!"

                    if pa_blocked:
                        log_pro(f"[GUARD] [PRICE ACTION GUARD] Signal PRO {signal_candidate} DIBATALKAN: {pa_reason}")
                    elif holding_trades == 0:
                        execute_market_order_pro(
                            signal_candidate, tp_pts, sl_pts, status_str,
                            current_excel_path=current_excel_path,
                            current_model_name=current_model_name,
                            start_date=current_start_date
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

            # Tulis Telemetri Real-Time ke Dashboard PRO
            telemetry_data = {
                "timeframe": "M15 PRO (79F Slanted Ray)",
                "engine_version": current_model_name,
                "active_model_id": current_model_id,
                "model_file": os.path.basename(current_model_path),
                "excel_target": os.path.basename(current_excel_path),
                "is_real_new_model": False,
                "features_count": len(feats_to_use),
                "active_head": "PRO 79F SLANTED-RAY",
                "regime_name": "TRIPLE-BARRIER BALANCED",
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
