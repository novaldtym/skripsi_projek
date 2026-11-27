import urllib.request, json
import MetaTrader5 as mt5
import pandas as pd
import numpy as np

# 1. Ambil data trade riil MT5
req = urllib.request.Request('http://192.168.0.169:5000/api/trades?bot_filter=pro_only', headers={'User-Agent': 'QuantLGB'})
with urllib.request.urlopen(req, timeout=10) as r:
    trades = json.loads(r.read().decode())

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
rates = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 2000)
mt5.shutdown()
df = pd.DataFrame(rates)
df['dt'] = pd.to_datetime(df['time'], unit='s')

print(f"Total PRO trades dimuat: {len(trades)}")

def simulate_trade(t, tp_mult=1.0, bep_trigger=10.0, use_bep=False, use_trail=False):
    tin = pd.to_datetime(t['time_in'])
    tout = pd.to_datetime(t['time_out'])
    op = float(t['open_price'])
    side = t['type']
    orig_pnl = float(t['profit'])
    
    # Ambil candles selama trade aktif
    sub = df[(df['dt'] >= tin) & (df['dt'] <= tout + pd.Timedelta(hours=4))]
    if len(sub) == 0:
        return orig_pnl, ('WIN' if orig_pnl > 0 else 'LOSS')
    
    # Target SL awal dari data riil
    # Jika loss riil -10 usd pada 0.01 lot -> sl_dist approx 10.0 point
    orig_loss = abs(orig_pnl) if orig_pnl < 0 else 10.0
    sl_dist = max(orig_loss, 6.0)
    
    # Target TP simulasi
    # Di mode riil R:R 2.2x -> tp_dist = sl_dist * 2.2
    # Jika tp_mult diubah misal 1.2x -> tp_dist = sl_dist * tp_mult
    tp_dist = sl_dist * (2.2 * tp_mult)
    
    sl_price = (op - sl_dist) if side == 'BUY' else (op + sl_dist)
    tp_price = (op + tp_dist) if side == 'BUY' else (op - tp_dist)
    
    bep_active = False
    cur_sl = sl_price
    
    for _, bar in sub.iterrows():
        b_hi = bar['high']
        b_lo = bar['low']
        
        if side == 'BUY':
            # Check BEP trigger
            if use_bep and not bep_active:
                if b_hi >= op + bep_trigger:
                    bep_active = True
                    cur_sl = op + 0.50 # Kunci profit spread
            
            # Check Trailing
            if use_trail and (b_hi > op + bep_trigger):
                cur_sl = max(cur_sl, b_hi - 8.0)
                
            # Check SL hit
            if b_lo <= cur_sl:
                pnl = (cur_sl - op) * 1.0 # 0.01 lot gold: 1 pt = $1.00
                return round(pnl, 2), ('WIN' if pnl > 0 else ('BEP' if pnl >= 0 else 'LOSS'))
                
            # Check TP hit
            if b_hi >= tp_price:
                pnl = (tp_price - op) * 1.0
                return round(pnl, 2), 'WIN'
        else:
            # SELL
            if use_bep and not bep_active:
                if b_lo <= op - bep_trigger:
                    bep_active = True
                    cur_sl = op - 0.50
                    
            if use_trail and (b_lo < op - bep_trigger):
                cur_sl = min(cur_sl, b_lo + 8.0)
                
            if b_hi >= cur_sl:
                pnl = (op - cur_sl) * 1.0
                return round(pnl, 2), ('WIN' if pnl > 0 else ('BEP' if pnl >= 0 else 'LOSS'))
                
            if b_lo <= tp_price:
                pnl = (op - tp_price) * 1.0
                return round(pnl, 2), 'WIN'
                
    return orig_pnl, ('WIN' if orig_pnl > 0 else 'LOSS')

print("\n--- HASIL SIMULASI KOMPARASI PADA 29 TRADE RIIL PRO ---")
# 1. Baseline Sekarang
pnl_orig = sum(float(t['profit']) for t in trades)
w_orig = len([t for t in trades if float(t['profit']) > 0])
wr_orig = w_orig / len(trades) * 100
print(f"1. BASELINE SEKARANG (R:R 2.2x Rigid, Zero BEP, Zero Trailing):")
print(f"   Win Rate: {wr_orig:.1f}% ({w_orig}W / {len(trades)-w_orig}L) | Net PnL: ${pnl_orig:+.2f} USD")

# 2. Protokol A: Dynamic Adaptive TP (TP diturunkan di rasio realistis R:R 1:1.3)
sim_a = [simulate_trade(t, tp_mult=0.60, use_bep=False) for t in trades]
pnl_a = sum(p for p, _ in sim_a)
w_a = len([1 for _, s in sim_a if s == 'WIN'])
wr_a = w_a / len(trades) * 100
print(f"\n2. PROTOKOL A: REPAIR TARGET REALISTIS (R:R 1:1.32, TP Tidak Ketinggian):")
print(f"   Win Rate: {wr_a:.1f}% ({w_a}W / {len(trades)-w_a}L) | Net PnL: ${pnl_a:+.2f} USD")

# 3. Protokol B: Smart BEP Protection (Kunci BEP saat floating >= +$10)
sim_b = [simulate_trade(t, tp_mult=1.0, bep_trigger=10.0, use_bep=True) for t in trades]
pnl_b = sum(p for p, _ in sim_b)
w_b = len([1 for _, s in sim_b if s in ['WIN', 'BEP']])
wins_pure_b = len([1 for _, s in sim_b if s == 'WIN'])
bep_cnt = len([1 for _, s in sim_b if s == 'BEP'])
l_b = len([1 for _, s in sim_b if s == 'LOSS'])
wr_b = wins_pure_b / len(trades) * 100
print(f"\n3. PROTOKOL B: SMART BEP PROTECTION (Kunci BEP saat Floating >= +$10):")
print(f"   Win Rate (Win Pure): {wr_b:.1f}% ({wins_pure_b}W / {bep_cnt} BEP / {l_b}L) | Net PnL: ${pnl_b:+.2f} USD")

# 4. Protokol C: Hybrid Adaptive (Target R:R 1:1.4 + Trailing Stop)
sim_c = [simulate_trade(t, tp_mult=0.65, bep_trigger=8.0, use_bep=True, use_trail=True) for t in trades]
pnl_c = sum(p for p, _ in sim_c)
w_c = len([1 for _, s in sim_c if s == 'WIN'])
bep_c = len([1 for _, s in sim_c if s == 'BEP'])
l_c = len([1 for _, s in sim_c if s == 'LOSS'])
wr_c = w_c / len(trades) * 100
print(f"\n4. PROTOKOL C: HYBRID RANGE-ADAPTIVE (R:R 1:1.43 + Trailing Lock $8):")
print(f"   Win Rate: {wr_c:.1f}% ({w_c}W / {bep_c} BEP / {l_c}L) | Net PnL: ${pnl_c:+.2f} USD")
