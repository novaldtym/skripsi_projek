import numpy as np
import pandas as pd
import time

def extract_slanted_ray_features(df, window=40):
    n = len(df)
    highs = df['high'].values
    lows = df['low'].values
    closes = df['close'].values
    atrs = df['ATR_14'].values if 'ATR_14' in df.columns else (df['high'] - df['low']).rolling(14).mean().values
    up_wicks = df['Upper_Wick_Ratio'].values if 'Upper_Wick_Ratio' in df.columns else np.zeros(n)
    lo_wicks = df['Lower_Wick_Ratio'].values if 'Lower_Wick_Ratio' in df.columns else np.zeros(n)
    
    dist_upper = np.zeros(n, dtype=np.float32)
    dist_lower = np.zeros(n, dtype=np.float32)
    slanted_pos = np.full(n, 0.5, dtype=np.float32)
    eq_dist = np.zeros(n, dtype=np.float32)
    retest_bear = np.zeros(n, dtype=np.float32)
    retest_bull = np.zeros(n, dtype=np.float32)
    
    # Pre-detect pivot highs and lows (strictly causal: 2 bars confirmation)
    # A pivot at bar k is confirmed at bar k+2
    is_piv_h = np.zeros(n, dtype=bool)
    is_piv_l = np.zeros(n, dtype=bool)
    for k in range(2, n - 2):
        if highs[k] > highs[k-1] and highs[k] > highs[k-2] and highs[k] > highs[k+1] and highs[k] > highs[k+2]:
            is_piv_h[k] = True
        if lows[k] < lows[k-1] and lows[k] < lows[k-2] and lows[k] < lows[k+1] and lows[k] < lows[k+2]:
            is_piv_l[k] = True
            
    for i in range(window + 5, n):
        # We only know pivots up to i-3 (strictly causal, zero lookahead!)
        w_start = max(0, i - window)
        w_end = i - 2
        
        # Find pivot highs in window
        piv_h_idx = np.where(is_piv_h[w_start:w_end])[0] + w_start
        # Find pivot lows in window
        piv_l_idx = np.where(is_piv_l[w_start:w_end])[0] + w_start
        
        atr = atrs[i] if not np.isnan(atrs[i]) and atrs[i] > 0 else 2.5
        
        # Upper Trendline
        if len(piv_h_idx) >= 2:
            x1, x2 = piv_h_idx[-2], piv_h_idx[-1]
            y1, y2 = highs[x1], highs[x2]
            if x2 > x1:
                slope_u = (y2 - y1) / (x2 - x1)
                # Cap extreme slopes
                slope_u = np.clip(slope_u, -atr * 0.5, atr * 0.5)
                proj_u = y2 + slope_u * (i - x2)
            else:
                proj_u = highs[w_start:w_end].max()
        elif len(piv_h_idx) == 1:
            proj_u = highs[piv_h_idx[0]]
        else:
            proj_u = highs[w_start:w_end].max() if w_end > w_start else closes[i] + atr * 2
            
        # Lower Trendline
        if len(piv_l_idx) >= 2:
            x1, x2 = piv_l_idx[-2], piv_l_idx[-1]
            y1, y2 = lows[x1], lows[x2]
            if x2 > x1:
                slope_l = (y2 - y1) / (x2 - x1)
                slope_l = np.clip(slope_l, -atr * 0.5, atr * 0.5)
                proj_l = y2 + slope_l * (i - x2)
            else:
                proj_l = lows[w_start:w_end].min()
        elif len(piv_l_idx) == 1:
            proj_l = lows[piv_l_idx[0]]
        else:
            proj_l = lows[w_start:w_end].min() if w_end > w_start else closes[i] - atr * 2
            
        # Ensure proj_u >= proj_l
        if proj_u <= proj_l:
            proj_u = proj_l + atr * 2.0
            
        d_u = (proj_u - closes[i]) / (atr + 1e-6)
        d_l = (closes[i] - proj_l) / (atr + 1e-6)
        width = proj_u - proj_l
        pos = (closes[i] - proj_l) / (width + 1e-6)
        pos = np.clip(pos, 0.0, 1.0)
        
        dist_upper[i] = np.clip(d_u, -10.0, 10.0)
        dist_lower[i] = np.clip(d_l, -10.0, 10.0)
        slanted_pos[i] = pos
        eq_dist[i] = abs(pos - 0.5) # 0 at center, 0.5 at boundary
        
        # ROLE REVERSAL RETEST (Support Turned Resistance)
        # Check if price broke below lower trendline in last 1-8 bars
        broke_below = False
        for b in range(1, 9):
            if i - b >= 0 and closes[i - b] < proj_l:
                broke_below = True
                break
                
        if broke_below and closes[i] <= proj_l + atr * 0.1:
            if highs[i] >= proj_l - atr * 0.25:
                # Retesting from below!
                retest_bear[i] = float(np.clip((highs[i] - (proj_l - atr * 0.25)) / atr, 0.0, 3.0) * (1.0 + up_wicks[i]))
                
        # ROLE REVERSAL RETEST (Resistance Turned Support)
        broke_above = False
        for b in range(1, 9):
            if i - b >= 0 and closes[i - b] > proj_u:
                broke_above = True
                break
                
        if broke_above and closes[i] >= proj_u - atr * 0.1:
            if lows[i] <= proj_u + atr * 0.25:
                # Retesting from above!
                retest_bull[i] = float(np.clip(((proj_u + atr * 0.25) - lows[i]) / atr, 0.0, 3.0) * (1.0 + lo_wicks[i]))
                
    res_df = pd.DataFrame({
        'Dist_Projected_Upper': dist_upper,
        'Dist_Projected_Lower': dist_lower,
        'Slanted_Position': slanted_pos,
        'Equilibrium_Zone_Distance': eq_dist,
        'Slanted_Retest_Bear': retest_bear,
        'Slanted_Retest_Bull': retest_bull
    }, index=df.index)
    return res_df

print("Script defined successfully!")

