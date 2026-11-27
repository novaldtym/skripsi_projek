import os, sys, json, py_compile, inspect, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE)

import joblib
import numpy as np
import pandas as pd
import MetaTrader5 as mt5

# 1. Syntax / compile check on all modified production scripts
for rel in [
    "real_macro_pipeline.py",
    "Eksekusi_Otomatis_Trading_Bot.py",
    "Eksekusi_Otomatis_Trading_Bot_M15_PRO.py",
    "Auto_Logger_Forward_Testing.py",
    os.path.join("scratch", "export_models_to_npz.py"),
]:
    py_compile.compile(os.path.join(BASE, rel), doraise=True)
print("[PASS] py_compile succeeded on all 5 production/exporter scripts.")

# 2. Refresh companion .txt & .json artifacts from newly trained .pkl models so zero stale files remain
for stem in ["model_m15_skripsi_65f_real_macro_v19", "model_m15_pro_79f_quant_trader_v23"]:
    clf = joblib.load(os.path.join(BASE, stem + ".pkl"))
    clf.booster_.save_model(os.path.join(BASE, stem + ".txt"))
    with open(os.path.join(BASE, stem + ".json"), "w", encoding="utf-8") as jf:
        json.dump(clf.booster_.dump_model(), jf)
print("[PASS] Refreshed companion .txt and .json model dumps from causal .pkl weights.")

# 3. Blackbox Import & Config Check
import real_macro_pipeline as rmp
import Eksekusi_Otomatis_Trading_Bot as sk_bot
import Eksekusi_Otomatis_Trading_Bot_M15_PRO as pro_bot
import Auto_Logger_Forward_Testing as logger_mod

cfg_sk = sk_bot.get_active_skripsi_config()
cfg_pro = pro_bot.get_active_pro_config()
assert cfg_sk["model_id"] == "SKRIPSI-65F-V19" and cfg_sk["threshold_entry"] == 54.5, cfg_sk
assert cfg_pro["model_id"] == "PRO-79F-V23" and cfg_pro["threshold_entry"] == 54.5, cfg_pro
assert sk_bot.CONF_ENTRY_MIN == 54.5 and pro_bot.CONF_ENTRY_MIN == 54.5
assert pro_bot.SL_POINTS_FIXED == 65.0 and pro_bot.TP_NORMAL_POINTS == 85.0
assert "0.0 < profit < 3.0" not in inspect.getsource(logger_mod)
print(f"[PASS] Bot Configs: SK={cfg_sk['model_id']} TH={cfg_sk['threshold_entry']}% | PRO={cfg_pro['model_id']} TH={cfg_pro['threshold_entry']}% | Logger filter removed.")

# 4. Load production models using actual bot loaders (verifies float64 NativeNumpyLGBMModel)
m_sk = sk_bot.load_canonical_model()
m_pro = pro_bot.load_pro_model()
assert m_sk.threshold.dtype == np.float64 and m_sk.leaf.dtype == np.float64
assert m_pro.threshold.dtype == np.float64 and m_pro.leaf.dtype == np.float64
assert m_sk.n_features_in_ == 65 and m_pro.n_features_in_ == 79

# 5. Live MT5 End-to-End Window Fetch & Closed-Bar Inference Dry Run
mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
sym = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
rm = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 1200)
rh1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 1000)
rh4 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 800)
rd1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_D1, 0, 100)
mt5.symbol_select("DXY", True)
rdxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 1200)
mt5.shutdown()

def to_df(r):
    d = pd.DataFrame(r)
    d['time'] = pd.to_datetime(d['time'], unit='s')
    d.set_index('time', inplace=True)
    return d

df_feats = rmp.extract_real_macro_features(to_df(rm), to_df(rh1), to_df(rh4), to_df(rdxy), to_df(rd1))
v65 = df_feats[rmp.FEATS_SKRIPSI_65].iloc[-2:-1]
v79 = df_feats[rmp.FEATS_REF_23].iloc[-2:-1]
assert not v65.isna().any().any() and not np.isinf(v65.values).any()
assert not v79.isna().any().any() and not np.isinf(v79.values).any()

p_sk_npz = m_sk.predict_proba(v65)[0]
p_sk_pkl = joblib.load(os.path.join(BASE, "model_m15_skripsi_65f_real_macro_v19.pkl")).predict_proba(v65.values)[0]
p_pro_npz = m_pro.predict_proba(v79)[0]
p_pro_pkl = joblib.load(os.path.join(BASE, "model_m15_pro_79f_quant_trader_v23.pkl")).predict_proba(v79.values)[0]

d_sk = float(np.max(np.abs(p_sk_npz - p_sk_pkl)))
d_pro = float(np.max(np.abs(p_pro_npz - p_pro_pkl)))
assert d_sk < 1e-12 and d_pro < 1e-12, f"Live bot NPZ vs PKL diff too high: {d_sk}, {d_pro}"

# Verify UI telemetry columns used by bots
sup = float(df_feats['Swing_Low_20'].iloc[-2])
res = float(df_feats['Swing_High_20'].iloc[-2])
h1_dir = "BULLISH" if df_feats['Trend_H1_Bull'].iloc[-2] > 0 else "BEARISH"
rsi_live = float(df_feats['RSI_14'].iloc[-1])

print(f"[PASS] Live MT5 Dry-Run Bar={df_feats.index[-2]} Close={df_feats['close'].iloc[-2]:.2f} Sup={sup:.2f} Res={res:.2f} H1={h1_dir} RSI={rsi_live:.1f}")
print(f"       Ref19 NPZ Probs=[H={p_sk_npz[0]*100:.2f}%, B={p_sk_npz[1]*100:.2f}%, S={p_sk_npz[2]*100:.2f}%] | PKL diff={d_sk:.2e}")
print(f"       Ref23 NPZ Probs=[H={p_pro_npz[0]*100:.2f}%, B={p_pro_npz[1]*100:.2f}%, S={p_pro_npz[2]*100:.2f}%] | PKL diff={d_pro:.2e}")

