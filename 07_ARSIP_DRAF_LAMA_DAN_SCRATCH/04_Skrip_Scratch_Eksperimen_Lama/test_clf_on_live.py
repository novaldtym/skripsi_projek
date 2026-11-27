import os, sys, warnings, pandas as pd, numpy as np, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from test_pure_in_model_zero_filter import clf, FEATURES_65, df

df_trades = pd.read_excel('Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx', sheet_name='Trade Log Skripsi 65F (v5.2)')
trades_live = [r for _, r in df_trades.iterrows() if pd.notnull(r['Trade Ke-'])]

records = []
for r in trades_live:
    tk = int(r['Trade Ke-'])
    t_open = pd.to_datetime(r['Waktu Open'])
    cand_t = (t_open - pd.Timedelta(hours=7) - pd.Timedelta(seconds=1)).floor('15min')
    orig_type = r['Tipe']
    orig_res = r['Hasil']
    orig_pnl = float(r['Profit ($ USD)'])
    entry = float(r['Harga Entry'])

    if cand_t in df.index:
        idx_loc = df.index.get_loc(cand_t)
        feat_vec = df[FEATURES_65].iloc[idx_loc:idx_loc+1].values
        p = clf.predict_proba(feat_vec)[0]
        p_n, p_b, p_s = p[0]*100, p[1]*100, p[2]*100

        sig = 'STANDBY'
        if p_b >= 58.0 and p_b > p_s and p_b > p_n: sig = 'BUY'
        elif p_s >= 58.0 and p_s > p_b and p_s > p_n: sig = 'SELL'

        sub_c = df.iloc[idx_loc+1:idx_loc+49]
        outcome = 'STANDBY'
        pnl = 0.0
        if sig != 'STANDBY':
            sl = (entry - 6.50) if sig == 'BUY' else (entry + 6.50)
            tp = (entry + 8.50) if sig == 'BUY' else (entry - 8.50)
            for _, b in sub_c.iterrows():
                if sig == 'BUY':
                    if b['low'] <= sl: outcome = 'LOSS'; pnl = -6.85; break
                    if b['high'] >= tp: outcome = 'WIN'; pnl = 8.15; break
                else:
                    if b['high'] >= sl: outcome = 'LOSS'; pnl = -6.85; break
                    if b['low'] <= tp: outcome = 'WIN'; pnl = 8.15; break
            if outcome == 'STANDBY':
                last_c = sub_c['close'].iloc[-1]
                diff = (last_c - entry) if sig == 'BUY' else (entry - last_c)
                pnl = round(diff - 0.35, 2)
                outcome = 'WIN' if pnl >= 0 else 'LOSS'

        records.append({
            'tk': tk, 'time': str(t_open)[5:16], 'orig_type': orig_type, 'orig_res': orig_res,
            'sig': sig, 'res': outcome, 'pnl': pnl, 'pb': round(p_b, 1), 'ps': round(p_s, 1), 'pn': round(p_n, 1)
        })

df_rec = pd.DataFrame(records)
act = df_rec[df_rec['sig'] != 'STANDBY']
tot = len(act)
w = (act['res'] == 'WIN').sum()
l = (act['res'] == 'LOSS').sum()
wr = (w / tot * 100) if tot > 0 else 0
pnl_tot = act['pnl'].sum()
print(f'Total Trades: {tot} | {w} WIN / {l} LOSS | Win Rate: {wr:.1f}% | Net PnL: +${pnl_tot:.2f} USD')

print('\nCheck Monday Whipsaw Trades (#34 to #39):')
sub = df_rec[df_rec['tk'].isin([34, 35, 36, 37, 38, 39])]
for _, r in sub.iterrows():
    tk_num = r['tk']
    orig_t = r['orig_type']
    orig_r = r['orig_res']
    mod_s = r['sig']
    mod_r = r['res']
    mod_p = r['pnl']
    pb = r['pb']
    ps = r['ps']
    pn = r['pn']
    print(f"Trade #{tk_num} | Riil: {orig_t} {orig_r} | Model: {mod_s} {mod_r} (PnL: {mod_p}) | Prob: B {pb}% / S {ps}% / N {pn}%")
