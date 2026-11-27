import sys, os, warnings, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
import MetaTrader5 as mt5

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("Gagal MT5")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
print("📥 Mengambil data MT5...")
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 20000)
rates_h1 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 6000)
rates_h4 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2000)
rates_d1 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 500)
try: rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 20000)
except Exception: rates_dxy = None
mt5.shutdown()

df = pd.DataFrame(rates_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(rates_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4 = pd.DataFrame(rates_h4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_d1 = pd.DataFrame(rates_d1); df_d1['time'] = pd.to_datetime(df_d1['time'], unit='s'); df_d1.set_index('time', inplace=True)
df_dxy = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

from Eksekusi_Otomatis_Trading_Bot_M15_PRO import extract_77_features, FEATURES_89

print("⚙️ Mengekstraksi 89 Fitur PRO...")
df_pro = extract_77_features(df, df_h1, df_h4, df_dxy)

# Triple barrier target
def make_tb_3class(dframe, tp_v=6.50, sl_v=6.50, horizon=8):
    c = dframe['close'].values; h = dframe['high'].values; l = dframe['low'].values
    n = len(c); y = np.zeros(n, dtype=int)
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
    return y

y_tr = make_tb_3class(df_pro.iloc[:-5000])
y_te = make_tb_3class(df_pro.iloc[-5000:])

tr = df_pro.iloc[:-5000]
te = df_pro.iloc[-5000:]

print("🚀 Melatih LightGBM PRO 89F...")
clf = LGBMClassifier(n_estimators=300, learning_rate=0.02, num_leaves=31, subsample=0.8, colsample_bytree=0.8, class_weight='balanced', random_state=42, verbose=-1, objective='multiclass', num_class=3)
clf.fit(tr[FEATURES_89].values, y_tr)

# Analisis Feature Importance
imp_split = clf.booster_.feature_importance(importance_type='split')
imp_gain = clf.booster_.feature_importance(importance_type='gain')

feat_df = pd.DataFrame({
    'Feature': FEATURES_89,
    'Split': imp_split,
    'Gain': imp_gain,
    'Category': [
        'Kanonikal SMC/Teknikal' if i < 65 else ('Institusional' if i < 77 else 'Pola Geometris')
        for i in range(len(FEATURES_89))
    ]
})

feat_df['Gain_Pct'] = (feat_df['Gain'] / feat_df['Gain'].sum()) * 100.0
feat_df.sort_values(by='Gain', ascending=False, inplace=True)

print("\n" + "="*95)
print("TOP 15 FITUR PALING BERPENGARUH (HIGHEST GAIN) DI PRO 89F:")
print("="*95)
print(feat_df.head(15).to_string(index=False))

print("\n" + "="*95)
print("15 FITUR PALING MATI / LEMAH (LOWEST GAIN) DI PRO 89F:")
print("="*95)
print(feat_df.tail(15).to_string(index=False))

print("\n" + "="*95)
print("DISTRIBUSI KONTRIBUSI GAIN PER KATEGORI FITUR:")
print("="*95)
cat_summary = feat_df.groupby('Category').agg(
    Jumlah_Fitur=('Feature', 'count'),
    Total_Gain=('Gain', 'sum'),
    Total_Gain_Pct=('Gain_Pct', 'sum'),
    Rata_Gain_Per_Fitur=('Gain', 'mean')
).reset_index()
print(cat_summary.to_string(index=False))

# Periksa 24 fitur khusus PRO (12 Institusional + 12 Pola Geometris)
pro_only_feats = feat_df[feat_df['Category'].isin(['Institusional', 'Pola Geometris'])].sort_values(by='Gain', ascending=False)
print("\n" + "="*95)
print("RINCIAN 24 FITUR KHUSUS PRO (12 INSTITUSIONAL + 12 POLA GEOMETRIS):")
print("="*95)
print(pro_only_feats.to_string(index=False))

# Periksa nilai konstan / nol pada data test OOS 5000 lilin
print("\n" + "="*95)
print("PEMERIKSAAN NILAI STATISTIK FITUR PRO PADA 5000 CANDLE TEST:")
print("="*95)
stats = []
for f in FEATURES_89:
    s_te = te[f]
    pct_zero = (s_te == 0).mean() * 100.0
    stats.append({
        'Feature': f,
        'Mean': s_te.mean(),
        'Std': s_te.std(),
        'Pct_Zero': pct_zero,
        'Min': s_te.min(),
        'Max': s_te.max()
    })
stat_df = pd.DataFrame(stats)
weird_feats = stat_df[(stat_df['Pct_Zero'] > 98.0) | (stat_df['Std'] == 0.0)]
print(f"Fitur yang >98% bernilai NOL atau MATI TOTAL pada test set (Total: {len(weird_feats)} fitur):")
print(weird_feats[['Feature', 'Pct_Zero', 'Std', 'Min', 'Max']].to_string(index=False))
