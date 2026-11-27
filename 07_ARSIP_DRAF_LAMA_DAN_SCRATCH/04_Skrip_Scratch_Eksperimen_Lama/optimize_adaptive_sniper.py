"""
OPTIMASI GRID SEARCH ADAPTIVE SNIPER AI:
Mencari kombinasi terbaik:
- Min RRR (1.2, 1.5, 1.8, 2.0, 2.5)
- Confidence Threshold (0.55, 0.58, 0.60, 0.62)
- Min Headroom (jarak ke resisten/support minimal)
- Max Sniper SL (batas kerugian maksimal)
"""

import sys, os
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
if BASE_DIR not in sys.path: sys.path.insert(0, BASE_DIR)
SCRATCH_DIR = os.path.join(BASE_DIR, "scratch")
if SCRATCH_DIR not in sys.path: sys.path.insert(0, SCRATCH_DIR)

if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
import joblib

from generate_realistic_synthetic_xauusd import generate_synthetic_xauusd_market
from canonical_65_pipeline import extract_canonical_65_features, CANONICAL_65
from benchmark_adaptive_vs_fixed_on_synthetic import run_simulation

def run_adaptive_grid():
    print("Membangkitkan 3.000 Candle Sintetis XAUUSD...")
    df_m15, df_h1, df_h4, df_d1, df_dxy = generate_synthetic_xauusd_market(3000, 4015.0, seed=202)
    df_feats = extract_canonical_65_features(df_m15, df_h1, df_h4, df_dxy, df_d1)
    
    df_m15['Swing_High_20'] = df_feats['Swing_High_20']
    df_m15['Swing_Low_20']  = df_feats['Swing_Low_20']
    df_m15['ATR_14']        = df_feats['ATR_14']
    
    model = joblib.load("model_m15_canonical_65.pkl")
    X = df_feats[CANONICAL_65].fillna(0).values
    probs = model.predict_proba(X)
    
    signals_df = pd.DataFrame({
        'prob_noise': probs[:, 0],
        'prob_buy': probs[:, 1],
        'prob_sell': probs[:, 2]
    })
    
    # Baseline Fixed
    base_res = run_simulation(df_m15, signals_df, mode='fixed', conf_thresh=0.58)
    print(f"\n[BASELINE FIXED TP 8.5 / SL 6.5 | Conf 0.58]")
    print(f"Trades: {base_res['total_trades']} | WR: {base_res['win_rate']}% | PF: {base_res['profit_factor']} | MaxDD: ${base_res['max_dd']} | Net PnL: ${base_res['net_pnl']}\n")
    
    results = []
    
    for conf in [0.55, 0.58, 0.60]:
        for rrr in [1.2, 1.4, 1.6, 1.8, 2.0, 2.2]:
            res = run_simulation(df_m15, signals_df, mode='adaptive', min_rrr=rrr, conf_thresh=conf)
            results.append({
                'conf_thresh': conf,
                'min_rrr': rrr,
                'trades': res['total_trades'],
                'win_rate': res['win_rate'],
                'profit_factor': res['profit_factor'],
                'max_dd': res['max_dd'],
                'net_pnl': res['net_pnl'],
                'avg_win': res['avg_win'],
                'avg_loss': res['avg_loss']
            })
            
    df_res = pd.DataFrame(results)
    df_res = df_res.sort_values(by='net_pnl', ascending=False)
    
    print("=" * 95)
    print("🏆 TOP 10 KONFIGURASI ADAPTIVE SNIPER AI:")
    print("=" * 95)
    print(df_res.head(10).to_string(index=False))
    
    df_res.to_csv("scratch/grid_search_adaptive_results.csv", index=False)
    print("\n📁 Hasil lengkap tersimpan di scratch/grid_search_adaptive_results.csv")

if __name__ == '__main__':
    run_adaptive_grid()
