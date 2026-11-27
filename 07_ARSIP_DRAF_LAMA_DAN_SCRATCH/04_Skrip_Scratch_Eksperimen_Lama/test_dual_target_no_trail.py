import os, sys, warnings
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
import joblib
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

def run_dual_target_sim(tp_trend=22.0, tp_sideways=14.0, bep_trig=8.5):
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
        
        s = 1 if (pb - ps) >= 0.07 else (-1 if (ps - pb) >= 0.07 else 0)
        if s != 0:
            if last_loss_side == s and (i - last_loss_idx < 14):
                i += 1
                continue
                
            c0 = cl_all[idx_global]
            sl_u = zb[idx_global] if s == 1 else zs[idx_global]
            recent_range = np.max(hi_all[idx_global-16:idx_global]) - np.min(lo_all[idx_global-16:idx_global])
            is_trend = (recent_range >= 18.0) and (margin >= 0.12)
            
            # Dual Fixed Target (TANPA TRAILING SHAKEOUT)
            tp_u = tp_trend if is_trend else tp_sideways
            
            outcome = 0.0
            dur = H_MAX
            peak_f = 0.0
            curr_sl_dist = -sl_u
            
            for k in range(1, H_MAX + 1):
                cur_hi = hi_all[idx_global + k]
                cur_lo = lo_all[idx_global + k]
                fav_move = (cur_hi - c0) if s == 1 else (c0 - cur_lo)
                adv_move = (cur_lo - c0) if s == 1 else (c0 - cur_hi)
                
                if fav_move > peak_f:
                    peak_f = fav_move
                    
                # Kunci BEP (+0.50) HANYA di sideways jika floating >= bep_trig
                if not is_trend and peak_f >= bep_trig:
                    curr_sl_dist = max(curr_sl_dist, 0.50)
                elif is_trend and peak_f >= 14.0:
                    curr_sl_dist = max(curr_sl_dist, 1.0)
                    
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
            
    t = np.array(trades)
    w = t[t > 0]
    l = t[t <= 0]
    wr = len(w) / len(t) * 100
    cum = pd.Series(t).cumsum()
    dd = (cum.cummax() - cum).max()
    gw = w.sum()
    gl = abs(l.sum())
    pf = gw / gl if gl > 0 else 99.0
    return len(t), len(w), len(l), round(wr, 2), round(t.sum(), 2), round(pf, 2), round(dd, 2), round(w.mean(), 2), round(abs(l.mean()), 2)

print("\nPENGUJIAN DUAL FIXED TARGET BERBASIS REGIME (TANPA TRAILING STOP MEBET):")
res_list = []
for tp_t in [20.0, 22.0, 24.0]:
    for tp_s in [12.0, 14.0, 16.0]:
        n, w, l, wr, pnl, pf, dd, avg_w, avg_l = run_dual_target_sim(tp_trend=tp_t, tp_sideways=tp_s, bep_trig=8.5)
        res_list.append({
            'TP Tren': tp_t, 'TP Sideways': tp_s, 'Trades': n, 'Win': w, 'Loss': l, 'WR (%)': wr, 'Net PnL ($)': pnl, 'PF': pf, 'Max DD ($)': dd, 'Avg Win ($)': avg_w, 'Payoff': round(avg_w/avg_l, 2)
        })

df_res = pd.DataFrame(res_list).sort_values(by='Net PnL ($)', ascending=False)
print(df_res.head(10).to_string(index=False))
