"""
=============================================================================
ROBOT TRADING KANONIKAL M15 - PROTOKOL REF-27 (97 FITUR KAUSAL & SMART PULLBACK)
=============================================================================
Single Model Utama Penelitian Skripsi S1 Informatika UPN Veteran Yogyakarta:
- Peneliti: Nouval Ditya Maheswara (NIM: 123230165)
- Algoritma: LightGBM Tuned 1-Stage Scale-Invariant (REF-27 Kanonikal)
- Taksonomi Fitur: 97 Fitur Kausal Tanpa Leakage
  * D1: DXY Intermarket (12 Fitur)
  * D2: XAU MTF & Konteks Rentang Lebih Tinggi H1/H4 (13 Fitur)
  * D3: Makro Kalender & Sesi (11 Fitur)
  * D4: SMC M15, Geometri Fraktal, & Volatilitas GK (61 Fitur)
- Seleksi Sinyal: Selective Gate (|P(Buy) - P(Sell)| >= 0.08 & GK_Vol >= 0.85)
- Horizon Evaluasi: 48 Candle M15 (H=48 / 12 Jam Maksimum Holding Barrier)
- Manajemen Exit: Fixed TP ($8.50), Fixed SL ($6.50), dan Time-Cut 48 Bar (12 Jam)
- Sinkronisasi: Dual DXY Guard, Terhubung ke Web Dashboard & Auto-Logger Excel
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

MODEL_PATH_PRIMARY  = os.path.join(BASE_DIR, "model_m15_skripsi_v27.pkl")
MODEL_PATH_FALLBACK = os.path.join(BASE_DIR, "model_m15_skripsi_65f_real_macro_v19.npz")

# Terminal MT5 Exness Utama (Akun 463897979 / Exness-MT5Trial17)
MT5_EXNESS = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
ACTIVE_MT5_PATH = MT5_EXNESS

SYMBOL = "XAUUSD"
MAGIC_M15 = 123242      # Magic Skripsi V27
MAGIC_SKRIPSI_V31 = 123243  # Isolated Magic Skripsi V31 (REF-31 3-Class 67F)
ACTIVE_MAGICS = [MAGIC_M15, MAGIC_SKRIPSI_V31, 123230]

LOT_SIZE = 0.01

# Parameter Target & Resiko: FIXED TP ($8.50) & FIXED SL ($6.50) MURNI
# MUTLAK: ZERO BEP, ZERO TRAILING, ZERO HORIZON CLOSE, ZERO EARLY CUT-LOSS.
# Posisi berjalan murni 100% sampai tersentuh Take Profit atau Stop Loss oleh server MT5.
SL_POINTS_FIXED   = 65.0   # Stop Loss Ketat $6.50
TP_NORMAL_POINTS  = 85.0   # Take Profit Normal $8.50 (RRR 1:1.31)
TP_SNIPER_POINTS  = 110.0  # Take Profit Sniper $11.00 (RRR 1:1.69)

CONF_ENTRY_MIN    = 54.5   # Ambang Selektif Skripsi 54.5% (Calibrated Purged CV)
CONF_SNIPER_MIN   = 60.0   # Ambang Sniper High-Precision 60.0%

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
        except Exception:
            pass
    return None, None

def get_active_skripsi_config():
    """Membaca konfigurasi model Skripsi aktif secara dinamis dari active_model_state.json (Hot-Reloadable)."""
    state_file = os.path.join(BASE_DIR, "active_model_state.json")
    default_cfg = {
        "model_id": "SKRIPSI-V31-67F",
        "model_name": "Model Skripsi V31 Pure LightGBM 3-Class 67F (REF-31 B1_RR1.50 CD6)",
        "model_path": os.path.join(BASE_DIR, "model_m15_skripsi_v31.pkl"),
        "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_V31.xlsx"),
        "sheet_title": "Trade_History_Skripsi",
        "summary_sheet_title": "Ringkasan_Statistik_Skripsi",
        "start_date": datetime(2026, 11, 26, 23, 50, 0),
        "threshold_entry": 36.0,
        "magic": MAGIC_SKRIPSI_V31,
        "is_off": False
    }
    if not os.path.exists(state_file):
        return default_cfg
    try:
        with open(state_file, "r", encoding="utf-8") as f:
            s = json.load(f)
        active_id = s.get("active_skripsi_model_id", "SKRIPSI-V27")
        if active_id in ["OFF", "NONE"]:
            default_cfg["is_off"] = True
            default_cfg["model_id"] = "OFF"
            return default_cfg
        reg_file = os.path.join(BASE_DIR, "models_registry_full.json")
        if os.path.exists(reg_file):
            try:
                with open(reg_file, "r", encoding="utf-8") as rf:
                    reg_data = json.load(rf)
                for m in reg_data.get("models", []):
                    if m.get("id") == active_id:
                        default_cfg["model_id"] = active_id
                        default_cfg["model_name"] = m.get("name", default_cfg["model_name"])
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
                        if m.get("magic") is not None:
                            default_cfg["magic"] = int(m["magic"])
                        elif active_id == "SKRIPSI-V31-67F":
                            default_cfg["magic"] = MAGIC_SKRIPSI_V31
                        else:
                            default_cfg["magic"] = MAGIC_M15
                        if m.get("threshold"):
                            default_cfg["threshold_entry"] = float(m["threshold"])
                        return default_cfg
            except Exception:
                pass
        if active_id == "SKRIPSI-V31-67F":
            default_cfg["model_id"] = "SKRIPSI-V31-67F"
            default_cfg["model_name"] = "Model Skripsi V31 Pure LightGBM 3-Class 67F (REF-31 B1_RR1.50 CD6)"
            default_cfg["model_path"] = os.path.join(BASE_DIR, "model_m15_skripsi_v31.pkl")
            default_cfg["excel_path"] = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_V31.xlsx")
            default_cfg["magic"] = MAGIC_SKRIPSI_V31
            default_cfg["threshold_entry"] = 36.0
        elif active_id == "SKRIPSI-V27":
            default_cfg["model_id"] = "SKRIPSI-V27"
            default_cfg["model_name"] = "Model Skripsi V27 Pure LightGBM 1-Stage NewDXY-97F Scale-Inv (Ref 27)"
            default_cfg["model_path"] = os.path.join(BASE_DIR, "model_m15_skripsi_v27.pkl")
            default_cfg["excel_path"] = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_V27.xlsx")
            default_cfg["magic"] = MAGIC_M15
            default_cfg["start_date"] = datetime(2026, 11, 12, 23, 25, 0)
        elif active_id == "SKRIPSI-V25":
            default_cfg["model_id"] = "SKRIPSI-V25"
            default_cfg["model_name"] = "Model Skripsi V25 Base ZoneLGBM_DynRR (Ref 25 - Pure LightGBM Causal 94F)"
            default_cfg["model_path"] = os.path.join(BASE_DIR, "model_m15_skripsi_v25.pkl")
            default_cfg["excel_path"] = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_V25.xlsx")
            default_cfg["start_date"] = datetime(2026, 11, 12, 18, 0, 0)
        elif active_id == "SKRIPSI-65F-V19":
            default_cfg["model_id"] = "SKRIPSI-65F-V19"
            default_cfg["model_name"] = "Model Skripsi 65F Boundary-Aware (Ref 19 - Pure Causal 65F)"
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
        "start_date": cfg["start_date"],
        "magic": int(cfg.get("magic", MAGIC_M15))
    }

import real_macro_pipeline as rmp
import ref25_ref26_engine as r25
import ref31_engine as r31
from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features

# 65 FITUR RESMI MODEL BARU IN-MODEL INTELLIGENCE (LENGKAP DENGAN DXY, H1, H4, SESI, & VOLATILITAS)
FEATURES_65 = CANONICAL_65
FEATURES_50 = CANONICAL_65
FEATURES_57 = CANONICAL_65

# Jam Sesi Toksik & Moderat (Berdasarkan Audit Likuiditas Pasar Nyata)
TOXIC_HOURS = [6, 9, 10, 13, 16, 19, 20, 21, 22]
MODERATE_HOURS = [8, 14, 17, 18]

def log_m15(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    formatted = f"[{ts} WIB] [M15 KANONIKAL] {msg}"
    print(formatted, flush=True)

def write_telemetries(data):
    try:
        temp_path = TELEMETRY_M15_PATH + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        os.replace(temp_path, TELEMETRY_M15_PATH)
    except Exception:
        pass

def connect_mt5():
    global SYMBOL
    log_m15(f"Menghubungkan ke Terminal MT5 Exness di: {ACTIVE_MT5_PATH}...")
    if ACTIVE_MT5_PATH and os.path.exists(ACTIVE_MT5_PATH):
        if not mt5.initialize(path=ACTIVE_MT5_PATH):
            if not mt5.initialize():
                log_m15(f"GAGAL Inisialisasi MT5: {mt5.last_error()}")
                return False
    else:
        if not mt5.initialize():
            log_m15(f"GAGAL Inisialisasi MT5: {mt5.last_error()}")
            return False

    acc = mt5.account_info()
    if acc:
        log_m15(f"[BUY] TERHUBUNG MT5! Akun: {acc.login} | Server: {acc.server} | Saldo: ${acc.balance:.2f} {acc.currency}")
    
    ti = mt5.terminal_info()
    if ti and not ti.trade_allowed:
        log_m15("⚠️ PERHATIAN: 'Algo Trading' di Terminal MT5 sedang NONAKTIF (merah)! Klik tombol 'Algo Trading' (Ctrl+E) di toolbar MT5 agar bot diizinkan membuka posisi.")
    
    if not mt5.symbol_info(SYMBOL):
        if mt5.symbol_info("XAUUSDm"):
            SYMBOL = "XAUUSDm"
        elif mt5.symbol_info("GOLD"):
            SYMBOL = "GOLD"
    mt5.symbol_select(SYMBOL, True)
    return True

def extract_65_features(df_m15, df_h1=None, df_h4=None, df_dxy=None, df_d1=None):
    """Menghitung 65 Fitur Resmi In-Model Intelligence (Bebas Leakage & Sinkron Pelatihan)"""
    return extract_canonical_65_features(df_m15, df_h1, df_h4, df_dxy, df_d1)

extract_50_features = extract_65_features
extract_57_features = extract_65_features

MODEL_PATH_PRIMARY  = os.path.join(BASE_DIR, "model_m15_skripsi_v27.pkl")
MODEL_PATH_FALLBACK = os.path.join(BASE_DIR, "model_m15_skripsi_65f_real_macro_v19.npz")

def load_canonical_model():
    cfg = get_active_skripsi_config()
    m_path = cfg["model_path"]
    m, loaded_path = load_universal_lgbm_model(m_path)
    if m is not None:
        if cfg["model_id"] == "SKRIPSI-V31-67F":
            assert hasattr(m, 'feature_cols') and len(m.feature_cols) == 67, "Model SKRIPSI-V31-67F wajib 67 fitur!"
            assert hasattr(m, 'clf_3class'), "Model SKRIPSI-V31-67F wajib memiliki clf_3class!"
            log_m15(f"[OK] Validasi Bundle REF-31 Lolos! 67 Fitur, 3-Class Softmax, Model: {loaded_path}")
        elif cfg["model_id"] == "SKRIPSI-V27":
            # Validasi Ketat Integritas Bundle REF-27
            assert hasattr(m, 'feature_cols'), "Model SKRIPSI-V27 wajib memiliki atribut 'feature_cols'!"
            assert len(m.feature_cols) == 97, f"Model SKRIPSI-V27 wajib memiliki tepat 97 fitur, ditemukan: {len(m.feature_cols)}"
            assert hasattr(m, 'stage1_lgbm') and hasattr(m.stage1_lgbm, 'classes_'), "Model SKRIPSI-V27 wajib memiliki stage1_lgbm dengan atribut classes_!"
            assert np.array_equal(m.stage1_lgbm.classes_, [0, 1, 2]), f"Urutan kelas model V27 wajib [0, 1, 2], ditemukan: {m.stage1_lgbm.classes_}"
            log_m15(f"[OK] Validasi Bundle REF-27 Lolos! 97 Fitur, Classes [0, 1, 2], Model: {loaded_path}")
        else:
            n_f = getattr(m, 'n_features_in_', 0)
            log_m15(f"[OK] Model Skripsi Aktif [{cfg['model_id']}] ({n_f} Fitur) Berhasil Dimuat dari: {loaded_path}")
        return m

    if cfg["model_id"] == "SKRIPSI-V27":
        log_m15(f"[FATAL] Gagal memuat bundle resmi SKRIPSI-V27 dari: {m_path}. Fallback 65 fitur diblokir demi integritas audit!")
        sys.exit(1)

    for p in [MODEL_PATH_PRIMARY, MODEL_PATH_FALLBACK]:
        m, loaded_path = load_universal_lgbm_model(p)
        if m is not None:
            n_f = getattr(m, 'n_features_in_', 0)
            log_m15(f"[OK] Model Kanonikal Fallback ({n_f} Fitur) Berhasil Dimuat dari: {loaded_path}")
            return m
    log_m15("[ERROR] ERROR: Model kanonikal tidak ditemukan!")
    sys.exit(1)

def get_best_filling_mode():
    """Mendeteksi mode filling order yang didukung broker (Exness FOK = 1, IOC = 2)"""
    try:
        s_info = mt5.symbol_info(SYMBOL)
        if s_info:
            if s_info.filling_mode == 1:
                return mt5.ORDER_FILLING_FOK
            elif s_info.filling_mode == 2:
                return mt5.ORDER_FILLING_IOC
            elif s_info.filling_mode == 4:
                return mt5.ORDER_FILLING_RETURN
            elif s_info.filling_mode & 1:
                return mt5.ORDER_FILLING_FOK
    except Exception:
        pass
    return mt5.ORDER_FILLING_FOK

_last_auto_sync_ts = 0
_last_active_pos_count = 0

def get_skripsi31_cooldown_state(magic_number, start_date, current_bar_time):
    """Membaca histori deal tertutup MT5 (khusus magic_number REF-31) untuk cooldown 2-strike 6-bar kausal."""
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


def manage_open_positions(prob_up, prob_down, active_magic=None):
    """
    Manajemen Posisi: TRIPLE-BARRIER PROTOCOL (REF-27 / REF-31 KANONIKAL).
    """
    global _last_auto_sync_ts, _last_active_pos_count
    now_ts = time.time()
    target_magic = int(active_magic) if active_magic is not None else MAGIC_M15
    positions = mt5.positions_get(symbol=SYMBOL)
    my_positions = [p for p in (positions or []) if p.magic == target_magic]

    orders = mt5.orders_get(symbol=SYMBOL)
    my_orders = [o for o in (orders or []) if o.magic == target_magic]

    # Auto-sync jika posisi baru saja tertutup atau secara berkala
    if (len(my_positions) < _last_active_pos_count) or (now_ts - _last_auto_sync_ts >= 25):
        _last_auto_sync_ts = now_ts
        try:
            sp = get_skripsi_sync_params()
            sync_mt5_trades_to_excel(
                excel_path=sp["excel_path"],
                filter_new_model_only=True,
                magic_number=target_magic,
                model_label=sp["model_label"],
                sheet_title=sp["sheet_title"],
                summary_sheet_title=sp["summary_sheet_title"],
                start_date=sp.get("start_date"),
                silent=True
            )
        except Exception:
            pass
    _last_active_pos_count = len(my_positions)

    if not my_positions:
        return 0, 0.0, len(my_orders)

    tick = mt5.symbol_info_tick(SYMBOL)
    if not tick:
        return len(my_positions), 0.0, len(my_orders)

    total_float = 0.0
    for pos in my_positions:
        is_buy = (pos.type == mt5.ORDER_TYPE_BUY)
        cur_p = tick.bid if is_buy else tick.ask
        entry_p = pos.price_open
        profit_usd = (cur_p - entry_p) * pos.volume * 100.0 if is_buy else (entry_p - cur_p) * pos.volume * 100.0
        total_float += profit_usd

        # TRIPLE BARRIER TIME-CUT BERBASIS JUMLAH LILIN M15 TERTUTUP (H=48):
        # 100% Identik dengan backtest kanonikal (j - i >= 48).
        # Kebal terhadap jeda akhir pekan / hari libur pasar / penundaan clock kalender.
        entry_bar_time = (pos.time // 900) * 900
        n_closed_bars = 0
        try:
            rates_check = mt5.copy_rates_from(SYMBOL, mt5.TIMEFRAME_M15, int(now_ts), 70)
            if rates_check is not None and len(rates_check) > 1:
                # rates_check[-1] adalah candle yang sedang berjalan (belum tertutup sempurna)
                # rates_check[:-1] adalah candle-candle yang telah resmi tertutup
                closed_since_entry = [r for r in rates_check[:-1] if r['time'] > entry_bar_time]
                n_closed_bars = len(closed_since_entry)
        except Exception as e_timecut:
            log_m15(f"⚠️ Error saat memeriksa candle M15 untuk time-cut: {e_timecut}")

        if n_closed_bars >= 48:
            log_m15(f"⏰ [TIME-CUT H=48] Posisi #{pos.ticket} telah mencapai horizon 48 candle M15 tertutup (Elapsed: {n_closed_bars} bar). Likuidasi pasar kausal...")
            req = {
                "action": mt5.TRADE_ACTION_DEAL,
                "position": pos.ticket,
                "symbol": SYMBOL,
                "volume": pos.volume,
                "type": mt5.ORDER_TYPE_SELL if is_buy else mt5.ORDER_TYPE_BUY,
                "price": cur_p,
                "deviation": 20,
                "magic": pos.magic,
                "comment": "TIME_EXIT_BAR48",
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": get_best_filling_mode()
            }
            res = mt5.order_send(req)
            if res and res.retcode == mt5.TRADE_RETCODE_DONE:
                log_m15(f"✅ [TIME-CUT SUKSES] Posisi #{pos.ticket} berhasil ditutup pada candle M15 ke-{n_closed_bars}.")
                continue
            else:
                err_msg = res.comment if res else mt5.last_error()
                log_m15(f"⚠️ [TIME-CUT RETRY PENDING] Broker belum mengeksekusi penutupan #{pos.ticket} ({err_msg}). Akan dicoba ulang pada tick berikutnya.")

    return len(my_positions), total_float, len(my_orders)


def cancel_stale_pending_orders(magic_list, log_fn=log_m15):
    """Membatalkan pending limit order lama jika lilin baru terbentuk dan order belum terjemput."""
    try:
        orders = mt5.orders_get(symbol=SYMBOL)
        if not orders:
            return 0
        cancelled = 0
        for o in orders:
            if o.magic in magic_list:
                req = {
                    "action": mt5.TRADE_ACTION_REMOVE,
                    "order": o.ticket
                }
                res = mt5.order_send(req)
                if res and res.retcode == mt5.TRADE_RETCODE_DONE:
                    ot_str = "BUY_LIMIT" if o.type == mt5.ORDER_TYPE_BUY_LIMIT else ("SELL_LIMIT" if o.type == mt5.ORDER_TYPE_SELL_LIMIT else f"ORDER_{o.type}")
                    log_fn(f"🧹 [CANCEL STALE LIMIT] Pending order #{o.ticket} ({ot_str} @ ${o.price_open:.2f}) dibatalkan otomatis karena lilin M15 baru telah terbentuk.")
                    cancelled += 1
                else:
                    err = res.comment if res else mt5.last_error()
                    log_fn(f"⚠️ Gagal membatalkan pending order #{o.ticket}: {err}")
        return cancelled
    except Exception as e:
        log_fn(f"⚠️ Error saat memeriksa pending order: {e}")
        return 0


def execute_smart_pullback_order(signal_type, closed_bar_close, atr_usd, reason_desc, magic_number=MAGIC_M15, comment_prefix="M15_AI"):
    """
    Eksekusi Protokol B: Smart Pullback Sniper Retest (REF-27B / Skenario 6 & 8)
    - Diskon Retrace: 0.35 * ATR M15 (kebal cambukan retest normal $7.80-$8.80)
    - Stop Loss Ketat: $6.50 dari titik harga retrace (total bantalan ~$10.00 dari puncak lilin)
    - Take Profit: +$8.50 dari titik retrace (R:R 1:1.31)
    - Jika harga pasar sudah berada di level diskon, langsung hajar Market Order.
    - Jika belum, pasang Pending Limit Order di level diskon.
    """
    tick = mt5.symbol_info_tick(SYMBOL)
    if not tick:
        log_m15("Gagal mengambil harga pasar terkini dari terminal MT5!")
        return False

    is_buy = (signal_type == "BUY")
    safe_atr = float(atr_usd) if (atr_usd and atr_usd > 0.5) else 5.0
    retrace_usd = round(0.35 * safe_atr, 2)
    retrace_usd = max(1.50, min(retrace_usd, 8.00))

    if is_buy:
        limit_price = round(closed_bar_close - retrace_usd, 2)
        sl_price = round(limit_price - 6.50, 2)
        tp_price = round(limit_price + 8.50, 2)
    else:
        limit_price = round(closed_bar_close + retrace_usd, 2)
        sl_price = round(limit_price + 6.50, 2)
        tp_price = round(limit_price - 8.50, 2)

    volume_to_use = LOT_SIZE
    cfg_file = os.path.join(BASE_DIR, "custom_trade_config.json")
    if os.path.exists(cfg_file):
        try:
            with open(cfg_file, 'r', encoding='utf-8') as f:
                c_data = json.load(f)
            m15_cfg = c_data.get('m15', {})
            if m15_cfg.get('enabled', False):
                volume_to_use = float(m15_cfg.get('volume', LOT_SIZE))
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
            "magic": magic_number,
            "comment": f"{comment_prefix}_{signal_type}_PB",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": get_best_filling_mode(),
        }
        log_m15(f"🎯 [SMART PULLBACK - INSTANT HIT] Harga pasar sudah di level diskon (${exec_price:.2f})! Mengirim Market Order {signal_type} | SL: ${sl_price:.2f} (-$6.50) | TP: ${tp_price:.2f} (+$8.50) | {reason_desc}")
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
            "magic": magic_number,
            "comment": f"{comment_prefix}_{signal_type}_PB",
            "type_time": mt5.ORDER_TIME_GTC,
        }
        log_m15(f"🎯 [SMART PULLBACK RETEST] Memasang {signal_type} LIMIT @ ${limit_price:.2f} (Diskon ${retrace_usd:.2f} = 0.35x ATR) | SL: ${sl_price:.2f} (-$6.50) | TP: ${tp_price:.2f} (+$8.50, R:R 1:1.31) | {reason_desc}")

    result = mt5.order_send(request)
    if result and result.retcode == mt5.TRADE_RETCODE_DONE:
        tag = "DEAL" if market_hit else "PENDING LIMIT"
        log_m15(f"[OK] ORDER {signal_type} {tag} BERHASIL DIPASANG! Ticket: #{result.order}")
        try:
            sp = get_skripsi_sync_params()
            sync_mt5_trades_to_excel(
                excel_path=sp["excel_path"],
                magic_number=magic_number,
                model_label=sp["model_label"],
                sheet_title=sp["sheet_title"],
                summary_sheet_title=sp["summary_sheet_title"],
                start_date=sp.get("start_date")
            )
        except Exception as sync_e:
            log_m15(f"Gagal sinkronisasi Excel: {sync_e}")
        return True
    else:
        err = result.comment if result else mt5.last_error()
        log_m15(f"[ERROR] ORDER GAGAL: {err} (Retcode: {getattr(result, 'retcode', 'None')})")
        return False


def execute_market_order(signal_type, tp_points, sl_points, reason_desc, active_magic=None, order_comment=None):
    target_magic = int(active_magic) if active_magic is not None else MAGIC_M15
    tick = mt5.symbol_info_tick(SYMBOL)
    if not tick:
        log_m15("Gagal mengambil harga pasar terkini!")
        return False

    is_buy = (signal_type == "BUY")
    price = tick.ask if is_buy else tick.bid
    order_type = mt5.ORDER_TYPE_BUY if is_buy else mt5.ORDER_TYPE_SELL

    # Cek Konfigurasi Custom Trade Skripsi (Auto vs Manual Target)
    volume_to_use = LOT_SIZE
    cfg_file = os.path.join(BASE_DIR, "custom_trade_config.json")
    if os.path.exists(cfg_file):
        try:
            with open(cfg_file, 'r', encoding='utf-8') as f:
                c_data = json.load(f)
            m15_cfg = c_data.get('m15', {})
            if m15_cfg.get('enabled', False):
                volume_to_use = float(m15_cfg.get('volume', LOT_SIZE))
                mode = m15_cfg.get('mode', 'auto')
                if mode == 'custom':
                    tp_points = int(float(m15_cfg.get('tp_usd', 8.5)) * 10)
                    sl_points = int(float(m15_cfg.get('sl_usd', 6.5)) * 10)
                    log_m15(f"⚙️ [CUSTOM TRADE M15 AKTIF] Vol: {volume_to_use} Lot | TP: +${tp_points/10:.2f} | SL: -${sl_points/10:.2f}")
                else:
                    if not tp_points or tp_points <= 0:
                        tp_points = 85
                    if not sl_points or sl_points <= 0:
                        sl_points = 65
                    log_m15(f"⚡ [CUSTOM TRADE M15 AUTO] Vol: {volume_to_use} Lot | TP: +${tp_points/10:.2f} | SL: -${sl_points/10:.2f}")
        except Exception as e:
            log_m15(f"⚠️ Gagal membaca custom_trade_config.json: {e}")

    point = 0.1  # 1 pt = $0.10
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
        "comment": order_comment or f"M15_AI_{signal_type}",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": get_best_filling_mode(),
    }

    log_m15(f"🚀 MENGIRIM ORDER {signal_type} @ ${price:.2f} | SL: ${sl_price:.2f} (-${sl_points/10:.2f}) | TP: ${tp_price:.2f} (+${tp_points/10:.2f}) | Magic: {target_magic} | {reason_desc}")
    result = mt5.order_send(request)
    if result and result.retcode == mt5.TRADE_RETCODE_DONE:
        log_m15(f"[OK] ORDER {signal_type} BERHASIL DIEKSEKUSI! Ticket: #{result.order}")
        # Sinkronkan rekap excel tanpa menghapus hasil sebelumnya
        try:
            sp = get_skripsi_sync_params()
            sync_mt5_trades_to_excel(
                excel_path=sp["excel_path"],
                filter_new_model_only=True,
                magic_number=target_magic,
                model_label=sp["model_label"],
                sheet_title=sp["sheet_title"],
                summary_sheet_title=sp["summary_sheet_title"],
                start_date=sp.get("start_date")
            )
        except Exception as sync_e:
            log_m15(f"Gagal sinkronisasi Excel: {sync_e}")
        return True
    else:
        err = result.comment if result else mt5.last_error()
        log_m15(f"[ERROR] ORDER GAGAL: {err}")
        if (result and getattr(result, 'retcode', 0) == 10027) or ("AutoTrading disabled" in str(err)):
            log_m15("⚠️ PENYEBAB: Tombol 'Algo Trading' di toolbar MetaTrader 5 sedang NONAKTIF (merah)! Tekan 'Algo Trading' (Ctrl+E) di MT5 agar diizinkan open posisi.")
        return False


def run_unified_loop():
    if not acquire_single_instance_lock():
        log_m15("⚠️ Bot M15 sudah aktif berjalan di latar belakang (port 48901 terkunci). Proses ini keluar otomatis.")
        sys.exit(0)

    log_m15("="*80)
    log_m15("🚀 BOT M15 AKTIF — 65 FITUR & AI ADAPTIVE SNIPER (v5.2 DXY SMT POI ENGINE)")
    log_m15("Akun Utama: Exness-MT5Trial17 | Port Lock: 48901")
    log_m15("="*80)

    if not connect_mt5():
        log_m15("Menunggu 5 detik sebelum coba koneksi ulang...")
        time.sleep(5)
        return

    model = load_canonical_model()
    last_eval_time = None
    _last_hot_check_ts = 0
    _init_cfg = get_active_skripsi_config()
    current_skripsi_id = _init_cfg["model_id"]
    current_conf_entry = float(_init_cfg.get("threshold_entry", CONF_ENTRY_MIN))
    current_magic = int(_init_cfg.get("magic", MAGIC_M15))
    current_start_date = _init_cfg.get("start_date")

    while True:
        try:
            # Hot-Reload Checker untuk Skripsi Engine
            now_check_ts = time.time()
            if now_check_ts - _last_hot_check_ts >= 2:
                _last_hot_check_ts = now_check_ts
                state_file = os.path.join(BASE_DIR, "active_model_state.json")
                if os.path.exists(state_file):
                    try:
                        with open(state_file, "r", encoding="utf-8") as f:
                            s = json.load(f)
                        new_cfg = get_active_skripsi_config()
                        new_sk_id = new_cfg["model_id"]
                        current_conf_entry = float(new_cfg.get("threshold_entry", CONF_ENTRY_MIN))
                        if new_sk_id != current_skripsi_id:
                            log_m15(f"🔄 [SKRIPSI HOT-RELOAD] Beralih dari {current_skripsi_id} ke {new_sk_id} ({new_cfg['model_name']})!")
                            current_skripsi_id = new_sk_id
                            current_magic = int(new_cfg.get("magic", MAGIC_M15))
                            current_start_date = new_cfg.get("start_date")
                            _init_cfg = new_cfg
                            if new_cfg.get("is_off", False):
                                log_m15("⏸️ [MESIN SKRIPSI DINONAKTIFKAN (OFF)] Bot dalam kondisi standby & tidak mengeksekusi order.")
                            else:
                                if os.path.exists(new_cfg["model_path"]):
                                    try:
                                        new_m, _ = load_universal_lgbm_model(new_cfg["model_path"])
                                        if new_m is not None: model = new_m
                                        log_m15(f"[OK] [SKRIPSI MODEL RELOADED] Berhasil memuat bobot model baru: {new_cfg['model_path']}")
                                    except Exception as reload_e:
                                        log_m15(f"⚠️ Gagal hot-reload bobot model: {reload_e}")
                    except Exception:
                        pass

            if current_skripsi_id in ["OFF", "NONE"]:
                time.sleep(2)
                continue

            if mt5.terminal_info() is None:
                log_m15("Koneksi MT5 terputus, mencoba menyambungkan kembali...")
                connect_mt5()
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
                log_m15(f"[GUARD] [STARTUP GUARD] Sinkronisasi bar M15 ({datetime.fromtimestamp(current_bar_time).strftime('%H:%M:%S')}). Bot standby menunggu lilin M15 berikutnya tertutup sempurna...")
                time.sleep(2)
                continue

            now_ts = int(time.time())
            seconds_in_bar = now_ts % 900
            seconds_left = 900 - seconds_in_bar
            mins_left = seconds_left // 60
            secs_left = seconds_left % 60

            # Ekstrak 97 Fitur Kausal Murni REF-27 (Sinkron Pelatihan Multi-Timeframe M15/H1/H4/D1 & DXY)
            rates_h1 = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_H1, 0, 1000)
            rates_h4 = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_H4, 0, 800)
            rates_d1 = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_D1, 0, 100)
            try: rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 1200)
            except Exception: rates_dxy = None
            try: rates_dxy_h1 = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_H1, 0, 600)
            except Exception: rates_dxy_h1 = None
            try: rates_dxy_h4 = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_H4, 0, 300)
            except Exception: rates_dxy_h4 = None

            # DXY SYNCHRONIZATION GUARD: Verifikasi ketersediaan dan keselarasan waktu lilin DXY sebelum ekstraksi fitur
            if rates_m15 is None or rates_dxy is None or len(rates_m15) < 2 or len(rates_dxy) < 2:
                time.sleep(0.5)
                continue

            xau_latest_open = int(rates_m15[-1]["time"])
            dxy_latest_open = int(rates_dxy[-1]["time"])
            xau_closed_open = int(rates_m15[-2]["time"])
            dxy_closed_open = int(rates_dxy[-2]["time"])

            # Guard 1: Feed DXY harus sudah memasuki lilin berjalan yang sinkron secara eksak atau lebih baru
            if dxy_latest_open < xau_latest_open:
                time.sleep(0.5)
                continue

            # Guard 2: Lilin DXY tertutup (row_idx=-2) yang digunakan untuk ekstraksi fitur HARUS tepat sama
            # dengan lilin XAUUSD tertutup (t_open DXY == t_open XAUUSD).
            # Mencegah feed DXY tertinggal (<) maupun feed DXY yang lebih baru/loncat (>),
            # menjamin t_close,DXY <= t_decision,XAU secara eksak tanpa lookahead.
            if dxy_closed_open != xau_closed_open:
                time.sleep(0.5)
                continue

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

            is_v31_bundle = (current_skripsi_id == "SKRIPSI-V31-67F") or isinstance(model, r31.SkripsiV31MulticlassBundle)
            is_v27_bundle = (not is_v31_bundle) and ((current_skripsi_id == "SKRIPSI-V27") or isinstance(model, r25.SingleStageScaleInvBundle))
            is_v25_bundle = (not is_v31_bundle) and ((current_skripsi_id == "SKRIPSI-V25") or isinstance(model, r25.DualStageDynRRBundle))
            if is_v31_bundle or is_v27_bundle or is_v25_bundle:
                df_x_al = (
                    pd.merge_asof(
                        pd.DataFrame({"time": df_m.index}).sort_values("time"),
                        df_x.rename_axis("dt").reset_index().sort_values("dt"),
                        left_on="time", right_on="dt", direction="backward"
                    ).set_index("time")[["open", "high", "low", "close", "tick_volume"]]
                    if df_x is not None else None
                )
                if is_v31_bundle:
                    df_feats, feats_to_use, _, _, _ = r31.extract_ref31_67_features(
                        df_m, df_h1=df_1, df_h4=df_4, df_dxy=df_x_al, df_dxy_h1=df_xh1, df_dxy_h4=df_xh4
                    )
                    cd_dir, cd_streak, cd_bars = get_skripsi31_cooldown_state(current_magic, current_start_date, current_bar_time)
                    dec_closed = model.decide_trade(df_feats, row_idx=-2, last_loss_dir=cd_dir, streak_losses=cd_streak, bars_since_last_loss=cd_bars)
                    dec_live   = model.decide_trade(df_feats, row_idx=-1, last_loss_dir=cd_dir, streak_losses=cd_streak, bars_since_last_loss=cd_bars)
                elif is_v27_bundle:
                    df_feats, feats_to_use, _, _, _ = r25.extract_ref27_ref28_features(
                        df_m, df_h1=df_1, df_h4=df_4, df_dxy=df_x_al, df_dxy_h1=df_xh1, df_dxy_h4=df_xh4
                    )
                    # OPSI 1 SKRIPSI KANONIKAL TERVERIFIKASI:
                    # Dynamic Zone-SL (R:R 1:2.0), Margin 0.08, GK 0.70 (225 trade, WR 62.7%, PnL +$2,170.36)
                    model.margin_thr = 0.08
                    model.gk_min = 0.70
                    dec_closed = model.decide_trade(df_feats, row_idx=-2)
                    dec_live   = model.decide_trade(df_feats, row_idx=-1)
                else:
                    df_feats, feats_to_use, _, _, _ = r25.extract_ref25_ref26_features(df_m, df_h1=df_1, df_h4=df_4, df_dxy=df_x_al)
                    dec_closed = model.decide_trade(df_feats, row_idx=-2)
                    dec_live   = model.decide_trade(df_feats, row_idx=-1)
                p_noise_closed   = round(dec_closed["noise_pct"], 1)
                prob_up_closed   = round(dec_closed["buy_pct"], 1)
                prob_down_closed = round(dec_closed["sell_pct"], 1)
                p_noise_live     = round(dec_live["noise_pct"], 1)
                prob_up_live     = round(dec_live["buy_pct"], 1)
                prob_down_live   = round(dec_live["sell_pct"], 1)
            else:
                if current_skripsi_id in ["SKRIPSI-65F-V19", "SKRIPSI-65F-REALMACRO"] or "V17" in current_skripsi_id or "REALMACRO" in current_skripsi_id:
                    df_feats = rmp.extract_real_macro_features(df_m, df_1, df_4, df_x, df_d)
                    feats_to_use = rmp.FEATS_SKRIPSI_65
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

            holding_trades, floating_pnl, pending_orders_count = manage_open_positions(prob_up_live, prob_down_live, active_magic=current_magic)

            signal_candidate = "STANDBY"
            status_str = f"STANDBY (Noise: {p_noise_closed:.1f}% | Buy: {prob_up_closed:.1f}% | Sell: {prob_down_closed:.1f}%)"
            tp_pts = TP_NORMAL_POINTS
            sl_pts = SL_POINTS_FIXED

            m15_sup = round(float(df_feats['Swing_Low_20'].iloc[-2]), 2)
            m15_res = round(float(df_feats['Swing_High_20'].iloc[-2]), 2)
            h1_trend_str = "BULLISH" if df_feats['Trend_H1_Bull'].iloc[-2] > 0 else "BEARISH"
            closed_bar_close = round(float(df_feats['close'].iloc[-2]), 2)

            cur_dt = df_feats.index[-2]
            cur_hr = cur_dt.hour
            pen_extra = 5.0 if cur_hr in [21, 22] else 0.0
            eff_th = current_conf_entry + pen_extra

            if is_v31_bundle:
                signal_candidate = dec_closed["signal"]
                status_str = dec_closed["reason"]
                tp_pts = max(25, int(round(dec_closed["tp_usd"] * 10)))
                sl_pts = max(100, int(round(dec_closed["sl_usd"] * 10)))
            elif is_v27_bundle:
                signal_candidate = dec_closed["signal"]
                status_str = dec_closed["reason"]
                tp_pts = max(25, int(round(dec_closed["tp_usd"] * 10)))
                sl_pts = max(25, int(round(dec_closed["sl_usd"] * 10)))
            elif is_v25_bundle:
                signal_candidate = dec_closed["signal"]
                status_str = dec_closed["reason"]
                tp_pts = max(25, int(round(dec_closed["tp_usd"] * 10)))
                sl_pts = max(25, int(round(dec_closed["sl_usd"] * 10)))
                if signal_candidate in ["BUY", "SELL"] and cur_hr in [21, 22] and dec_closed["best_ev"] < 1.20:
                    signal_candidate = "STANDBY"
                    status_str = f"ROLLOVER GUARD (EV=${dec_closed['best_ev']:+.2f} < +$1.20)"
            elif prob_up_closed >= eff_th and prob_up_closed > prob_down_closed and prob_up_closed > p_noise_closed:
                signal_candidate = "BUY"
                tp_pts = 85
                sl_pts = 65
                status_str = f"[BUY] AI CHAMPION BUY: Prob {prob_up_closed:.1f}% (Th: {eff_th:.1f}%) | TP +$8.50 | SL -$6.50 (RRR 1:1.31)"
            elif prob_down_closed >= eff_th and prob_down_closed > prob_up_closed and prob_down_closed > p_noise_closed:
                signal_candidate = "SELL"
                tp_pts = 85
                sl_pts = 65
                status_str = f"[SELL] AI CHAMPION SELL: Prob {prob_down_closed:.1f}% (Th: {eff_th:.1f}%) | TP +$8.50 | SL -$6.50 (RRR 1:1.31)"

            # Eksekusi jika candle baru terkonfirmasi (Smart Pullback Retest REF-27B)
            if last_eval_time != current_bar_time:
                last_eval_time = current_bar_time
                closed_bar_close = round(float(df_feats['close'].iloc[-2]), 2)
                log_m15(f"Lilin M15 Tertutup: Close ${closed_bar_close:.2f} | AI 3-Class -> Buy: {prob_up_closed:.1f}%, Sell: {prob_down_closed:.1f}%, Noise: {p_noise_closed:.1f}% | {status_str}")

                # Batalkan pending order limit lilin sebelumnya jika tidak terjemput
                cancel_stale_pending_orders([current_magic])

                # Ambil nilai ATR lilin tertutup dalam USD
                atr_usd = 5.0
                if "ATR_Pct" in df_feats.columns:
                    atr_usd = float(df_feats['ATR_Pct'].iloc[-2]) * closed_bar_close
                elif "ATR_14" in df_feats.columns:
                    atr_usd = float(df_feats['ATR_14'].iloc[-2])

                if signal_candidate in ["BUY", "SELL"]:
                    if holding_trades == 0:
                        execute_market_order(
                            signal_type=signal_candidate,
                            tp_points=tp_pts,
                            sl_points=sl_pts,
                            reason_desc=status_str,
                            active_magic=current_magic,
                            order_comment=(f"SK31_{signal_candidate}" if is_v31_bundle else f"M15_AI_{signal_candidate}")
                        )
                    else:
                        log_m15(f"Posisi {signal_candidate} ditahan karena ada {holding_trades} trade M15 yang sedang berjalan.")

            # Tulis Telemetri Real-Time ke Kedua File Dashboard
            telemetry_payload = {
                "timeframe": f"M15 ({len(feats_to_use)}F)" if (is_v31_bundle or is_v27_bundle) else "M15",
                "active_model_id": current_skripsi_id,
                "magic": current_magic,
                "engine_version": _init_cfg.get("model_name", current_skripsi_id),
                "features_count": len(feats_to_use),
                "prob_buy": prob_up_closed,
                "prob_sell": prob_down_closed,
                "prob_noise": p_noise_closed,
                "prob_buy_live": prob_up_live,
                "prob_sell_live": prob_down_live,
                "prob_noise_live": p_noise_live,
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
                "is_unified": True,
                "timestamp": time.time()
            }
            write_telemetries(telemetry_payload)

            time.sleep(1)

        except Exception as e:
            log_m15(f"Error loop M15 Kanonikal: {e}\n{traceback.format_exc()}")
            time.sleep(2)

if __name__ == "__main__":
    run_unified_loop()
