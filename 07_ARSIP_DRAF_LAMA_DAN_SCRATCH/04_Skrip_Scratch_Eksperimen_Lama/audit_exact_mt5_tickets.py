import sys, os, warnings, joblib
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
import pandas as pd, numpy as np
import MetaTrader5 as mt5
import real_macro_pipeline as rmp
import pro_73_features as p73

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
if not mt5.initialize(path=MT5_PATH):
    mt5.initialize()

# Copy 600 bars (M15, H1, H4, DXY)
rates_m15 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 700)
rates_h1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1, 0, 350)
rates_h4  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4, 0, 150)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 700)

def to_df(r):
    d = pd.DataFrame(r); d['time'] = pd.to_datetime(d['time'], unit='s'); d.set_index('time', inplace=True)
    return d

df_m = to_df(rates_m15); df_1 = to_df(rates_h1); df_4 = to_df(rates_h4); df_x = to_df(rates_dxy)

# Extract features
df_real = rmp.extract_real_macro_features(df_m, df_1, df_4, df_x)
df_old73 = p73.extract_73_pro_features(df_m, df_1, df_4, df_x)

m_pro_macro = joblib.load('model_m15_pro_73f_real_macro.pkl')
m_sk_macro  = joblib.load('model_m15_skripsi_65f_real_macro.pkl')

print("=" * 130)
print("AUDIT PREDIKSI TIKET MT5 EKSPLISIT: 34 TRANSAKSI PRO (REF 15)")
print("=" * 130)

df_pro = pd.read_excel('Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx')

pro_exact_audit = []
for _, r in df_pro.iterrows():
    trade_no = int(r['Trade Ke-'])
    ticket = int(r['Ticket Posisi'])
    hasil_live = r['Hasil']
    pnl_live = float(r['Profit ($ USD)'])
    
    # Get deal in from MT5
    deals = mt5.history_deals_get(position=ticket)
    if not deals:
        continue
    deal_in = deals[0]
    deal_time = deal_in.time
    # The candle that closed before or at this order
    bar_epoch = deal_time - (deal_time % 900)
    bar_dt = pd.to_datetime(bar_epoch, unit='s')
    
    if bar_dt not in df_real.index:
        continue
    bar_idx = df_real.index.get_loc(bar_dt)
    eval_idx = bar_idx - 1 if bar_idx > 0 else 0
    
    # 1. Live Bot PRO execution (with old 73 feats)
    vec_old = df_old73[p73.PRO_73_FEATS].iloc[eval_idx:eval_idx+1]
    p_old = m_pro_macro.predict_proba(vec_old)[0]
    pb_o, ps_o, pn_o = p_old[1]*100, p_old[2]*100, p_old[0]*100
    act_old = "SELL" if ps_o >= 54.5 else ("BUY" if pb_o >= 54.5 else "WAIT")
    
    # 2. True Ref 15 (with clean real macro 73 feats)
    vec_true = df_real[rmp.FEATS_PRO_73].iloc[eval_idx:eval_idx+1]
    p_true = m_pro_macro.predict_proba(vec_true)[0]
    pb_t, ps_t, pn_t = p_true[1]*100, p_true[2]*100, p_true[0]*100
    act_true = "SELL" if ps_t >= 54.5 else ("BUY" if pb_t >= 54.5 else "WAIT")
    
    pro_exact_audit.append({
        'trade_no': trade_no,
        'ticket': ticket,
        'time_server': str(bar_dt),
        'live_result': hasil_live,
        'live_pnl': pnl_live,
        'act_old': act_old,
        'prob_old': (pb_o, ps_o, pn_o),
        'act_true': act_true,
        'prob_true': (pb_t, ps_t, pn_t)
    })

print(f"{'No':<3} | {'Ticket':<10} | {'Server Candle':<19} | {'Live Result':<16} | {'Running Bot PRO':<28} | {'True Ref 15 Macro Model':<28}")
print("-" * 130)
for r in pro_exact_audit:
    bo, so, no = r['prob_old']
    bt, st, nt = r['prob_true']
    print(f"#{r['trade_no']:02d} | #{r['ticket']:<10} | {r['time_server']:<19} | {r['live_result']:<4} ({r['live_pnl']:+5.2f} USD) | B:{bo:4.1f}% S:{so:4.1f}% -> {r['act_old']:<4} | B:{bt:4.1f}% S:{st:4.1f}% -> {r['act_true']:<4}")

df_audit_pro = pd.DataFrame(pro_exact_audit)
print("\n" + "="*80)
print("HASIL ANALISIS KOMPARATIF 34 TRADE PRO:")
print("="*80)
print(f"Total Trade yang Dianalisis: {len(df_audit_pro)}")
print(f"Hasil Live Running Bot PRO: 17 WIN / 17 LOSS (WR: 50.0%, PnL: +$31.67 USD)")

# Analisis apa yang diprediksi oleh True Ref 15
entered_sell = df_audit_pro[df_audit_pro['act_true'] == 'SELL']
sell_wins = (entered_sell['live_result'] == 'WIN').sum()
sell_losses = (entered_sell['live_result'] == 'LOSS').sum()
sell_pnl = entered_sell['live_pnl'].sum()

entered_wait = df_audit_pro[df_audit_pro['act_true'] == 'WAIT']
avoided_losses = (entered_wait['live_result'] == 'LOSS').sum()
avoided_wins = (entered_wait['live_result'] == 'WIN').sum()

print(f"\nJika Menggunakan Model Ref 15 Makro Riil Bersih:")
print(f" - Sinyal SELL yang Dikonfirmasi Masuk : {len(entered_sell)} Trades")
print(f" - Rekap Win / Loss Sinyal SELL Masuk  : {sell_wins} WIN / {sell_losses} LOSS (Win Rate: {sell_wins/len(entered_sell)*100:.1f}%)")
print(f" - Akumulasi Profit Bersih Sinyal SELL : ${sell_pnl:+.2f} USD")
print(f" - Sinyal yang Disaring (WAIT/STANDBY)  : {len(entered_wait)} Trades")
print(f"   * Trade LOSS yang Berhasil Dihindari : {avoided_losses} Trades (Modal Terselamatkan: +${avoided_losses*6.50:.2f} USD)")
print(f"   * Trade WIN yang Berubah Standby    : {avoided_wins} Trades")

mt5.shutdown()

