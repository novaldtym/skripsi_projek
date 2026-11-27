import os
import sys
sys.path.append("d:/SKRIPSI INFORMATIKA")
import pandas as pd
import numpy as np
import ref25_ref26_engine as r25
import joblib

bundle_skripsi = joblib.load("d:/SKRIPSI INFORMATIKA/model_m15_skripsi_v27.pkl")
bundle_pro     = joblib.load("d:/SKRIPSI INFORMATIKA/model_m15_pro_v28.pkl")

def simulate_rr(df_m15, df_feats, model_bundle, sl_val=16.0, tp_val=20.0, margin_thr=0.08, friction=0.35):
    fcols = model_bundle.feature_cols
    preds = model_bundle.predict_proba(df_feats[fcols])
    pb = preds[:, 1]
    ps = preds[:, 2]
    
    cl = df_m15["close"].values
    hi = df_m15["high"].values
    lo = df_m15["low"].values
    n = len(df_m15)
    
    trades = []
    holding_until = -1
    
    for i in range(n - 48):
        if i <= holding_until:
            continue
            
        p_buy = pb[i]
        p_sell = ps[i]
        
        dir_sig = 1 if (p_buy - p_sell) >= margin_thr else (-1 if (p_sell - p_buy) >= margin_thr else 0)
        if dir_sig == 0:
            continue
            
        side = "BUY" if dir_sig == 1 else "SELL"
        entry_price = cl[i]
        
        sl_dist = sl_val
        tp_dist = tp_val
        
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
            else:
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
            end_price = cl[min(i + 48, n - 1)]
            raw_diff = (end_price - entry_price) if side == "BUY" else (entry_price - end_price)
            pnl = raw_diff - friction
            outcome = "WIN" if pnl > 0 else "LOSS"
            exit_bar = min(i + 48, n - 1)
            
        holding_until = exit_bar
        trades.append({"pnl": round(pnl, 2), "win": outcome == "WIN"})
        
    wins = [t for t in trades if t["win"]]
    losses = [t for t in trades if not t["win"]]
    total_trades = len(trades)
    wr = len(wins) / total_trades * 100.0 if total_trades > 0 else 0.0
    tot_pnl = sum(t["pnl"] for t in trades)
    return {"total_trades": total_trades, "wr": round(wr, 1), "pnl": round(tot_pnl, 2)}

def prepare_features(df_m15, df_dxy):
    df_h1 = df_m15.resample('1h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    df_h4 = df_m15.resample('4h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    df_dxy_h1 = df_dxy.resample('1h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    df_dxy_h4 = df_dxy.resample('4h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    
    b_all, fcols, zb_all, zs_all, atr_all = r25.extract_ref27_ref28_features(
        df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
    )
    return b_all

print("=== TEST COMPARING R:R (1:1.25 / TP $20 vs 1:2.0 / TP $32) ON 10 SEEDS ===")
res_125_skr = []
res_125_pro = []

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
    
    # R:R 1:1.25 (SL 16, TP 20)
    r_skr = simulate_rr(df_m, df_feats, bundle_skripsi, sl_val=16.0, tp_val=20.0, margin_thr=0.08)
    r_pro = simulate_rr(df_m, df_feats, bundle_pro, sl_val=16.0, tp_val=20.0, margin_thr=0.07)
    
    res_125_skr.append(r_skr)
    res_125_pro.append(r_pro)
    print(f"Seed #{seed} | Skripsi (TP 20): WR {r_skr['wr']}% (${r_skr['pnl']:.2f}) | PRO (TP 20): WR {r_pro['wr']}% (${r_pro['pnl']:.2f})")

tot_pnl_skr = sum(r['pnl'] for r in res_125_skr)
tot_trd_skr = sum(r['total_trades'] for r in res_125_skr)
tot_pnl_pro = sum(r['pnl'] for r in res_125_pro)
tot_trd_pro = sum(r['total_trades'] for r in res_125_pro)
print("-" * 80)
print(f"TOTAL SKRIPSI (TP $20, SL $16): PnL = ${tot_pnl_skr:.2f}")
print(f"TOTAL PRO     (TP $20, SL $16): PnL = ${tot_pnl_pro:.2f}")
