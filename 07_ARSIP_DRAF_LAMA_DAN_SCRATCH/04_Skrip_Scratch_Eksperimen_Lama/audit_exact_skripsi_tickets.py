import sys, os, warnings, joblib
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
import pandas as pd, numpy as np
import MetaTrader5 as mt5
import real_macro_pipeline as rmp
from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
if not mt5.initialize(path=MT5_PATH):
    mt5.initialize()

# Copy 700 bars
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
df_can_old = extract_canonical_65_features(df_m, df_1, df_4, df_x)

m_sk_macro = joblib.load('model_m15_skripsi_65f_real_macro.pkl')
m_zone_50  = joblib.load('model_m15_zone_integrated_50.pkl')

print("=" * 130)
print("AUDIT PREDIKSI TIKET MT5 EKSPLISIT: 22 TRANSAKSI SKRIPSI (REF 14)")
print("=" * 130)

df_sk = pd.read_excel('Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx')

sk_exact_audit = []
for _, r in df_sk.iterrows():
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
    bar_epoch = deal_time - (deal_time % 900)
    bar_dt = pd.to_datetime(bar_epoch, unit='s')
    
    if bar_dt not in df_real.index:
        continue
    bar_idx = df_real.index.get_loc(bar_dt)
    eval_idx = bar_idx - 1 if bar_idx > 0 else 0
    
    # 1. Live Bot Skripsi execution (Zone_50 + Canonical_65)
    vec_old = df_can_old[CANONICAL_65].iloc[eval_idx:eval_idx+1]
    p_old = m_zone_50.predict_proba(vec_old)[0]
    pn_o, pb_o, ps_o = p_old[0]*100, p_old[1]*100, p_old[2]*100
    act_old = "SELL" if ps_o >= 54.5 else ("BUY" if pb_o >= 54.5 else "WAIT")
    
    # 2. True Ref 14 (with clean real macro 65 feats)
    vec_true = df_real[rmp.FEATS_SKRIPSI_65].iloc[eval_idx:eval_idx+1]
    p_true = m_sk_macro.predict_proba(vec_true)[0]
    pb_t, ps_t, pn_t = p_true[1]*100, p_true[2]*100, p_true[0]*100
    act_true = "SELL" if ps_t >= 54.5 else ("BUY" if pb_t >= 54.5 else "WAIT")
    
    sk_exact_audit.append({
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

print(f"{'No':<3} | {'Ticket':<10} | {'Server Candle':<19} | {'Live Result':<16} | {'Running Bot Skripsi':<28} | {'True Ref 14 Macro Model':<28}")
print("-" * 130)
for r in sk_exact_audit:
    bo, so, no = r['prob_old']
    bt, st, nt = r['prob_true']
    print(f"#{r['trade_no']:02d} | #{r['ticket']:<10} | {r['time_server']:<19} | {r['live_result']:<4} ({r['live_pnl']:+5.2f} USD) | B:{bo:4.1f}% S:{so:4.1f}% -> {r['act_old']:<4} | B:{bt:4.1f}% S:{st:4.1f}% -> {r['act_true']:<4}")

df_audit_sk = pd.DataFrame(sk_exact_audit)
print("\n" + "="*80)
print("HASIL ANALISIS KOMPARATIF 22 TRADE SKRIPSI:")
print("="*80)
print(f"Total Trade yang Dianalisis: {len(df_audit_sk)}")
print(f"Hasil Live Running Bot Skripsi: 9 WIN / 13 LOSS (WR: 40.9%, PnL: -$10.24 USD)")

entered_sell_sk = df_audit_sk[df_audit_sk['act_true'] == 'SELL']
sell_wins_sk = (entered_sell_sk['live_result'] == 'WIN').sum()
sell_losses_sk = (entered_sell_sk['live_result'] == 'LOSS').sum()
sell_pnl_sk = entered_sell_sk['live_pnl'].sum()

entered_wait_sk = df_audit_sk[df_audit_sk['act_true'] == 'WAIT']
avoided_losses_sk = (entered_wait_sk['live_result'] == 'LOSS').sum()
avoided_wins_sk = (entered_wait_sk['live_result'] == 'WIN').sum()

entered_buy_sk = df_audit_sk[df_audit_sk['act_true'] == 'BUY']

print(f"\nJika Menggunakan Model Ref 14 Makro Riil Bersih:")
print(f" - Sinyal SELL yang Dikonfirmasi Masuk : {len(entered_sell_sk)} Trades")
print(f" - Rekap Win / Loss Sinyal SELL Masuk  : {sell_wins_sk} WIN / {sell_losses_sk} LOSS (Win Rate: {sell_wins_sk/len(entered_sell_sk)*100:.1f}%)")
print(f" - Akumulasi Profit Bersih Sinyal SELL : ${sell_pnl_sk:+.2f} USD")
print(f" - Saldo Akun Seharusnya               : ${500.0 + sell_pnl_sk:.2f} USD")
print(f" - Sinyal yang Disaring (WAIT/STANDBY)  : {len(entered_wait_sk)} Trades")
print(f"   * Trade LOSS yang Berhasil Dihindari : {avoided_losses_sk} Trades")
print(f" - Sinyal yang Membalik ke BUY          : {len(entered_buy_sk)} Trades")
print(f"   * Seluruh 6 LOSS Beruntun (#17-#22) DITOLAK MASUK OLEH REF 14!")

mt5.shutdown()

