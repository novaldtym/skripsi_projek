import os, sys, warnings, numpy as np, pandas as pd

warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.join(os.path.abspath('.'), 'scratch'))

from test_pure_in_model_zero_filter import clf, FEATURES_65, test_df

probs = clf.predict_proba(test_df[FEATURES_65].values)
close_t = test_df['close'].values; high_t = test_df['high'].values; low_t = test_df['low'].values
n_t = len(close_t); tp_val = 8.50; sl_val = 6.50; thresh = 58.0; FRICTION = 0.35; MAX_HOLD = 48

act = -1; trades = []
for i in range(n_t - MAX_HOLD):
    if i <= act: continue
    p = probs[i]; pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
    sig = None
    if pb >= thresh and pb > ps and pb > pn: sig = 'BUY'
    elif ps >= thresh and ps > pb and ps > pn: sig = 'SELL'
    else: continue
    
    entry = close_t[i]; res = None; pnl = 0.0
    for s in range(1, MAX_HOLD + 1):
        ci = i + s
        if sig == 'BUY':
            if low_t[ci] <= entry - sl_val: res = 'LOSS'; pnl = -sl_val - FRICTION; act = ci; break
            if high_t[ci] >= entry + tp_val: res = 'WIN'; pnl = tp_val - FRICTION; act = ci; break
        else:
            if high_t[ci] >= entry + sl_val: res = 'LOSS'; pnl = -sl_val - FRICTION; act = ci; break
            if low_t[ci] <= entry - tp_val: res = 'WIN'; pnl = tp_val - FRICTION; act = ci; break
    if res is None:
        cx = close_t[i + MAX_HOLD]
        raw = (cx - entry) if sig == 'BUY' else (entry - cx)
        pnl = raw - FRICTION
        res = 'WIN' if pnl >= 2.0 else ('LOSS' if pnl <= -2.0 else 'BEP')
        act = i + MAX_HOLD
        
    trades.append({
        'idx': i, 'time': test_df.index[i], 'sig': sig, 'res': res, 'pnl': pnl,
        'prob_buy': pb, 'prob_sell': ps, 'prob_noise': pn,
        'rsi': test_df['RSI_14'].iloc[i], 'adx': test_df['ADX_14'].iloc[i],
        'atr': test_df['ATR_14'].iloc[i], 'h1_bull': test_df['Trend_H1_Bull'].iloc[i],
        'h4_bull': test_df['Trend_H4_Bull'].iloc[i], 'dxy_trend': test_df['DXY_Trend'].iloc[i],
        'dist_res': test_df['Dist_Resistance'].iloc[i], 'dist_sup': test_df['Dist_Support'].iloc[i]
    })

df_tr = pd.DataFrame(trades)
print('Total Trades:', len(df_tr))
print('Wins:', (df_tr['res'] == 'WIN').sum())
print('Losses:', (df_tr['res'] == 'LOSS').sum())

df_loss = df_tr[df_tr['res'] == 'LOSS']
df_win = df_tr[df_tr['res'] == 'WIN']

print('\n=== ANALISIS KARAKTERISTIK LOSS vs WIN ===')
n_lb = (df_loss['sig'] == 'BUY').sum()
n_ls = (df_loss['sig'] == 'SELL').sum()
n_wb = (df_win['sig'] == 'BUY').sum()
n_ws = (df_win['sig'] == 'SELL').sum()
print(f'Loss Count by Sig: BUY={n_lb}, SELL={n_ls}')
print(f'Win Count by Sig : BUY={n_wb}, SELL={n_ws}')

# Multi-Timeframe Alignment
loss_h1_counter = len(df_loss[((df_loss['sig']=='BUY') & (df_loss['h1_bull']==0)) | ((df_loss['sig']=='SELL') & (df_loss['h1_bull']==1))])
win_h1_counter  = len(df_win[((df_win['sig']=='BUY') & (df_win['h1_bull']==0)) | ((df_win['sig']=='SELL') & (df_win['h1_bull']==1))])
print(f'Counter-Trend H1: Loss={loss_h1_counter}/{len(df_loss)} ({loss_h1_counter/len(df_loss)*100:.1f}%) | Win={win_h1_counter}/{len(df_win)} ({win_h1_counter/len(df_win)*100:.1f}%)')

loss_h4_counter = len(df_loss[((df_loss['sig']=='BUY') & (df_loss['h4_bull']==0)) | ((df_loss['sig']=='SELL') & (df_loss['h4_bull']==1))])
win_h4_counter  = len(df_win[((df_win['sig']=='BUY') & (df_win['h4_bull']==0)) | ((df_win['sig']=='SELL') & (df_win['h4_bull']==1))])
print(f'Counter-Trend H4: Loss={loss_h4_counter}/{len(df_loss)} ({loss_h4_counter/len(df_loss)*100:.1f}%) | Win={win_h4_counter}/{len(df_win)} ({win_h4_counter/len(df_win)*100:.1f}%)')

# Confidence Distribution
p_win_sig = df_win['prob_buy'].where(df_win['sig']=='BUY', df_win['prob_sell'])
p_loss_sig = df_loss['prob_buy'].where(df_loss['sig']=='BUY', df_loss['prob_sell'])
print(f'Avg Win Prob : {p_win_sig.mean():.1f}%')
print(f'Avg Loss Prob: {p_loss_sig.mean():.1f}%')

# Break down Win Rate by Confidence Quintile
print('\n=== WIN RATE BERDASARKAN TINGKAT CONFIDENCE ===')
for conf_min in [58.0, 60.0, 62.0, 65.0, 70.0]:
    sub = df_tr[(df_tr['prob_buy'] >= conf_min) | (df_tr['prob_sell'] >= conf_min)]
    w = (sub['res'] == 'WIN').sum()
    l = (sub['res'] == 'LOSS').sum()
    wr = (w / len(sub) * 100) if len(sub) > 0 else 0
    pnl = sub['pnl'].sum()
    loss_ratio = (l / w) if w > 0 else 99
    print(f'Conf >= {conf_min:4.1f}%: Trades={len(sub):<4} | Win={w:<3} | Loss={l:<3} | Win Rate={wr:5.1f}% | Loss/Win={loss_ratio:4.2f}x | Net PnL=+${pnl:7.2f} USD')
