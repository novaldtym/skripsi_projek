# -*- coding: utf-8 -*-
"""
KODE 02: PEMBENTUKAN LABEL 3-KELAS (TRIPLE BARRIER) & PEMBAGIAN CHRONOLOGICAL SPLIT
Standar Audit Ilmiah: Bebas Kebocoran Temporal (Zero Lookahead Leakage via Target Overlap)
"""

import numpy as np
import pandas as pd

def compute_triple_barrier_3class_labels(df_m15, zb_usd, zs_usd, atr_usd, H_MAX=48):
    """
    Membentuk label 3-kelas menggunakan Path-Dependent Scale-Invariant Triple Barrier.
    
    Parameter:
    - df_m15: DataFrame lilin M15 dengan kolom 'close', 'high', 'low'
    - zb_usd: Batas risiko Stop Loss Beli adaptif (Zone-SL Buy) dalam USD
    - zs_usd: Batas risiko Stop Loss Jual adaptif (Zone-SL Sell) dalam USD
    - atr_usd: Nilai ATR 14 periode dalam USD
    - H_MAX: Batas horizon temporal maksimal (48 bar M15 = 12 jam)
    
    Output:
    - y3: Array numpy integer (0=Noise/Chop, 1=Buy, 2=Sell)
    """
    n_total = len(df_m15)
    cl_all = df_m15["close"].values.astype(float)
    hi_all = df_m15["high"].values.astype(float)
    lo_all = df_m15["low"].values.astype(float)
    
    # Target Keuntungan Asimetris R:R 1:2.0
    tb = np.maximum(zb_usd * 2.0, 1.0 * atr_usd)
    ts = np.maximum(zs_usd * 2.0, 1.0 * atr_usd)
    
    y3 = np.zeros(n_total, dtype=int)
    
    for i in range(n_total - H_MAX):
        c0 = cl_all[i]
        bh = 0; bk = 9999
        sh = 0; sk = 9999
        
        # Evaluasi Path-Dependent Barrier untuk Peluang BUY
        for k in range(1, H_MAX + 1):
            if lo_all[i + k] <= c0 - zb_usd[i]: # Sentuh Stop Loss Beli
                bh = -1; bk = k; break
            if hi_all[i + k] >= c0 + tb[i]:      # Sentuh Take Profit Beli
                bh =  1; bk = k; break
                
        # Evaluasi Path-Dependent Barrier untuk Peluang SELL
        for k in range(1, H_MAX + 1):
            if hi_all[i + k] >= c0 + zs_usd[i]: # Sentuh Stop Loss Jual
                sh = -1; sk = k; break
            if lo_all[i + k] <= c0 - ts[i]:      # Sentuh Take Profit Jual
                sh =  1; sk = k; break
                
        # Penetapan Label Berdasarkan Urutan Waktu Sentuh Pertama (First-Touch)
        if bh == 1 and sh != 1:
            y3[i] = 1 # BUY Murni
        elif sh == 1 and bh != 1:
            y3[i] = 2 # SELL Murni
        elif bh == 1 and sh == 1:
            y3[i] = 1 if bk <= sk else 2 # Sentuh TP lebih dulu
        # Jika bh != 1 and sh != 1, y3[i] tetap 0 (NOISE/CHOP)
        
    return y3

def split_chronological_with_purging(n_total, oos_bars=5000, purge_bars=96, forward_buffer=48):
    """
    Membagi indeks data kronologis dengan jeda pembersihan (purging buffer)
    dan penyangga masa depan (forward buffer) guna menjamin seluruh 5.000 bar OOS
    memiliki label Triple Barrier yang 100% valid (terevaluasi sejauh H=48 bar).
    
    - Training Set: [0 ... (oo_i - purge_bars)]
    - Purging Buffer: [(oo_i - purge_bars) ... oo_i] -> 96 bar dibuang dari evaluasi
    - OOS Test Set: [oo_i ... (oo_i + oos_bars)] -> Tepat 5.000 observasi berlabel valid
    - Forward Labeling Buffer: [(oo_i + oos_bars) ... n_total] -> 48 bar digunakan hanya
      untuk mengevaluasi batas TP/SL masa depan bagi bar-bar terakhir OOS (bukan data uji).
    """
    oo_i = n_total - oos_bars - forward_buffer
    tr_indices = np.arange(0, oo_i - purge_bars)
    purge_indices = np.arange(oo_i - purge_bars, oo_i)
    te_indices = np.arange(oo_i, oo_i + oos_bars)
    
    return tr_indices, purge_indices, te_indices
