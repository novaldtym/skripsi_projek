import os, sys, datetime, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.abspath('.'))
sys.path.insert(0, 'd:/SKRIPSI INFORMATIKA')
sys.stdout.reconfigure(encoding='utf-8')

import pandas as pd, numpy as np
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import joblib

if not mt5.initialize(): sys.exit(1)
sym = "XAUUSD" if mt5.symbol_info("XAUUSD") else "XAUUSDm"
from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65

# 1. Pull 25,000 candles from MT5 (20,000 Train + 5,000 Test OOS)
print("📥 Mengambil 25.000 lilin M15 dari MT5 (20.000 Train + 5.000 Test OOS)...")
rates_m15 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 25000)
rates_h1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 8000)
rates_h4 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 2500)
rates_d1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_D1, 0, 600)
rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(rates_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

print("⚙️ Ekstraksi 65 Fitur...")
df_feats = extract_65_features(df_m, df_1, df_4, df_x, df_d)

# 2. Split Train vs 5.000 OOS (Out-of-Sample)
n_total = len(df_feats)
n_oos = 5000
train_end = n_total - n_oos - 32 # 32-bar purging buffer
train_mask = np.arange(n_total) < train_end
oos_mask = np.arange(n_total) >= (n_total - n_oos)

print(f"Dataset Total: {n_total} candle | Train: {train_mask.sum()} candle | Purging Buffer: 32 bar | OOS 2.5 Bulan: {oos_mask.sum()} candle.")

# 3. Labeling with Exact Live Standard: TP = $8.50, SL = $6.50, Horizon = 6 bars (90 mins)
c = df_feats['close'].values; h = df_feats['high'].values; l = df_feats['low'].values
n = len(c); y = np.zeros(n, dtype=int); horizon = 6; tp_v = 8.50; sl_v = 6.50
for i in range(n - horizon):
    p0 = c[i]; b_tp = p0 + tp_v; b_sl = p0 - sl_v; s_tp = p0 - tp_v; s_sl = p0 + sl_v
    b_hit = 0
    for s in range(1, horizon + 1):
        if h[i+s] >= b_tp: b_hit = 1; break
        elif l[i+s] <= b_sl: b_hit = -1; break
    s_hit = 0
    for s in range(1, horizon + 1):
        if l[i+s] <= s_tp: s_hit = 1; break
        elif h[i+s] >= s_sl: s_hit = -1; break
    if b_hit == 1 and s_hit != 1: y[i] = 1
    elif s_hit == 1 and b_hit != 1: y[i] = 2
    else: y[i] = 0

X_train = df_feats.loc[train_mask, FEATURES_65].values
y_train = y[train_mask]

# Train Model 3: Anti-Whipsaw Heavy Regularization
print("🧠 Melatih Model 3 (Anti-Whipsaw Heavy Regularization: max_depth=5, min_child_samples=75, reg_lambda=10)...")
model3 = LGBMClassifier(
    n_estimators=250, learning_rate=0.025, max_depth=5, num_leaves=18,
    min_child_samples=75, colsample_bytree=0.7, subsample=0.8,
    reg_alpha=2.0, reg_lambda=10.0, random_state=42, verbose=-1
)
model3.fit(X_train, y_train)

# ==============================================================================
# PART 1: TEST ON 38 HISTORICAL TRADES WITH FULL SIDE-BY-SIDE COMPARISON
# ==============================================================================
df_trades = pd.read_excel('Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx', sheet_name='Trade Log Skripsi 65F (v5.2)')
side_by_side = []

for idx, r in df_trades.iterrows():
    tk = r['Trade Ke-']
    t_open = pd.to_datetime(r['Waktu Open'])
    t_utc = t_open - pd.Timedelta(hours=7)
    cand_t = (t_utc - pd.Timedelta(seconds=1)).floor('15min')
    
    orig_type = r['Tipe']
    orig_hasil = r['Hasil']
    orig_pnl = r['Profit ($ USD)']
    entry = r['Harga Entry']
    
    if cand_t in df_feats.index:
        idx_loc = df_feats.index.get_loc(cand_t)
        feat_vec = df_feats[FEATURES_65].iloc[idx_loc:idx_loc+1]
        probs = model3.predict_proba(feat_vec)[0]
        p_n, p_b, p_s = probs[0]*100, probs[1]*100, probs[2]*100
        
        # Signal logic at Conf >= 40.0%
        sig = "STANDBY"
        if p_b >= 40.0 and p_b > p_s and p_b > p_n: sig = "BUY"
        elif p_s >= 40.0 and p_s > p_b and p_s > p_n: sig = "SELL"
        
        # Simulate against subsequent 25 candles
        sub_c = df_m.iloc[idx_loc+1:idx_loc+25]
        outcome = "STANDBY"
        pnl = 0.0
        if sig != "STANDBY":
            sl = (entry - 6.50) if sig == "BUY" else (entry + 6.50)
            tp = (entry + 8.50) if sig == "BUY" else (entry - 8.50)
            for _, b in sub_c.iterrows():
                if sig == "BUY":
                    if b['low'] <= sl: outcome = "LOSS"; pnl = -6.50; break
                    if b['high'] >= tp: outcome = "WIN"; pnl = 8.50; break
                else:
                    if b['high'] >= sl: outcome = "LOSS"; pnl = -6.50; break
                    if b['low'] <= tp: outcome = "WIN"; pnl = 8.50; break
            if outcome == "STANDBY":
                last_c = sub_c['close'].iloc[-1]
                pnl = (last_c - entry) if sig == "BUY" else (entry - last_c)
                outcome = "WIN" if pnl > 0 else "LOSS"
                pnl = round(pnl, 2)
                
        # Status note
        if orig_hasil == "LOSS" and outcome == "WIN":
            status_note = "✨ BERUBAH JADI WIN (+8.50)"
        elif orig_hasil == "LOSS" and outcome == "STANDBY":
            status_note = "🛡️ DIHINDARI (STANDBY)"
        elif orig_hasil == "WIN" and outcome == "WIN":
            status_note = "✅ TETAP WIN (+8.50)"
        elif orig_hasil == "WIN" and outcome == "STANDBY":
            status_note = "⏸️ Dilewatkan (Standby)"
        elif orig_hasil == "LOSS" and outcome == "LOSS":
            status_note = "❌ Tetap Loss (-6.50)"
        else:
            status_note = outcome
            
        side_by_side.append({
            'Trade': tk,
            'Waktu': str(t_open)[5:16],
            'Orig_Type': orig_type,
            'Orig_Hasil': orig_hasil,
            'Model3_Sig': sig,
            'Model3_Hasil': outcome,
            'Model3_PnL': pnl,
            'Status': status_note
        })

df_sbs = pd.DataFrame(side_by_side)
print("\n" + "="*95)
print("TABEL KOMPARASI LENGKAP: 38 TRADE HISTORIS (BOT LAMA vs MODEL 3)")
print("="*95)
print(df_sbs.to_string(index=False))

# Summary of 38 trades
w3 = sum(1 for r in side_by_side if r['Model3_Hasil'] == 'WIN')
l3 = sum(1 for r in side_by_side if r['Model3_Hasil'] == 'LOSS')
s3 = sum(1 for r in side_by_side if r['Model3_Hasil'] == 'STANDBY')
tot3 = w3 + l3
pnl3 = sum(r['Model3_PnL'] for r in side_by_side)
print("\n" + "="*50)
print("RINGKASAN 38 TRADE:")
print(f"Total Dieksekusi : {tot3} Trade | Standby: {s3} Trade")
print(f"Win : {w3} | Loss: {l3} | Win Rate: {w3/tot3*100:.1f}%")
print(f"Rasio Loss : Win : {l3/w3:.2f}x (Hanya {l3/w3*100:.1f}%)")
print(f"Net PnL          : ${pnl3:.2f}")

# ==============================================================================
# PART 2: TEST ON 5,000 CANDLES (2.5 BULAN OUT-OF-SAMPLE) SEQUENTIAL
# ==============================================================================
print("\n" + "="*95)
print("TEST 5.000 CANDLE MT5 OOS (2.5 BULAN) — SIMULASI SEKUENSIAL PURE 1 POSISI")
print("="*95)

oos_indices = np.where(oos_mask)[0]
active_pos = None
oos_trades = []

spread_slippage = 0.35 # $0.35 spread & komisi realistis per trade
net_win = 8.50 - spread_slippage # +$8.15
net_loss = - (6.50 + spread_slippage) # -$6.85

for idx in oos_indices:
    cur_t = df_feats.index[idx]
    hi = df_feats['high'].iloc[idx]
    lo = df_feats['low'].iloc[idx]
    cl = df_feats['close'].iloc[idx]
    
    # 1. Manage active position if open
    if active_pos is not None:
        tt = active_pos['type']
        sl = active_pos['sl']
        tp = active_pos['tp']
        bars_held = idx - active_pos['idx_open']
        
        hit_exit = None
        if tt == 'BUY':
            if lo <= sl: hit_exit = ('LOSS', net_loss)
            elif hi >= tp: hit_exit = ('WIN', net_win)
        else:
            if hi >= sl: hit_exit = ('LOSS', net_loss)
            elif lo <= tp: hit_exit = ('WIN', net_win)
            
        # Max horizon 10 bars (2.5 jam)
        if hit_exit is None and bars_held >= 10:
            diff = (cl - active_pos['entry']) if tt == 'BUY' else (active_pos['entry'] - cl)
            pnl_c = (diff - spread_slippage) if diff > 0 else (diff - spread_slippage)
            hit_exit = ('WIN' if pnl_c > 0 else 'LOSS', pnl_c)
            
        if hit_exit is not None:
            active_pos['hasil'] = hit_exit[0]
            active_pos['pnl'] = hit_exit[1]
            oos_trades.append(active_pos)
            active_pos = None
            
    # 2. Check entry if no active position
    if active_pos is None:
        feat_vec = df_feats[FEATURES_65].iloc[idx:idx+1]
        probs = model3.predict_proba(feat_vec)[0]
        p_n, p_b, p_s = probs[0]*100, probs[1]*100, probs[2]*100
        
        sig = None
        if p_b >= 40.0 and p_b > p_s and p_b > p_n: sig = "BUY"
        elif p_s >= 40.0 and p_s > p_b and p_s > p_n: sig = "SELL"
        
        if sig:
            entry_p = cl
            sl_p = (entry_p - 6.50) if sig == 'BUY' else (entry_p + 6.50)
            tp_p = (entry_p + 8.50) if sig == 'BUY' else (entry_p - 8.50)
            active_pos = {
                'idx_open': idx,
                'time': cur_t,
                'type': sig,
                'entry': entry_p,
                'sl': sl_p,
                'tp': tp_p
            }

df_oos = pd.DataFrame(oos_trades)
total_oos = len(df_oos)
win_oos = (df_oos['hasil'] == 'WIN').sum()
loss_oos = (df_oos['hasil'] == 'LOSS').sum()
wr_oos = win_oos / total_oos * 100
ratio_oos = loss_oos / win_oos if win_oos > 0 else 999
pnl_usd = df_oos['pnl'].sum()
kurs_idr = 18000
pnl_idr = pnl_usd * kurs_idr

# Metrics per 100 trade scaling
avg_per_100 = 100
wr_100 = wr_oos
wins_100 = round(100 * (wr_oos / 100.0))
loss_100 = 100 - wins_100
pnl_100_usd = (wins_100 * net_win) + (loss_100 * net_loss)
pnl_100_idr = pnl_100_usd * kurs_idr

# Monthly metrics (~21 trading days / 356 trades)
trades_per_month = int(round(total_oos / 2.5))
pnl_month_usd = pnl_usd / 2.5
pnl_month_idr = pnl_month_usd * kurs_idr

print(f"\nHASIL OOS 5.000 CANDLE MT5 (2.5 BULAN):")
print(f"Total Trade : {total_oos} Trades")
print(f"Win         : {win_oos} ({wr_oos:.1f}%)")
print(f"Loss        : {loss_oos} (Rasio Loss/Win: {ratio_oos:.2f}x)")
print(f"Net PnL USD : +${pnl_usd:.2f} USD")
print(f"Net PnL IDR : Rp {pnl_idr:,.0f} IDR (Kurs Rp 18.000)")

print("\n" + "="*80)
print("TABEL RANGKUMAN OOS MODEL 3 (SEPERTI FORMAT SCREENSHOT USER):")
print("="*80)
print(f"{'Periode / Skala':<25} | {'Total Trade':<11} | {'Win Rate':<8} | {'Rasio Loss/Win':<14} | {'Net Profit (USD)':<18} | {'Net Profit (IDR)':<25}")
print("-" * 115)
print(f"{'Per 100 Trade':<25} | {100:<11} | {wr_100:5.1f}%   | {ratio_oos:4.2f}x         | +${pnl_100_usd:8.2f} USD      | Rp {pnl_100_idr:12,.0f} IDR")
print(f"{'Per 1 Bulan (~21 Hari)':<25} | ~{trades_per_month:<10} | {wr_oos:5.1f}%   | {ratio_oos:4.2f}x         | +${pnl_month_usd:8.2f} USD      | Rp {pnl_month_idr:12,.0f} IDR")
print(f"{'Total 2.5 Bulan (OOS)':<25} | {total_oos:<11} | {wr_oos:5.1f}%   | {ratio_oos:4.2f}x         | +${pnl_usd:8.2f} USD      | Rp {pnl_idr:12,.0f} IDR")
print("=" * 115)
