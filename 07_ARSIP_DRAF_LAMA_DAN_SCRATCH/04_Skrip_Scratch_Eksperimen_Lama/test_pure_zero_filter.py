import os
import sys
sys.path.append("d:/SKRIPSI INFORMATIKA")
import pandas as pd
import numpy as np
import ref25_ref26_engine as r25
import joblib

print("==========================================================================================")
print("TESTING: PURE RAW MODEL (ZERO FILTER / TANPA FILTER SAMA SEKALI)")
print("Semua order murni argmax kepintaran model: P_buy > P_sell -> BUY, P_sell > P_buy -> SELL")
print("==========================================================================================")

bundle_skripsi = joblib.load("d:/SKRIPSI INFORMATIKA/model_m15_skripsi_v27.pkl")
bundle_pro     = joblib.load("d:/SKRIPSI INFORMATIKA/model_m15_pro_v28.pkl")

def simulate_pure_zero_filter(df_m15, df_feats, model_bundle, cap_sl=16.0, rr=2.0, friction=0.35, use_fixed_barrier=False, fix_sl=6.5, fix_tp=8.5):
    fcols = model_bundle.feature_cols
    preds = model_bundle.predict_proba(df_feats[fcols])
    pb = preds[:, 1]
    ps = preds[:, 2]
    pn = preds[:, 0]
    
    zsl_b = df_feats["Zone_SL_Buy_USD_V27"].values if "Zone_SL_Buy_USD_V27" in df_feats.columns else df_feats["Zone_SL_Buy_USD"].values
    zsl_s = df_feats["Zone_SL_Sell_USD_V27"].values if "Zone_SL_Sell_USD_V27" in df_feats.columns else df_feats["Zone_SL_Sell_USD"].values
    
    cl = df_m15["close"].values
    hi = df_m15["high"].values
    lo = df_m15["low"].values
    n = len(df_m15)
    
    trades = []
    holding_until = -1
    bal = 500.0
    peak = 500.0
    max_dd = 0.0
    
    for i in range(n - 48):
        if i <= holding_until:
            continue
            
        p_buy = pb[i]
        p_sell = ps[i]
        p_noi = pn[i]
        
        # PURE ARGMAX: Zero filter!
        # Hanya masuk jika probabilitas directional lebih besar dari probabilitas noise dan arah lawannya
        if p_buy > p_sell and p_buy > p_noi:
            dir_sig = 1
        elif p_sell > p_buy and p_sell > p_noi:
            dir_sig = -1
        else:
            continue
            
        side = "BUY" if dir_sig == 1 else "SELL"
        entry_price = cl[i]
        
        if use_fixed_barrier:
            sl_dist = fix_sl
            tp_dist = fix_tp
        else:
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
        bal += pnl
        if bal > peak:
            peak = bal
        dd = peak - bal
        if dd > max_dd:
            max_dd = dd
            
        trades.append({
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
    
    return {
        "total_trades": total_trades,
        "wins": len(wins),
        "losses": len(losses),
        "wr": round(wr, 1),
        "pf": round(pf, 2),
        "pnl": round(tot_pnl, 2),
        "max_dd": round(max_dd, 2)
    }

def prepare_features(df_m15, df_dxy):
    df_h1 = df_m15.resample('1h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    df_h4 = df_m15.resample('4h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    df_dxy_h1 = df_dxy.resample('1h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    df_dxy_h4 = df_dxy.resample('4h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    
    b_all, fcols, zb_all, zs_all, atr_all = r25.extract_ref27_ref28_features(
        df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
    )
    return b_all

# Test on 10 Seeds
print("\n--- 1. UJI PURE ZERO FILTER PADA 10 SEEDS DUMMY SINTETIS ---")
tot_pnl_skr = 0
tot_trades_skr = 0
tot_wins_skr = 0

tot_pnl_pro = 0
tot_trades_pro = 0
tot_wins_pro = 0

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
    
    res_skr = simulate_pure_zero_filter(df_m, df_feats, bundle_skripsi, rr=2.0)
    res_pro = simulate_pure_zero_filter(df_m, df_feats, bundle_pro, rr=2.2)
    
    tot_pnl_skr += res_skr['pnl']
    tot_trades_skr += res_skr['total_trades']
    tot_wins_skr += res_skr['wins']
    
    tot_pnl_pro += res_pro['pnl']
    tot_trades_pro += res_pro['total_trades']
    tot_wins_pro += res_pro['wins']
    
    print(f"Seed #{seed:<4} | Skripsi: {res_skr['total_trades']} trd, WR {res_skr['wr']}%, PnL ${res_skr['pnl']:.2f} | PRO: {res_pro['total_trades']} trd, WR {res_pro['wr']}%, PnL ${res_pro['pnl']:.2f}")

wr_skr_all = (tot_wins_skr / tot_trades_skr) * 100 if tot_trades_skr > 0 else 0
wr_pro_all = (tot_wins_pro / tot_trades_pro) * 100 if tot_trades_pro > 0 else 0

print("-" * 80)
print(f"TOTAL ZERO FILTER SKRIPSI: {tot_trades_skr} trades | WR {wr_skr_all:.1f}% | Net PnL: ${tot_pnl_skr:.2f}")
print(f"TOTAL ZERO FILTER PRO    : {tot_trades_pro} trades | WR {wr_pro_all:.1f}% | Net PnL: ${tot_pnl_pro:.2f}")
