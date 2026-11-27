import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import lightgbm as lgb

if not mt5.initialize():
    exit()

rates = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_M15, 0, 5000)
mt5.shutdown()

df = pd.DataFrame(rates)
lookback = 30
x = np.arange(lookback)
xm = x.mean()
xv = ((x - xm)**2).sum()
wp = (x - xm) / xv

s_h = df['high'].rolling(lookback).apply(lambda y: np.dot(y, wp), raw=True).values
s_l = df['low'].rolling(lookback).apply(lambda y: np.dot(y, wp), raw=True).values
m_h = df['high'].rolling(lookback).mean().values
m_l = df['low'].rolling(lookback).mean().values
dyn_res = s_h * (lookback - 1) + (m_h - s_h * xm)
dyn_sup = s_l * (lookback - 1) + (m_l - s_l * xm)

df['slope_res'] = s_h
df['slope_sup'] = s_l
df['channel_width'] = dyn_res - dyn_sup
df['headroom_up'] = dyn_res - df['close']
df['headroom_dn'] = df['close'] - dyn_sup

highs = df['high'].values
lows  = df['low'].values
closes = df['close'].values
n = len(df)
sl_dist = 6.50
mfe_before_sl = np.zeros(n)

for i in range(n - 24):
    entry_p = closes[i]
    max_up = 0.0
    for k in range(1, 25):
        h = highs[i + k]
        l = lows[i + k]
        gain = h - entry_p
        loss = entry_p - l
        if gain > max_up:
            max_up = gain
        if loss >= sl_dist:
            # Kena SL, stop evaluasi MFE
            break
    mfe_before_sl[i] = max_up

df['mfe_before_sl'] = mfe_before_sl
feats = ['slope_res', 'slope_sup', 'channel_width', 'headroom_up', 'headroom_dn']
df_clean = df.iloc[lookback:-24].dropna()
reg = lgb.LGBMRegressor(n_estimators=100, max_depth=4, learning_rate=0.05, verbose=-1).fit(df_clean[feats], df_clean['mfe_before_sl'])

# Skenario 1: Kanal Miring Menukik (Kondisi Jam 13:30 Hari Ini)
descending_sample = pd.DataFrame([[-0.35, -0.35, 6.0, 4.5, 1.5]], columns=feats)
pred_desc = reg.predict(descending_sample)[0]

# Skenario 2: Kanal Horizontal Lebar (Kondisi Sideways Luas)
horizontal_sample = pd.DataFrame([[0.0, 0.0, 18.0, 15.0, 3.0]], columns=feats)
pred_horiz = reg.predict(horizontal_sample)[0]

# Skenario 3: Baji Menyempit (Wedge / Triangle)
wedge_sample = pd.DataFrame([[-0.30, 0.20, 5.0, 3.0, 2.0]], columns=feats)
pred_wedge = reg.predict(wedge_sample)[0]

print("=== HASIL PREDIKSI OTAK MODEL (MFE REALISTIS SEBELUM KENA SL) ===")
print(f"1. Kanal Miring Menukik (Kondisi Tadi Siang) : MFE Realistis = +${pred_desc:.2f} USD")
print(f"2. Kanal Horizontal Luas (Sideways Bebas)     : MFE Realistis = +${pred_horiz:.2f} USD")
print(f"3. Pola Baji Menyempit (Triangle / Wedge)    : MFE Realistis = +${pred_wedge:.2f} USD")
