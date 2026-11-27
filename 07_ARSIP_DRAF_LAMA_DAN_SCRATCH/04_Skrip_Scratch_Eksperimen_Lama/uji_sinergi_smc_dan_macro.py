import sys, os, warnings, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier

from perbaiki_logika_smc_mati import df_fixed, df_d1, df_h4, df
from test_top_down_macro_features import make_labels_path

# Gabungkan: 65 Fitur dengan Logika SMC yang Sudah Diperbaiki + Fitur Top-Down Macro
df_synergy = df_fixed.copy()

# Fitur Top-Down Macro
d1_src = df_d1.shift(1)
d1_hi_20 = d1_src['high'].rolling(20, min_periods=1).max()
d1_lo_20 = d1_src['low'].rolling(20, min_periods=1).min()
d1_pos   = (d1_src['close'] - d1_lo_20) / ((d1_hi_20 - d1_lo_20) + 1e-6)
df_synergy['Macro_D1_Pos']             = d1_pos.reindex(df.index, method='ffill').fillna(0.5)
d1_hi_m15 = d1_hi_20.reindex(df.index, method='ffill').fillna(method='bfill')
d1_lo_m15 = d1_lo_20.reindex(df.index, method='ffill').fillna(method='bfill')
df_synergy['Dist_Macro_D1_Resistance'] = (d1_hi_m15 - df_synergy['close']) / (df_synergy['close'] + 1e-6)
df_synergy['Dist_Macro_D1_Support']    = (df_synergy['close'] - d1_lo_m15) / (df_synergy['close'] + 1e-6)

h4_src = df_h4.shift(1)
h4_hi_20 = h4_src['high'].rolling(20, min_periods=1).max()
h4_lo_20 = h4_src['low'].rolling(20, min_periods=1).min()
df_synergy['Macro_H4_Pos'] = ((h4_src['close'] - h4_lo_20) / ((h4_hi_20 - h4_lo_20) + 1e-6)).reindex(df.index, method='ffill').fillna(0.5)

sw_hi_400 = df_synergy['high'].shift(1).rolling(400, min_periods=1).max()
sw_lo_400 = df_synergy['low'].shift(1).rolling(400, min_periods=1).min()
df_synergy['Channel_400_Pos'] = (df_synergy['close'] - sw_lo_400) / ((sw_hi_400 - sw_lo_400) + 1e-6)

rsi = df_synergy['RSI_14']
rsi_lo = rsi.rolling(14, min_periods=1).min(); rsi_hi = rsi.rolling(14, min_periods=1).max()
stoch_raw = 100.0 * (rsi - rsi_lo) / ((rsi_hi - rsi_lo) + 1e-6)
df_synergy['Stoch_RSI_K'] = stoch_raw.rolling(3, min_periods=1).mean()
df_synergy['Stoch_RSI_D'] = df_synergy['Stoch_RSI_K'].rolling(3, min_periods=1).mean()

MACRO_FEATS_7 = [
    'Macro_D1_Pos', 'Dist_Macro_D1_Resistance', 'Dist_Macro_D1_Support',
    'Macro_H4_Pos', 'Channel_400_Pos', 'Stoch_RSI_K', 'Stoch_RSI_D'
]

# Uji 2 Skenario:
# Skenario 1: 65 Fitur (SMC Diperbaiki, menggantikan 7 fitur mati seperti NFP, CPI, FOMC, BOS lama) -> TETAP 65F
# Skenario 2: 72 Fitur (Semua 65F ada + 7 Fitur Top-Down Macro ditambahkan)

# Identifikasi 7 Fitur yang paling tidak berguna di 65F lama untuk diganti:
DEAD_FEATS_7 = ['Is_NFP_Week', 'Is_CPI_Day', 'Is_FOMC_Week', 'Consecutive_Bull', 'Consecutive_Bear', 'XAU_Return_3', 'XAU_Return_5']
REPLACED_65_FEATS = [f for f in df_synergy.columns if f in df_fixed.columns and f not in DEAD_FEATS_7][:58] + MACRO_FEATS_7
assert len(REPLACED_65_FEATS) == 65, f"Panjang harus 65, tapi {len(REPLACED_65_FEATS)}"

FULL_72_FEATS = [f for f in df_fixed.columns if f in df_synergy.columns][:65] + MACRO_FEATS_7
assert len(FULL_72_FEATS) == 72, f"Panjang harus 72, tapi {len(FULL_72_FEATS)}"

train_df = df_synergy.iloc[:-5000].copy()
test_df  = df_synergy.iloc[-5000:].copy()

y_tr = make_labels_path(train_df, tp_v=6.50, sl_v=6.50, horizon=8)
y_te = make_labels_path(test_df, tp_v=6.50, sl_v=6.50, horizon=8)

def test_feature_bundle(feats, label):
    clf = LGBMClassifier(n_estimators=300, learning_rate=0.02, num_leaves=31, subsample=0.8, colsample_bytree=0.8, class_weight='balanced', random_state=42, verbose=-1, objective='multiclass', num_class=3)
    clf.fit(train_df[feats].values, y_tr)
    probs = clf.predict_proba(test_df[feats].values)
    
    c = test_df['close'].values; h = test_df['high'].values; l = test_df['low'].values
    n = len(c); lot = 0.01; lot_mul = lot / 0.01; fric_usd = 0.35 * lot_mul
    tp_val = 6.50; sl_val = 6.50; horizon = 8; thresh = 0.52
    
    trades = []; i = 0
    while i < n - horizon - 1:
        pn = probs[i][0]; pb = probs[i][1]; ps = probs[i][2]
        sig = None
        if pb >= thresh and pb > ps and pb > pn: sig = "BUY"
        elif ps >= thresh and ps > pb and ps > pn: sig = "SELL"
        if sig is None: i += 1; continue
            
        p0 = c[i]; held = 0
        cur_sl = (p0 - sl_val) if sig == "BUY" else (p0 + sl_val)
        cur_tp = (p0 + tp_val) if sig == "BUY" else (p0 - tp_val)
        t1 = False; t2 = False; pnl_m = 0.0
        for s in range(1, horizon + 1):
            hi = h[i+s]; lo = l[i+s]; held = s
            if sig == "BUY":
                fl = hi - p0
                if fl >= 4.50 and not t2: cur_sl = max(cur_sl, p0 + 2.50); t2 = True
                elif fl >= 2.50 and not t1 and not t2: cur_sl = max(cur_sl, p0 + 0.30); t1 = True
                if hi >= cur_tp: pnl_m = tp_val; break
                elif lo <= cur_sl: pnl_m = cur_sl - p0; break
            else:
                fl = p0 - lo
                if fl >= 4.50 and not t2: cur_sl = min(cur_sl, p0 - 2.50); t2 = True
                elif fl >= 2.50 and not t1 and not t2: cur_sl = min(cur_sl, p0 - 0.30); t1 = True
                if lo <= cur_tp: pnl_m = tp_val; break
                elif hi >= cur_sl: pnl_m = p0 - cur_sl; break
        else:
            pnl_m = (c[i+horizon] - p0) if sig == "BUY" else (p0 - c[i+horizon])
            
        trades.append((pnl_m * lot_mul) - fric_usd)
        i += max(1, held)
        
    tdf = pd.Series(trades)
    n_t = len(tdf)
    wr = (len(tdf[tdf > 0]) / n_t) * 100
    pf = tdf[tdf > 0].sum() / (abs(tdf[tdf <= 0].sum()) + 1e-6)
    first_100 = tdf.iloc[:100]
    cum = tdf.cumsum()
    max_dd = (np.maximum.accumulate(cum) - cum).max()
    
    print(f"\n=======================================================")
    print(f"📊 {label}")
    print(f"=======================================================")
    print(f"Jumlah Fitur          : {len(feats)} Fitur")
    print(f"Total Trade (52 Hari) : {n_t} Trade ({n_t/52:.1f} trade/hari)")
    print(f"Waktu Menuju 100 Trade : ~{100.0/(n_t/52):.1f} Hari Bursa")
    print(f"Win Rate              : {wr:.1f}%")
    print(f"Profit Factor         : {pf:.2f}")
    print(f"Max Drawdown          : -${max_dd:.2f}")
    print(f"Net PnL 100 Trade     : ${first_100.sum():+.2f} USD")
    print(f"Total Net PnL (52 Hari): ${tdf.sum():+.2f} USD")

test_feature_bundle(REPLACED_65_FEATS, "SKENARIO A: TETAP 65 FITUR (SMC Diperbaiki + Top-Down Macro)")
test_feature_bundle(FULL_72_FEATS, "SKENARIO B: EKSPANSI 72 FITUR (Semua 65F Ada + Top-Down Macro)")
