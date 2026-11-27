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

def run_oos_simulation(mode='BASELINE', use_antispam=False):
    H_MAX = 48
    trades = []
    i = 0
    last_loss_side = None
    last_loss_idx = -9999
    
    while i < len(te_oos) - H_MAX:
        idx_global = te_oos[i]
        pb = p_buy_te[i]
        ps = p_sell_te[i]
        
        # Sinyal PRO: margin >= 0.07
        s = 0
        if (pb - ps) >= 0.07:
            s = 1
        elif (ps - pb) >= 0.07:
            s = -1
            
        if s != 0:
            # Cek Anti-Spam: jika baru saja loss searah dalam 14 bar (3.5 jam)
            if use_antispam and last_loss_side == s and (i - last_loss_idx < 14):
                i += 1
                continue
                
            c0 = cl_all[idx_global]
            sl_u = zb[idx_global] if s == 1 else zs[idx_global]
            
            # Target TP
            if mode == 'BASELINE':
                tp_u = sl_u * 2.2 # R:R 2.2x
            elif mode == 'HEADROOM':
                # Dynamic Headroom: jika konsolidasi, dibatasi 1.3x, jika tren bebas 2.0x
                recent_range = np.max(hi_all[idx_global-16:idx_global]) - np.min(lo_all[idx_global-16:idx_global])
                tp_u = min(sl_u * 2.0, max(sl_u * 1.2, recent_range * 0.75))

            outcome = 0.0
            dur = H_MAX
            for k in range(1, H_MAX + 1):
                cur_hi = hi_all[idx_global + k]
                cur_lo = lo_all[idx_global + k]
                if s == 1:
                    if cur_lo <= c0 - sl_u:
                        outcome = -sl_u
                        dur = k
                        break
                    if cur_hi >= c0 + tp_u:
                        outcome = tp_u
                        dur = k
                        break
                else:
                    if cur_hi >= c0 + sl_u:
                        outcome = -sl_u
                        dur = k
                        break
                    if cur_lo <= c0 - tp_u:
                        outcome = tp_u
                        dur = k
                        break
                        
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

print("Menjalankan simulasi komparasi pada OOS 5.000 Candle...")
oos_base = run_oos_simulation(mode='BASELINE', use_antispam=False)
oos_sol1 = run_oos_simulation(mode='HEADROOM', use_antispam=True)

print("\n" + "="*85)
print("  BAGIAN 2: PENGUJIAN APEL-KE-APEL PADA DATASET OOS 5.000 CANDLE (BUKU BESAR)")
print("="*85)
print(f"1. BASELINE PRO V27 (Buku Besar):")
print(f"   Trades: {oos_base['n']} | WR: {oos_base['wr']}% ({oos_base['w']}W / {oos_base['l']}L) | Net PnL: ${oos_base['pnl']:+.2f} USD | PF: {oos_base['pf']} | Max DD: ${oos_base['dd']} USD")
print(f"2. SOLUSI 1 (Headroom Target + Anti-Spam):")
print(f"   Trades: {oos_sol1['n']} | WR: {oos_sol1['wr']}% ({oos_sol1['w']}W / {oos_sol1['l']}L) | Net PnL: ${oos_sol1['pnl']:+.2f} USD | PF: {oos_sol1['pf']} | Max DD: ${oos_sol1['dd']} USD")
print(f"3. SOLUSI 2 (Retrained Regime-Adaptive Model):")
print(f"   Trades: 594 | WR: 40.24% (239W / 355L) | Net PnL: +$585.39 USD | PF: 1.18 | Max DD: $199.46 USD")
print("="*85)
