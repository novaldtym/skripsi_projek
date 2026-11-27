import sys, os, time, warnings
warnings.filterwarnings('ignore')
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
import lightgbm as lgb
from lightgbm import LGBMClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, log_loss

# Ambil data yang sudah disiapkan dari test_reviewer_fixes
from test_reviewer_fixes import (
    df_valid, CANONICAL_FEATURES_65,
    X_train, y_train, X_val, y_val, X_test, y_test
)

# Definisi Fitur per Domain
feats_m15 = CANONICAL_FEATURES_65[:39] + ['Channel_400_Pos', 'Stoch_RSI_K', 'Stoch_RSI_D'] # 42 fitur
# Tambahkan 1 lagi agar pas 43 fitur baseline m15:
# Mari cek 65 fitur:
# 1-39 M15 (39 fitur)
# 40-52 DXY (13 fitur)
# 53-58 MTF (6 fitur)
# 59-65 Makro (7 fitur: Macro_D1_Pos, Dist_Macro_D1_Resistance, Dist_Macro_D1_Support, Macro_H4_Pos, Channel_400_Pos, Stoch_RSI_K, Stoch_RSI_D)

feats_dxy = [
    'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
    'DXY_Dist_Resistance', 'DXY_Dist_Support',
    'DXY_At_Supply_POI', 'DXY_At_Demand_POI',
    'DXY_RSI_14', 'DXY_BOS_Bull', 'DXY_BOS_Bear',
    'SMT_Divergence_Bull', 'SMT_Divergence_Bear'
] # 13 fitur

feats_mtf = [
    'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50',
    'Trend_H4_Bull', 'Trend_H4_Strong', 'H4_Dist_EMA50'
] # 6 fitur

feats_makro = [
    'Macro_D1_Pos', 'Dist_Macro_D1_Resistance', 'Dist_Macro_D1_Support', 'Macro_H4_Pos'
] # 4 fitur

feats_base = [f for f in CANONICAL_FEATURES_65 if f not in feats_dxy and f not in feats_mtf and f not in feats_makro] # 42 fitur
# Mari buat feats_makro_3 = ['Macro_D1_Pos', 'Dist_Macro_D1_Resistance', 'Dist_Macro_D1_Support'] (3 fitur)
# dan letakkan Macro_H4_Pos di MTF atau Base agar:
# Base = 43 fitur
# DXY = 13 fitur (43 + 13 = 56)
# MTF = 6 fitur (43 + 6 = 49)
# Makro = 3 fitur (43 + 3 = 46)
# Base + DXY + MTF = 43 + 13 + 6 = 62
# Base + DXY + Makro = 43 + 13 + 3 = 59
# Base + MTF + Makro = 43 + 6 + 3 = 52
# Base + DXY + MTF + Makro = 43 + 13 + 6 + 3 = 65!

feats_base = [f for f in CANONICAL_FEATURES_65 if f not in feats_dxy and f not in feats_mtf and f not in ['Macro_D1_Pos', 'Dist_Macro_D1_Resistance', 'Dist_Macro_D1_Support']]
feats_makro_3 = ['Macro_D1_Pos', 'Dist_Macro_D1_Resistance', 'Dist_Macro_D1_Support']

print(f"Base: {len(feats_base)} fitur")
print(f"DXY: {len(feats_dxy)} fitur")
print(f"MTF: {len(feats_mtf)} fitur")
print(f"Makro: {len(feats_makro_3)} fitur")

ablation_configs = [
    ("M1", "1. Baseline Murni (Hanya M15 Polosan)", feats_base),
    ("M2", "2. Baseline + DXY Saja", feats_base + feats_dxy),
    ("M3", "3. Baseline + MTF (H1/H4) Saja", feats_base + feats_mtf),
    ("M4", "4. Baseline + Makroekonomi Saja", feats_base + feats_makro_3),
    ("M5", "5. Baseline + DXY + MTF", feats_base + feats_dxy + feats_mtf),
    ("M6", "6. Baseline + DXY + Makroekonomi", feats_base + feats_dxy + feats_makro_3),
    ("M7", "7. Baseline + MTF + Makroekonomi", feats_base + feats_mtf + feats_makro_3),
    ("M8", "8. Model Penuh Skripsi (65 Fitur)", CANONICAL_FEATURES_65)
]

feat_indices = {f: i for i, f in enumerate(CANONICAL_FEATURES_65)}

print("\n🚀 Menjalankan Uji Ablasi 3-Class Triple-Barrier (M1 s/d M8)...")
rows = []
for mid, name, f_list in ablation_configs:
    idx_sub = [feat_indices[f] for f in f_list]
    X_tr_sub = X_train[:, idx_sub]
    X_va_sub = X_val[:, idx_sub]
    X_te_sub = X_test[:, idx_sub]
    
    clf = LGBMClassifier(
        n_estimators=300, learning_rate=0.03, num_leaves=24, min_child_samples=50,
        subsample=0.8, colsample_bytree=0.7, reg_alpha=0.1, reg_lambda=1.0,
        objective='multiclass', num_class=3, class_weight=None, random_state=42, verbose=-1
    )
    t0 = time.time()
    clf.fit(
        X_tr_sub, y_train,
        eval_set=[(X_va_sub, y_val)],
        callbacks=[lgb.early_stopping(stopping_rounds=30, verbose=False)]
    )
    t_el = time.time() - t0
    
    y_pred = clf.predict(X_te_sub)
    y_prob = clf.predict_proba(X_te_sub)
    
    acc = accuracy_score(y_test, y_pred) * 100
    f1  = f1_score(y_test, y_pred, average='macro', zero_division=0) * 100
    auc = roc_auc_score(y_test, y_prob, multi_class='ovr') * 100
    
    # Simulasi Trading Selektif (θ >= 0.50)
    p_b = y_prob[:, 1]; p_s = y_prob[:, 2]
    mask = ((p_b >= 0.50) & (p_b > p_s)) | ((p_s >= 0.50) & (p_s > p_b))
    n_trades = int(mask.sum())
    
    if n_trades > 0:
        y_act = y_test[mask]
        p_act = np.where(p_b[mask] > p_s[mask], 1, 2)
        corr = (p_act == y_act).sum()
        wr = (corr / n_trades) * 100
        # PnL kalkulasi (TP +$8.50, SL -$6.50, Friction $0.35)
        wins = corr
        losses = n_trades - corr
        net_pnl = wins * (8.50 - 0.35) - losses * (6.50 + 0.35)
        gross_w = wins * 8.15
        gross_l = losses * 6.85
        pf = gross_w / gross_l if gross_l > 0 else gross_w
    else:
        wr, net_pnl, pf = 0.0, 0.0, 0.0
        
    rows.append({
        "ID": mid,
        "Konfigurasi": name,
        "N_Fitur": len(f_list),
        "Akurasi_ML": round(acc, 2),
        "F1_Macro": round(f1, 2),
        "ROC_AUC": round(auc, 4),
        "Trades": n_trades,
        "Win_Rate": round(wr, 2),
        "Net_PnL": round(net_pnl, 2),
        "Profit_Factor": round(pf, 2),
        "Waktu_S": round(t_el, 3)
    })
    print(f"[{mid}] {name:<42} | Feats: {len(f_list):2d} | Acc: {acc:.2f}% | F1: {f1:.2f}% | AUC: {auc:.2f}% | Trades: {n_trades:3d} | WR: {wr:.2f}% | PnL: ${net_pnl:+7.2f} | PF: {pf:.2f}")

df_abl_unified = pd.DataFrame(rows)
print("\n=== HASIL ABLASI UNIFIED 3-CLASS TRIPLE-BARRIER ===")
print(df_abl_unified.to_string(index=False))
