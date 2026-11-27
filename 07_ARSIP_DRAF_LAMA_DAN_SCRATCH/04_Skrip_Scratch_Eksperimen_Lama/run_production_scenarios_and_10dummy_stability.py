import os
import sys
sys.path.append("d:/SKRIPSI INFORMATIKA")
import pandas as pd
import numpy as np
import ref25_ref26_engine as r25
import joblib
import json

print("==========================================================================================")
print("AUDIT KESTABILAN RESMI MODEL PRODUKSI (DYNAMIC ZONE-SL CAP $16, DIRECTIONAL MTF, RR 2.0/2.2)")
print("==========================================================================================")

# Load production models
bundle_skripsi = joblib.load("d:/SKRIPSI INFORMATIKA/model_m15_skripsi_v27.pkl")
bundle_pro     = joblib.load("d:/SKRIPSI INFORMATIKA/model_m15_pro_v28.pkl")

# Simulation Engine Function
def simulate_production_execution(df_m15, df_feats, model_bundle, margin_thr=0.08, gk_min=0.70, rr=2.0, cap_sl=16.0, friction=0.35):
    fcols = model_bundle.feature_cols
    preds = model_bundle.predict_proba(df_feats[fcols])
    pb = preds[:, 1]
    ps = preds[:, 2]
    pn = preds[:, 0]
    
    gk_vol = df_feats["GK_Vol_Ratio"].values if "GK_Vol_Ratio" in df_feats.columns else np.ones(len(df_feats))
    zsl_b = df_feats["Zone_SL_Buy_USD_V27"].values if "Zone_SL_Buy_USD_V27" in df_feats.columns else df_feats["Zone_SL_Buy_USD"].values
    zsl_s = df_feats["Zone_SL_Sell_USD_V27"].values if "Zone_SL_Sell_USD_V27" in df_feats.columns else df_feats["Zone_SL_Sell_USD"].values
    
    cl = df_m15["close"].values
    hi = df_m15["high"].values
    lo = df_m15["low"].values
    n = len(df_m15)
    
    trades = []
    holding_until = -1
    bal = 500.0
    equity = 500.0
    peak = 500.0
    max_dd = 0.0
    
    for i in range(n - 48):
        if i <= holding_until:
            continue
            
        p_buy = pb[i]
        p_sell = ps[i]
        gk = gk_vol[i]
        
        # Check Gate
        if gk < gk_min:
            continue
            
        dir_sig = 1 if (p_buy - p_sell) >= margin_thr else (-1 if (p_sell - p_buy) >= margin_thr else 0)
        if dir_sig == 0:
            continue
            
        side = "BUY" if dir_sig == 1 else "SELL"
        entry_price = cl[i]
        
        # Capped SL and Dynamic TP
        raw_sl = zsl_b[i] if dir_sig == 1 else zsl_s[i]
        sl_dist = min(raw_sl, cap_sl)
        tp_dist = sl_dist * rr
        
        sl_price = entry_price - sl_dist if dir_sig == 1 else entry_price + sl_dist
        tp_price = entry_price + tp_dist if dir_sig == 1 else entry_price - tp_dist
        
        outcome = None
        exit_bar = i + 48
        pnl = 0.0
        
        for k in range(i + 1, min(i + 49, n)):
            c_hi = hi[k]
            c_lo = lo[k]
            
            if side == "BUY":
                if c_lo <= sl_price:
                    outcome = "LOSS"
                    exit_bar = k
                    pnl = -sl_dist - friction
                    break
                elif c_hi >= tp_price:
                    outcome = "WIN"
                    exit_bar = k
                    pnl = tp_dist - friction
                    break
            else: # SELL
                if c_hi >= sl_price:
                    outcome = "LOSS"
                    exit_bar = k
                    pnl = -sl_dist - friction
                    break
                elif c_lo <= tp_price:
                    outcome = "WIN"
                    exit_bar = k
                    pnl = tp_dist - friction
                    break
                    
        if outcome is None:
            # Time exit at bar 48
            end_price = cl[min(i + 48, n - 1)]
            raw_diff = (end_price - entry_price) if side == "BUY" else (entry_price - end_price)
            pnl = raw_diff - friction
            outcome = "WIN" if pnl > 0 else "LOSS"
            exit_bar = min(i + 48, n - 1)
            
        holding_until = exit_bar
        bal += pnl
        if bal > peak:
            peak = bal
        dd = peak - bal
        if dd > max_dd:
            max_dd = dd
            
        trades.append({
            "entry_bar": i,
            "exit_bar": exit_bar,
            "side": side,
            "outcome": outcome,
            "pnl": round(pnl, 2),
            "sl_dist": round(sl_dist, 2),
            "tp_dist": round(tp_dist, 2)
        })
        
    wins = [t for t in trades if t["pnl"] > 0]
    losses = [t for t in trades if t["pnl"] <= 0]
    total_trades = len(trades)
    wr = len(wins) / total_trades * 100.0 if total_trades > 0 else 0.0
    tot_pnl = sum(t["pnl"] for t in trades)
    gross_profit = sum(t["pnl"] for t in wins)
    gross_loss = abs(sum(t["pnl"] for t in losses))
    pf = gross_profit / gross_loss if gross_loss > 0 else 99.0
    rwl = len(wins) / len(losses) if len(losses) > 0 else 99.0
    
    return {
        "total_trades": total_trades,
        "wins": len(wins),
        "losses": len(losses),
        "wr": round(wr, 1),
        "rwl": round(rwl, 2),
        "pf": round(pf, 2),
        "pnl": round(tot_pnl, 2),
        "max_dd": round(max_dd, 2),
        "trades": trades
    }

# Function to prepare features from M15 data
def prepare_features(df_m15, df_dxy):
    df_h1 = df_m15.resample('1h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    df_h4 = df_m15.resample('4h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    df_dxy_h1 = df_dxy.resample('1h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    df_dxy_h4 = df_dxy.resample('4h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    
    b_all, fcols, zb_all, zs_all, atr_all = r25.extract_ref27_ref28_features(
        df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
    )
    return b_all

# ==============================================================================
# PART 1: 10 SEED DUMMY SINTETIS (60.000 LILIN M15 / ~2.5 TAHUN BURSA)
# ==============================================================================
print("\n[PART 1] Menjalankan Uji Kestabilan pada 10 Dataset Sintetis (Seed 101 - 110)...")
results_10seeds_skripsi = []
results_10seeds_pro = []

for seed in range(101, 111):
    fpath = rf"d:\SKRIPSI INFORMATIKA\data_synthetic_10x\DATA_SYNTHETIC_QUARTER_3M_SEED_{seed}.csv"
    if not os.path.exists(fpath):
        continue
    df = pd.read_csv(fpath)
    df['time'] = pd.to_datetime(df['time'])
    df = df.set_index('time')
    
    df_m = df[['open', 'high', 'low', 'close', 'tick_volume']].copy()
    df_dxy = pd.DataFrame({
        'open': df['dxy_open'], 'high': df['dxy_high'], 'low': df['dxy_low'], 'close': df['dxy_close'], 'tick_volume': df['dxy_volume']
    }, index=df.index)
    
    df_feats = prepare_features(df_m, df_dxy)
    
    # Skripsi Production: margin 0.08, GK 0.70, RR 2.0, Cap SL 16.0
    res_skr = simulate_production_execution(df_m, df_feats, bundle_skripsi, margin_thr=0.08, gk_min=0.70, rr=2.0, cap_sl=16.0)
    res_skr["seed"] = f"Seed #{seed}"
    results_10seeds_skripsi.append(res_skr)
    
    # PRO Production: margin 0.07, GK 0.00, RR 2.2, Cap SL 16.0
    res_pro = simulate_production_execution(df_m, df_feats, bundle_pro, margin_thr=0.07, gk_min=0.00, rr=2.2, cap_sl=16.0)
    res_pro["seed"] = f"Seed #{seed}"
    results_10seeds_pro.append(res_pro)
    
    print(f"  -> Selesai Seed #{seed} | Skripsi PnL: +${res_skr['pnl']:.2f} (WR: {res_skr['wr']}%) | PRO PnL: +${res_pro['pnl']:.2f} (WR: {res_pro['wr']}%)")

# ==============================================================================
# PART 2: 5 EXTREME STRESS SCENARIOS
# ==============================================================================
print("\n[PART 2] Menjalankan Uji 5 Skenario Stres Ekstrim...")

def generate_stress_scenario(regime="bull_rally", n_bars=3000, base_price=3800.0):
    np.random.seed(42)
    dates = pd.date_range("2026-01-01", periods=n_bars, freq="15min")
    prices = [base_price]
    dxy_prices = [104.0]
    
    for i in range(1, n_bars):
        if regime == "bull_rally": # Tren naik agresif +$500
            drift = 0.18 + np.random.normal(0, 1.2)
            dxy_drift = -0.001 + np.random.normal(0, 0.02)
        elif regime == "black_swan_crash": # Kejatuhan vertikal -$350 dalam 300 bar
            if i < 400:
                drift = 0.0 + np.random.normal(0, 1.0)
            elif i < 900: # Crash stage
                drift = -0.70 + np.random.normal(0, 2.5) # Vertikal jatuh deras
            else:
                drift = 0.10 + np.random.normal(0, 1.5) # Pantulan dasar
            dxy_drift = 0.001 + np.random.normal(0, 0.03)
        elif regime == "deep_sideways_chop": # Range ketat $30 dengan noise tinggi & fakeout
            cycle = np.sin(i / 15.0) * 12.0
            noise = np.random.normal(0, 2.0)
            drift = (cycle - (prices[-1] - base_price)) * 0.05 + noise
            dxy_drift = np.random.normal(0, 0.01)
        elif regime == "violent_whipsaw": # Ayunan brutal +/- $40 bolak balik
            cycle = np.sin(i / 8.0) * 35.0
            drift = (cycle - (prices[-1] - base_price)) * 0.10 + np.random.normal(0, 4.0)
            dxy_drift = np.random.normal(0, 0.04)
        elif regime == "normal_cycle": # Siklus wajar
            drift = np.sin(i / 40.0) * 1.5 + np.random.normal(0, 1.5)
            dxy_drift = -0.0005 * drift + np.random.normal(0, 0.02)
            
        new_px = max(prices[-1] + drift, 1000.0)
        prices.append(new_px)
        new_dxy = max(dxy_prices[-1] + dxy_drift, 80.0)
        dxy_prices.append(new_dxy)
        
    prices = np.array(prices)
    highs = prices + np.abs(np.random.normal(1.2, 0.8, n_bars))
    lows  = prices - np.abs(np.random.normal(1.2, 0.8, n_bars))
    opens = prices - np.random.normal(0, 0.6, n_bars)
    vols  = np.random.randint(200, 1500, n_bars)
    
    dxy_px = np.array(dxy_prices)
    dxy_highs = dxy_px + np.abs(np.random.normal(0.02, 0.01, n_bars))
    dxy_lows  = dxy_px - np.abs(np.random.normal(0.02, 0.01, n_bars))
    dxy_opens = dxy_px - np.random.normal(0, 0.01, n_bars)
    dxy_vols  = np.random.randint(100, 500, n_bars)
    
    df_m = pd.DataFrame({
        'open': opens, 'high': highs, 'low': lows, 'close': prices, 'tick_volume': vols
    }, index=dates)
    
    df_dxy = pd.DataFrame({
        'open': dxy_opens, 'high': dxy_highs, 'low': dxy_lows, 'close': dxy_px, 'tick_volume': dxy_vols
    }, index=dates)
    
    return df_m, df_dxy

stress_scenarios = [
    ("Skenario 1: Bull Supercycle Rally", "bull_rally"),
    ("Skenario 2: Black Swan Waterfall Crash", "black_swan_crash"),
    ("Skenario 3: Deep Sideways Chop", "deep_sideways_chop"),
    ("Skenario 4: Violent Whipsaw Fakeout", "violent_whipsaw"),
    ("Skenario 5: Normal Multi-Regime Cycle", "normal_cycle")
]

results_stress_skripsi = []
results_stress_pro = []

for sc_name, sc_regime in stress_scenarios:
    df_m, df_dxy = generate_stress_scenario(regime=sc_regime, n_bars=3500)
    df_feats = prepare_features(df_m, df_dxy)
    
    res_skr = simulate_production_execution(df_m, df_feats, bundle_skripsi, margin_thr=0.08, gk_min=0.70, rr=2.0, cap_sl=16.0)
    res_skr["scenario"] = sc_name
    results_stress_skripsi.append(res_skr)
    
    res_pro = simulate_production_execution(df_m, df_feats, bundle_pro, margin_thr=0.07, gk_min=0.00, rr=2.2, cap_sl=16.0)
    res_pro["scenario"] = sc_name
    results_stress_pro.append(res_pro)
    
    print(f"  -> Selesai {sc_name} | Skripsi PnL: +${res_skr['pnl']:.2f} (WR: {res_skr['wr']}%) | PRO PnL: +${res_pro['pnl']:.2f} (WR: {res_pro['wr']}%)")

# Save summary to JSON
out_data = {
    "10_seeds_skripsi": results_10seeds_skripsi,
    "10_seeds_pro": results_10seeds_pro,
    "stress_skripsi": results_stress_skripsi,
    "stress_pro": results_stress_pro
}

with open("d:/SKRIPSI INFORMATIKA/scratch/production_stability_audit_results.json", "w") as f:
    json.dump(out_data, f, indent=2)

print("\n[SUKSES] Seluruh pengujian kestabilan produksi tuntas!")
