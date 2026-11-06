import os
import sys
sys.path.insert(0, r'd:\SKRIPSI INFORMATIKA')
import pandas as pd
import numpy as np
import joblib
import MetaTrader5 as mt5
from datetime import datetime, timedelta

from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65

mt5.initialize()
SYMBOL = "XAUUSD"

# Ambil 59 trades dari Excel
excel_path = 'Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx'
df_trades = pd.read_excel(excel_path, sheet_name='Trade Log Skripsi 65F (v5.2)')
model = joblib.load('model_m15_zone_integrated_50.pkl')

print("="*100)
print(f"REPLAY & AUDIT FORENSIK MODEL SKRIPSI 65F PADA SELURUH {len(df_trades)} LIVE TRADES")
print("="*100)

# Check cumulative performance breakdown:
# Phase 1: Trades 1 to 35 (Peak Performance)
# Phase 2: Trades 36 to 51 (Chop/Consolidation)
# Phase 3: Trades 52 to 59 (Parabolic Loss Streak)

p1 = df_trades.iloc[:35]
p2 = df_trades.iloc[35:51]
p3 = df_trades.iloc[51:59]

def get_stats(df_sub, label):
    n = len(df_sub)
    w = len(df_sub[df_sub['Hasil'] == 'WIN'])
    l = len(df_sub[df_sub['Hasil'] == 'LOSS'])
    pnl = df_sub['Profit ($ USD)'].sum()
    wr = (w / (w + l) * 100) if (w + l) > 0 else 0
    return {
        'Fase': label,
        'Jumlah Trade': n,
        'Win': w,
        'Loss': l,
        'Win Rate (%)': round(wr, 1),
        'Net PnL ($)': round(pnl, 2),
        'Win/Loss Ratio': round(w / max(1, l), 2)
    }

summary = [
    get_stats(p1, "Fase 1: Trade #1 - #35 (Normal / Sideways Market)"),
    get_stats(p2, "Fase 2: Trade #36 - #51 (Konsolidasi & Transisi)"),
    get_stats(p3, "Fase 3: Trade #52 - #59 (Parabolic Bull Breakout Malam Ini)"),
    get_stats(df_trades, "TOTAL 59 TRADES FORWARD TEST")
]

print(pd.DataFrame(summary).to_string(index=False))

# Analisis SHAP / Feature Importance dari Model 65F
print("\n" + "="*100)
print("TOP 15 FITUR PALING BERPENGARUH DI MODEL 65F SKRIPSI (FEATURE IMPORTANCE)")
print("="*100)
importances = model.feature_importances_
df_imp = pd.DataFrame({
    'Feature': FEATURES_65,
    'Importance': importances
}).sort_values('Importance', ascending=False)
print(df_imp.head(20).to_string(index=False))

# Analisis Arah Trade di Fase 3 (Trade 52 - 59)
print("\n" + "="*100)
print("ANALISIS ARAH TRADE DI FASE 3:")
print("Semua Trade 52-59:", df_trades.iloc[51:59]['Tipe'].value_counts().to_dict())
print("Kondisi Market: Naik dari 4007 ke 4060 (+530 pips)")
print("Keputusan Model: 100% SELL (Counter-Trend Fighting the Trend)")
print("="*100)

mt5.shutdown()
