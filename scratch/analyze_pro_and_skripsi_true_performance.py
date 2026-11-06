import os, sys, warnings, joblib
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from datetime import datetime, timedelta

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
if not mt5.initialize(path=MT5_PATH):
    mt5.initialize()

# Fetch enough historical bars to cover Nov 1 to Nov 4
rates_m15 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 600)
rates_h1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1, 0, 300)
rates_h4  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4, 0, 150)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 600)
mt5.shutdown()

def to_df(r):
    d = pd.DataFrame(r)
    d['dt'] = [datetime.fromtimestamp(t) for t in d['time']]
    d.set_index('dt', inplace=True)
    return d

df_m = to_df(rates_m15)
df_1 = to_df(rates_h1)
df_4 = to_df(rates_h4)
df_x = to_df(rates_dxy)

import real_macro_pipeline as rmp
import pro_73_features as p73
from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features

# Feature extractions
df_real_macro = rmp.extract_real_macro_features(df_m, df_1, df_4, df_x)
df_p73_old = p73.extract_73_pro_features(df_m, df_1, df_4, df_x)
df_can_old = extract_canonical_65_features(df_m, df_1, df_4, df_x)

# Load Models
m_sk_macro  = joblib.load('model_m15_skripsi_65f_real_macro.pkl')
m_pro_macro = joblib.load('model_m15_pro_73f_real_macro.pkl')
m_zone_50   = joblib.load('model_m15_zone_integrated_50.pkl')

print("="*120)
print("PART 1: AUDIT ULANG 34 TRANSAKSI LIVE PRO (REF 15 vs BOT RUNNING)")
print("="*120)
df_pro = pd.read_excel('Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx')

results_pro_audit = []
for idx_row, r in df_pro.iterrows():
    trade_no = int(r['Trade Ke-'])
    ticket = int(r['Ticket Posisi'])
    open_t = pd.to_datetime(r['Waktu Open'])
    tipe = r['Tipe']
    hasil_live = r['Hasil']
    pnl_live = float(r['Profit ($ USD)'])
    entry_p = float(r['Harga Entry'])
    
    # Bar right before open_t
    valid_bars = df_real_macro.index[df_real_macro.index <= open_t]
    if len(valid_bars) == 0:
        continue
    bar_t = valid_bars[-1]
    loc_idx = df_real_macro.index.get_loc(bar_t)
    eval_idx = loc_idx - 1 if loc_idx > 0 else 0
    
    # Live running PRO prediction (Mismatched old 73 feats)
    vec_old = df_p73_old[p73.PRO_73_FEATS].iloc[eval_idx:eval_idx+1]
    p_old = m_pro_macro.predict_proba(vec_old)[0]
    pn_o, pb_o, ps_o = p_old[0]*100, p_old[1]*100, p_old[2]*100
    
    # True Ref 15 prediction (Clean 73 real macro feats)
    vec_true = df_real_macro[rmp.FEATS_PRO_73].iloc[eval_idx:eval_idx+1]
    p_true = m_pro_macro.predict_proba(vec_true)[0]
    pn_t, pb_t, ps_t = p_true[0]*100, p_true[1]*100, p_true[2]*100
    
    # Decision threshold 54.5%
    act_true = "STANDBY"
    if pb_t >= 54.5 and pb_t > ps_t and pb_t > pn_t: act_true = "BUY"
    elif ps_t >= 54.5 and ps_t > pb_t and ps_t > pn_t: act_true = "SELL"
    
    # If Ref 15 would enter SELL (same as live trade), its result is hasil_live
    # If Ref 15 says STANDBY, it avoids the trade!
    # If Ref 15 says BUY, what would happen?
    status_ref15 = "STANDBY (SKIP)"
    pnl_ref15 = 0.0
    outcome_ref15 = "STANDBY"
    
    if act_true == "SELL":
        status_ref15 = f"IKUT SELL ({hasil_live})"
        pnl_ref15 = pnl_live
        outcome_ref15 = hasil_live
    elif act_true == "STANDBY":
        status_ref15 = f"STANDBY (TERHINDAR DARI {hasil_live})"
        pnl_ref15 = 0.0
        outcome_ref15 = "STANDBY"
    elif act_true == "BUY":
        status_ref15 = f"BALIK BUY (ANALISIS)"
        outcome_ref15 = "BUY_SIGNAL"
        
    results_pro_audit.append({
        'trade_no': trade_no,
        'ticket': ticket,
        'open_time': open_t,
        'live_tipe': tipe,
        'live_hasil': hasil_live,
        'live_pnl': pnl_live,
        'old_prob': (pb_o, ps_o, pn_o),
        'true_prob': (pb_t, ps_t, pn_t),
        'act_true': act_true,
        'status_ref15': status_ref15,
        'pnl_ref15': pnl_ref15,
        'outcome_ref15': outcome_ref15
    })

print(f"{'No':<3} | {'Ticket':<10} | {'Waktu Open':<16} | {'Live Trade':<14} | {'True Ref 15 Probs':<26} | {'Sinyal Ref 15':<13} | {'Dampak Ref 15':<30}")
print("-" * 125)
for r in results_pro_audit:
    b, s, n = r['true_prob']
    print(f"#{r['trade_no']:02d} | #{r['ticket']:<10} | {str(r['open_time'])[5:16]:<16} | SELL {r['live_hasil']:<4} ({r['live_pnl']:+5.2f}) | B:{b:4.1f}% S:{s:4.1f}% N:{n:4.1f}% | {r['act_true']:<13} | {r['status_ref15']}")

df_res_pro = pd.DataFrame(results_pro_audit)
live_wins = (df_res_pro['live_hasil'] == 'WIN').sum()
live_losses = (df_res_pro['live_hasil'] == 'LOSS').sum()
live_pnl = df_res_pro['live_pnl'].sum()

entered_ref15 = df_res_pro[df_res_pro['act_true'] == 'SELL']
ref15_wins = (entered_ref15['live_hasil'] == 'WIN').sum()
ref15_losses = (entered_ref15['live_hasil'] == 'LOSS').sum()
ref15_pnl = entered_ref15['live_pnl'].sum()
avoided_losses = df_res_pro[(df_res_pro['act_true'] == 'STANDBY') & (df_res_pro['live_hasil'] == 'LOSS')]
avoided_wins = df_res_pro[(df_res_pro['act_true'] == 'STANDBY') & (df_res_pro['live_hasil'] == 'WIN')]

print("\n" + "="*80)
print("RINGKASAN KOMPARASI AUDIT 34 TRADE PRO:")
print(f"1. LIVE BOT PRO (Terdistorsi):")
print(f"   - Total Trades : {len(df_res_pro)}")
print(f"   - Win / Loss   : {live_wins} WIN / {live_losses} LOSS (Win Rate: {live_wins/len(df_res_pro)*100:.1f}%)")
print(f"   - Net PnL      : ${live_pnl:+.2f} USD")
print(f"   - Saldo Akhir  : ${500.0 + live_pnl:.2f} USD")
print(f"\n2. JIKA DI-FILTER MODEL REF 15 SEBENARNYA (REAL MACRO 73F):")
print(f"   - Total Sinyal SELL Terevaluasi Masuk : {len(entered_ref15)} Trades")
print(f"   - Win / Loss                           : {ref15_wins} WIN / {ref15_losses} LOSS")
print(f"   - Win Rate Sinyal Aktif                : {ref15_wins/len(entered_ref15)*100:.1f}%")
print(f"   - Net PnL                              : ${ref15_pnl:+.2f} USD")
print(f"   - Saldo Akhir                          : ${500.0 + ref15_pnl:.2f} USD")
print(f"   - Trade Loss yang Berhasil Dihindari   : {len(avoided_losses)} Trades (Hemat Modal: +${len(avoided_losses)*6.50:.2f} USD!)")
print(f"   - Trade Win yang Berubah Standby       : {len(avoided_wins)} Trades")
print("="*80)

