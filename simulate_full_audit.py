import MetaTrader5 as mt5
import pandas as pd
import datetime

mt5.initialize()

# Daftar semua trade hari ini (10 Nov 2026)
# Kita ambil dari MT5 deals
now = datetime.datetime.now()
from_date = now - datetime.timedelta(days=2)
deals = mt5.history_deals_get(from_date, now)

positions = {}
for d in deals:
    if d.magic == 155701:
        pid = d.position_id
        if pid not in positions:
            positions[pid] = {'in': None, 'out': None}
        if d.entry == mt5.DEAL_ENTRY_IN:
            positions[pid]['in'] = d
        elif d.entry == mt5.DEAL_ENTRY_OUT:
            positions[pid]['out'] = d

# Filter hanya yang open hari ini (10 Nov)
trades = []
for pid, pdata in sorted(positions.items(), key=lambda x: x[1]['in'].time if x[1]['in'] else 0):
    ed = pdata['in']
    xd = pdata['out']
    if not ed:
        continue
    t_open = datetime.datetime.fromtimestamp(ed.time)
    if t_open.date() < datetime.date(2026, 11, 10):
        continue
    
    t_type = 'BUY' if ed.type == 0 else 'SELL'
    trades.append({
        'ticket': pid,
        'type': t_type,
        'entry': ed.price,
        'open_time': t_open,
        'actual_mt5_pnl': xd.profit if xd else None,
        'actual_mt5_comm': xd.comment if xd else 'OPEN',
        'actual_mt5_close_time': datetime.datetime.fromtimestamp(xd.time) if xd else None
    })

print(f"Total trade teridentifikasi hari ini (10 Nov 2026): {len(trades)}")

simulation_results = []
starting_balance = 500.00
cum_balance = starting_balance

for i, tr in enumerate(trades, 1):
    is_buy = tr['type'] == 'BUY'
    entry_p = tr['entry']
    t_open = tr['open_time']
    
    # Pure Triple Barrier parameters
    if is_buy:
        pure_tp = round(entry_p + 8.50, 2)
        pure_sl = round(entry_p - 6.50, 2)
    else:
        pure_tp = round(entry_p - 8.50, 2)
        pure_sl = round(entry_p + 6.50, 2)
        
    # Ambil data lilin M1 selama 120 menit ke depan sejak t_open
    t_end_eval = t_open + datetime.timedelta(minutes=120)
    rates = mt5.copy_rates_range("XAUUSD", mt5.TIMEFRAME_M1, t_open, t_end_eval)
    if rates is None or len(rates) == 0:
        print(f"Trade #{i}: Gagal ambil data lilin M1")
        continue
        
    df_m1 = pd.DataFrame(rates)
    df_m1['dt'] = pd.to_datetime(df_m1['time'], unit='s')
    
    sim_outcome = None
    sim_exit_time = None
    sim_exit_price = None
    sim_reason = None
    sim_pnl = 0.0
    
    max_favorable_price = entry_p
    max_adverse_price = entry_p
    
    for idx, row in df_m1.iterrows():
        elapsed_min = (row['dt'] - t_open).total_seconds() / 60.0
        
        # Track max favorable / adverse excursion
        if is_buy:
            if row['high'] > max_favorable_price: max_favorable_price = row['high']
            if row['low'] < max_adverse_price: max_adverse_price = row['low']
        else:
            if row['low'] < max_favorable_price: max_favorable_price = row['low']
            if row['high'] > max_adverse_price: max_adverse_price = row['high']
            
        # 1. Cek Horizon 75 Menit
        if elapsed_min >= 75.0:
            sim_outcome = "HORIZON_75M"
            sim_exit_time = row['dt']
            sim_exit_price = row['close']
            sim_pnl = round((sim_exit_price - entry_p) if is_buy else (entry_p - sim_exit_price), 2)
            sim_reason = f"Horizon Exit 75m ({int(elapsed_min)}m)"
            break
            
        if is_buy:
            hit_sl = (row['low'] <= pure_sl)
            hit_tp = (row['high'] >= pure_tp)
            
            if hit_sl and hit_tp:
                # Keduanya kena dalam lilin 1 menit yang sama -> ambil tick riil
                ticks = mt5.copy_ticks_range("XAUUSD", int(row['time']), int(row['time']) + 60, mt5.COPY_TICKS_ALL)
                hit_first = None
                if ticks is not None and len(ticks) > 0:
                    for tk in ticks:
                        bid = tk[1]
                        if bid <= pure_sl:
                            hit_first = 'SL'
                            break
                        elif bid >= pure_tp:
                            hit_first = 'TP'
                            break
                if hit_first == 'TP':
                    sim_outcome = "WIN (TP)"
                    sim_exit_time = row['dt']
                    sim_exit_price = pure_tp
                    sim_pnl = 8.50
                    sim_reason = "Hit Take Profit (+8.50 USD)"
                    break
                else:
                    sim_outcome = "LOSS (SL)"
                    sim_exit_time = row['dt']
                    sim_exit_price = pure_sl
                    sim_pnl = -6.50
                    sim_reason = "Hit Stop Loss (-6.50 USD)"
                    break
            elif hit_tp:
                sim_outcome = "WIN (TP)"
                sim_exit_time = row['dt']
                sim_exit_price = pure_tp
                sim_pnl = 8.50
                sim_reason = "Hit Take Profit (+8.50 USD)"
                break
            elif hit_sl:
                sim_outcome = "LOSS (SL)"
                sim_exit_time = row['dt']
                sim_exit_price = pure_sl
                sim_pnl = -6.50
                sim_reason = "Hit Stop Loss (-6.50 USD)"
                break
        else: # SELL
            hit_sl = (row['high'] >= pure_sl)
            hit_tp = (row['low'] <= pure_tp)
            
            if hit_sl and hit_tp:
                ticks = mt5.copy_ticks_range("XAUUSD", int(row['time']), int(row['time']) + 60, mt5.COPY_TICKS_ALL)
                hit_first = None
                if ticks is not None and len(ticks) > 0:
                    for tk in ticks:
                        ask = tk[2]
                        if ask >= pure_sl:
                            hit_first = 'SL'
                            break
                        elif ask <= pure_tp:
                            hit_first = 'TP'
                            break
                if hit_first == 'TP':
                    sim_outcome = "WIN (TP)"
                    sim_exit_time = row['dt']
                    sim_exit_price = pure_tp
                    sim_pnl = 8.50
                    sim_reason = "Hit Take Profit (+8.50 USD)"
                    break
                else:
                    sim_outcome = "LOSS (SL)"
                    sim_exit_time = row['dt']
                    sim_exit_price = pure_sl
                    sim_pnl = -6.50
                    sim_reason = "Hit Stop Loss (-6.50 USD)"
                    break
            elif hit_tp:
                sim_outcome = "WIN (TP)"
                sim_exit_time = row['dt']
                sim_exit_price = pure_tp
                sim_pnl = 8.50
                sim_reason = "Hit Take Profit (+8.50 USD)"
                break
            elif hit_sl:
                sim_outcome = "LOSS (SL)"
                sim_exit_time = row['dt']
                sim_exit_price = pure_sl
                sim_pnl = -6.50
                sim_reason = "Hit Stop Loss (-6.50 USD)"
                break

    if sim_outcome is None:
        # Masih berjalan sampai harga saat ini
        last_row = df_m1.iloc[-1]
        sim_exit_time = last_row['dt']
        sim_exit_price = last_row['close']
        sim_pnl = round((sim_exit_price - entry_p) if is_buy else (entry_p - sim_exit_price), 2)
        sim_outcome = "STILL RUNNING" if (now - t_open).total_seconds() < 4500 else ("WIN (75M)" if sim_pnl > 0 else "LOSS (75M)")
        sim_reason = f"Harga Terkini @ ${sim_exit_price:.2f}"

    cum_balance += sim_pnl
    
    simulation_results.append({
        'no': i,
        'ticket': tr['ticket'],
        'type': tr['type'],
        'entry': entry_p,
        'open_time': t_open,
        'pure_sl': pure_sl,
        'pure_tp': pure_tp,
        'actual_mt5_pnl': tr['actual_mt5_pnl'],
        'actual_mt5_comm': tr['actual_mt5_comm'],
        'sim_outcome': sim_outcome,
        'sim_exit_time': sim_exit_time,
        'sim_exit_price': sim_exit_price,
        'sim_pnl': sim_pnl,
        'cum_balance': round(cum_balance, 2),
        'sim_reason': sim_reason,
        'max_fav': round(max_favorable_price, 2),
        'max_adv': round(max_adverse_price, 2)
    })

mt5.shutdown()

print("\n" + "="*110)
print("HASIL SIMULASI MURNI TRIPLE-BARRIER (ZERO BEP, ZERO TRAILING) — AUDIT PER TRADE")
print("="*110)
for r in simulation_results:
    if r['actual_mt5_pnl'] is not None:
        act_str = f"MT5: ${r['actual_mt5_pnl']:+5.2f} ({r['actual_mt5_comm']})"
    else:
        act_str = f"MT5: STILL OPEN ({r['actual_mt5_comm']})"
    sim_str = f"SIM MURNI: {r['sim_outcome']:11s} -> ${r['sim_pnl']:+5.2f} | Saldo: ${r['cum_balance']:7.2f} | Exit @ {r['sim_exit_price']:.2f} ({r['sim_exit_time']})"
    print(f"Trade #{r['no']:2d} [#{r['ticket']}] {r['type']:4s} @ ${r['entry']:7.2f} (SL: ${r['pure_sl']:.2f}, TP: ${r['pure_tp']:.2f}) | {act_str:30s} | {sim_str}")

wins = [r for r in simulation_results if 'WIN' in r['sim_outcome']]
losses = [r for r in simulation_results if 'LOSS' in r['sim_outcome']]
running = [r for r in simulation_results if 'RUNNING' in r['sim_outcome']]
total_decided = len(wins) + len(losses)
win_rate = (len(wins) / total_decided * 100) if total_decided > 0 else 0.0
total_pnl = sum(r['sim_pnl'] for r in simulation_results)

print("\n" + "="*80)
print("RINGKASAN TOTAL HASIL SIMULASI JIKA TIDAK ADA BEP & TRAILING SAMA SEKALI:")
print("="*80)
print(f"Modal Awal            : $500.00")
print(f"Total Trade Dievaluasi: {len(simulation_results)} Trade")
print(f"Total TP (WIN)        : {len(wins)} Trade ({len(wins)} x +$8.50 = +${len(wins)*8.5:.2f})")
print(f"Total SL (LOSS)       : {len(losses)} Trade ({len(losses)} x -$6.50 = -${len(losses)*6.5:.2f})")
if running:
    print(f"Posisi Masih Berjalan : {len(running)} Trade (PnL Floating: ${sum(r['sim_pnl'] for r in running):+.2f})")
print(f"Total BEP             : 0 Trade (0% - Dihilangkan Sesuai Mandat)")
print(f"Win Rate Murni        : {win_rate:.1f}%")
print(f"Net Profit Bersih     : ${total_pnl:+.2f} (ROI: {(total_pnl/500.0)*100:+.2f}%)")
print(f"SALDO AKHIR HARUSNYA  : ${cum_balance:.2f} USD")
print("="*80)
