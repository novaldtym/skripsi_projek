# -*- coding: utf-8 -*-
import sys
import os

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)

import pandas as pd
import numpy as np
import ref25_ref26_engine as eng

# Dummy data to trigger extract_ref27_ref28_features
idx = pd.date_range('2026-01-01', periods=300, freq='15min')
df_dummy = pd.DataFrame({
    'open': 2000.0 + np.cumsum(np.random.randn(300)*2),
    'high': 2005.0 + np.cumsum(np.random.randn(300)*2),
    'low': 1995.0 + np.cumsum(np.random.randn(300)*2),
    'close': 2000.0 + np.cumsum(np.random.randn(300)*2),
    'tick_volume': 1000 + np.random.randint(0, 500, 300)
}, index=idx)
# Ensure high >= max(open, close) and low <= min(open, close)
df_dummy['high'] = df_dummy[['open', 'close', 'high']].max(axis=1) + 1.0
df_dummy['low'] = df_dummy[['open', 'close', 'low']].min(axis=1) - 1.0

b, fcols, zb, zs, atr = eng.extract_ref27_ref28_features(df_dummy)
print(f"Total features extracted: {len(fcols)}")

# Inspect columns from b
for i, col in enumerate(fcols, 1):
    val = b[col].iloc[-1]
    print(f"{i:02d}. {col} (sample val: {val:.4f})")

