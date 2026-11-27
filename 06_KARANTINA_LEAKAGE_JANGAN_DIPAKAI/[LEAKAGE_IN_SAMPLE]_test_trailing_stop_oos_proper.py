import os, sys, time, warnings
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
import joblib
import ref25_ref26_engine as eng

warnings.filterwarnings("ignore")

# Load model baseline PRO V27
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

# Prediksi model baseline PRO V27 pada OOS 5.000 candle
df_oos = b.iloc[te_oos]
X_te = df_oos[fcols].values
probs_te = m_pro.predict_proba(X_te)
p_buy_te = probs_te[:, 1]
p_sell_te = probs_te[:, 2]

def run_simulation(mode='BASELINE', trailing_type=None, use_antispam=False):
    """
    Simulasi bar-by-bar dengan trailing stop dan BEP lock
    """
    H_MAX = 48
    trades = []
    i = 0
    last_loss_side = None
    last_loss_idx = -9999
    
    while i < len(te_oos) - H_MAX:
        idx_global = te_oos[i]
        pb = p_buy_te[i]
        ps = p_sell_te[i]
        
        s = 0
        if (pb - ps) >= 0.07:
            s = 1
        elif (ps - pb) >= 0.07:
            s = -1
            
        if s != 0:
            if use_antispam and last_loss_side == s and (i - last_loss_idx < 14):
                i += 1
                continue
                
            c0 = cl_all[idx_global]
            sl_u = zb[idx_global] if s == 1 else zs[idx_global]
            
            if mode == 'BASELINE':
                tp_u = sl_u * 2.2
            elif mode == 'HEADROOM':
                recent_range = np.max(hi_all[idx_global-16:idx_global]) - np.min(lo_all[idx_global-16:idx_global])
                tp_u = min(sl_u * 2.0, max(sl_u * 1.2, recent_range * 0.75))

            outcome = 0.0
            dur = H_MAX
            peak_f = 0.0
            curr_sl_dist = -sl_u # level SL awal relatif thd entry c0
            is_trail_active = False
            
            for k in range(1, H_MAX + 1):
                cur_hi = hi_all[idx_global + k]
                cur_lo = lo_all[idx_global + k]
                
                if s == 1:
                    fav_move = cur_hi - c0
                    adv_move = cur_lo - c0
                else:
                    fav_move = c0 - cur_lo
                    adv_move = c0 - cur_hi
                    
                if fav_move > peak_f:
                    peak_f = fav_move
                    
                # Trailing logic
                if trailing_type == 'LOCK_BEP':
                    # Jika floating >= 1.0x SL, kunci SL di BEP (+0.1x SL)
                    if peak_f >= sl_u * 1.0:
                        curr_sl_dist = max(curr_sl_dist, sl_u * 0.1)
                elif trailing_type == 'TRAIL_MOD':
                    # Trigger di 1.0x SL, trail 0.5x SL
                    if not is_trail_active and peak_f >= sl_u * 1.0:
                        is_trail_active = True
                        curr_sl_dist = max(curr_sl_dist, peak_f - sl_u * 0.5)
                    elif is_trail_active:
                        new_sl = peak_f - sl_u * 0.5
                        if new_sl > curr_sl_dist:
                            curr_sl_dist = new_sl
                elif trailing_type == 'TRAIL_AGGR':
                    # Trigger di 0.7x SL, trail 0.35x SL
                    if not is_trail_active and peak_f >= sl_u * 0.7:
                        is_trail_active = True
                        curr_sl_dist = max(curr_sl_dist, peak_f - sl_u * 0.35)
                    elif is_trail_active:
                        new_sl = peak_f - sl_u * 0.35
                        if new_sl > curr_sl_dist:
                            curr_sl_dist = new_sl
                            
                # Cek apakah kena TP
                if fav_move >= tp_u:
                    outcome = tp_u
                    dur = k
                    break
                    
                # Cek apakah kena SL / Trailing SL
                if adv_move <= curr_sl_dist:
                    outcome = curr_sl_dist
                    dur = k
                    break
                    
            if dur == H_MAX and outcome == 0.0:
                # Expiry close
                c_end = cl_all[idx_global + H_MAX]
                outcome = (c_end - c0) if s == 1 else (c0 - c_end)
                
            is_win = outcome > 0
            if not is_win:
                last_loss_side = s
                last_loss_idx = i
            else:
                last_loss_side = None
                
            trades.append({
                'outcome': outcome,
                'is_win': is_win,
                'dur': dur
            })
            i += max(1, dur)
        else:
            i += 1

    df_t = pd.DataFrame(trades)
    n = len(df_t)
    w = len(df_t[df_t['is_win']])
    l = n - w
    wr = w / n * 100
    pnl = df_t['outcome'].sum()
    gw = df_t[df_t['outcome'] > 0]['outcome'].sum()
    gl = abs(df_t[df_t['outcome'] < 0]['outcome'].sum())
    pf = gw / gl if gl > 0 else 99.0
    
    cum = df_t['outcome'].cumsum()
    peak = cum.cummax()
    dd = (peak - cum).max()
    
    return {
        'n': n, 'w': w, 'l': l, 'wr': round(wr, 2),
        'pnl': round(pnl, 2), 'pf': round(pf, 2), 'dd': round(dd, 2)
    }

configs_oos = [
    ("1. BASELINE PRO V27 (Fixed TP $20, No Trail, No Anti-Spam)", 'BASELINE', None, False),
    ("2. BASELINE + TRAILING MODERAT (Trigger 1.0x SL, Trail 0.5x SL)", 'BASELINE', 'TRAIL_MOD', False),
    ("3. BASELINE + TRAILING AGRESIF (Trigger 0.7x SL, Trail 0.35x SL)", 'BASELINE', 'TRAIL_AGGR', False),
    ("4. BASELINE + LOCK BEP ONLY (Trigger 1.0x SL, Kunci BEP, No Trail)", 'BASELINE', 'LOCK_BEP', False),
    ("5. SOLUSI 1 (Dynamic Headroom + Anti-Spam, No Trail)", 'HEADROOM', None, True),
    ("6. SOLUSI 1 + LOCK BEP (Dynamic Headroom + Anti-Spam + Kunci BEP)", 'HEADROOM', 'LOCK_BEP', True),
    ("7. SOLUSI 1 + TRAILING MODERAT (Headroom + Anti-Spam + Trail)", 'HEADROOM', 'TRAIL_MOD', True),
]

results_oos = []
for title, m, tr, antispam in configs_oos:
    res = run_simulation(mode=m, trailing_type=tr, use_antispam=antispam)
    results_oos.append({
        'Skema Eksekusi': title,
        'Trades': res['n'],
        'Win': res['w'],
        'Loss': res['l'],
        'Win Rate (%)': res['wr'],
        'Net PnL ($)': res['pnl'],
        'PF': res['pf'],
        'Max DD ($)': res['dd']
    })

print("\n" + "="*110)
print("  HASIL AUDIT KOMPARASI TRAILING STOP & BEP PADA DATASET OOS 5.000 CANDLE M15 (BUKU BESAR)")
print("="*110)
print(pd.DataFrame(results_oos).to_string(index=False))
