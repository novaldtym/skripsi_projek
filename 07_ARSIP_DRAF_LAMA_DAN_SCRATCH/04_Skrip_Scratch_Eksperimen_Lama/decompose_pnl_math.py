import os, sys, warnings
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)

import numpy as np
import pandas as pd
import joblib

# Mari kita jalankan simulasi dan ambil daftar lengkap trade outcomes
import MetaTrader5 as mt5
import ref25_ref26_engine as eng

m_pro = joblib.load("model_m15_pro_v27.pkl")

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15_raw = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 45000))
df_h1_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 25000))
df_h4_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 10000))
df_dxy_m15 = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_M15, 0, 45000))
df_dxy_h1  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H1,  0, 25000))
df_dxy_h4  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H4,  0, 10000))
mt5.shutdown()

df_m15 = df_m15_raw[df_m15_raw.index <= df_m15_raw.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], df_dxy_m15.index[0])]
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy_m15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

b_all, fcols, zb_all, zs_all, atr_all = eng.extract_ref27_ref28_features(
    df_m15, df_h1=df_h1_raw, df_h4=df_h4_raw,
    df_dxy=dxy_al, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
)

mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
zb = zb_all[mid24_i:].copy()
zs = zs_all[mid24_i:].copy()
atr_u = atr_all[mid24_i:].copy()

n_total = len(b)
oo_i = n_total - 5000
te_oos = np.arange(oo_i, n_total)
cl_all = b["close"].values.astype(float)
hi_all = b["high"].values.astype(float)
lo_all = b["low"].values.astype(float)

df_oos = b.iloc[te_oos]
X_te = df_oos[fcols].values
probs_te = m_pro.predict_proba(X_te)
p_buy_te = probs_te[:, 1]
p_sell_te = probs_te[:, 2]

def run_sim(regime_mode):
    H_MAX = 48
    trades = []
    i = 0
    last_loss_side = None
    last_loss_idx = -9999
    
    while i < len(te_oos) - H_MAX:
        idx_global = te_oos[i]
        pb = p_buy_te[i]
        ps = p_sell_te[i]
        margin = abs(pb - ps)
        
        s = 0
        if (pb - ps) >= 0.07:
            s = 1
        elif (ps - pb) >= 0.07:
            s = -1
            
        if s != 0:
            if last_loss_side == s and (i - last_loss_idx < 14):
                i += 1
                continue
                
            c0 = cl_all[idx_global]
            sl_u = zb[idx_global] if s == 1 else zs[idx_global]
            recent_range = np.max(hi_all[idx_global-16:idx_global]) - np.min(lo_all[idx_global-16:idx_global])
            is_expanding_trend = (recent_range >= 18.0) and (margin >= 0.12)
            
            if regime_mode == 'STATIC_BASELINE':
                tp_u = sl_u * 2.2
                use_trail = False
            elif regime_mode == 'SMART_REGIME_ADAPTIVE':
                if is_expanding_trend:
                    tp_u = max(sl_u * 2.2, 22.0)
                    use_trail = False
                else:
                    tp_u = min(12.0, max(8.0, recent_range * 0.70))
                    use_trail = True
                    trail_trig = 7.5
                    trail_dist = 3.5

            outcome = 0.0
            dur = H_MAX
            peak_f = 0.0
            curr_sl_dist = -sl_u
            is_trail_act = False
            
            for k in range(1, H_MAX + 1):
                cur_hi = hi_all[idx_global + k]
                cur_lo = lo_all[idx_global + k]
                fav_move = (cur_hi - c0) if s == 1 else (c0 - cur_lo)
                adv_move = (cur_lo - c0) if s == 1 else (c0 - cur_hi)
                
                if fav_move > peak_f:
                    peak_f = fav_move
                    
                if regime_mode == 'SMART_REGIME_ADAPTIVE' and not is_expanding_trend:
                    if not is_trail_act and peak_f >= trail_trig:
                        is_trail_act = True
                        curr_sl_dist = max(curr_sl_dist, peak_f - trail_dist)
                    elif is_trail_act:
                        new_sl = peak_f - trail_dist
                        if new_sl > curr_sl_dist:
                            curr_sl_dist = new_sl
                            
                if fav_move >= tp_u:
                    outcome = tp_u
                    dur = k
                    break
                    
                if adv_move <= curr_sl_dist:
                    outcome = curr_sl_dist
                    dur = k
                    break
                    
            if dur == H_MAX and outcome == 0.0:
                c_end = cl_all[idx_global + H_MAX]
                outcome = (c_end - c0) if s == 1 else (c0 - c_end)
                
            is_win = outcome > 0
            if not is_win:
                last_loss_side = s
                last_loss_idx = i
            else:
                last_loss_side = None
                
            trades.append(outcome)
            i += max(1, dur)
        else:
            i += 1
    return np.array(trades)

t_base = run_sim('STATIC_BASELINE')
t_smart = run_sim('SMART_REGIME_ADAPTIVE')

def stats(t, name):
    w = t[t > 0]
    l = t[t <= 0]
    print(f"\n--- {name} ---")
    print(f"Total Trade: {len(t)}")
    print(f"Win Count: {len(w)} | Loss Count: {len(l)}")
    print(f"Win Rate: {len(w)/len(t)*100:.2f}%")
    print(f"Gross Profit: ${w.sum():.2f}")
    print(f"Gross Loss: ${abs(l.sum()):.2f}")
    print(f"Net PnL: ${t.sum():.2f}")
    print(f"Avg Win: ${w.mean():.2f}")
    print(f"Avg Loss: ${abs(l.mean()):.2f}")
    print(f"Payoff Ratio (Avg Win / Avg Loss): {w.mean() / abs(l.mean()):.2f}x")
    print(f"Kategori Win: <$6: {(w < 6).sum()}, $6-$12: {((w>=6)&(w<12)).sum()}, $12-$20: {((w>=12)&(w<20)).sum()}, >=$20: {(w>=20).sum()}")

stats(t_base, "BASELINE KAKU (FIXED TP $20)")
stats(t_smart, "SMART REGIME-ADAPTIVE (DENGAN TRAIL DI SIDEWAYS)")
