import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime, timedelta

mt5.initialize()

# Filter deals dari jam 03:50 WIB hari ini (21 Oktober 2026)
from_time = datetime(2026, 10, 20, 20, 50, 0)
deals = mt5.history_deals_get(from_time, datetime.now() + timedelta(days=1))

positions = {}
for d in deals:
    if d.magic in [123242, 155701]:
        if d.position_id not in positions:
            positions[d.position_id] = []
        positions[d.position_id].append(d)

print(f"Total posisi hari ini: {len(positions)}\n")

for pos_id, d_list in positions.items():
    deal_in = next((d for d in d_list if d.entry == 0), None)
    deal_out = next((d for d in d_list if d.entry in [1, 2]), None)
    if deal_in and deal_out:
        in_time = datetime.fromtimestamp(deal_in.time)
        out_time = datetime.fromtimestamp(deal_out.time)
        
        rates_m1 = mt5.copy_rates_range('XAUUSD', mt5.TIMEFRAME_M1, deal_in.time, deal_out.time)
        
        is_buy = (deal_in.type == mt5.ORDER_TYPE_BUY)
        pos_type = "BUY" if is_buy else "SELL"
        bot_name = "Skripsi 65F" if deal_in.magic == 123242 else "PRO 89F"
        
        if rates_m1 is not None and len(rates_m1) > 0:
            hi_during = max([r[2] for r in rates_m1])
            lo_during = min([r[3] for r in rates_m1])
            
            if is_buy:
                real_mfe = hi_during - deal_in.price
                real_mae = deal_in.price - lo_during
            else:
                real_mfe = deal_in.price - lo_during
                real_mae = hi_during - deal_in.price
            
            pips_mfe = real_mfe * 10.0
            pips_mae = real_mae * 10.0
            
            print(f"Pos #{pos_id} [{bot_name}] | {pos_type} @ {deal_in.price:.2f} -> Exit @ {deal_out.price:.2f} (Profit: ${deal_out.profit:+.2f})")
            print(f"   Waktu (WIB): {in_time.strftime('%H:%M:%S')} s/d {out_time.strftime('%H:%M:%S')} (Durasi: {len(rates_m1)} menit M1)")
            print(f"   Range Harga Selama Posisi Hidup: Low {lo_during:.2f} s/d High {hi_during:.2f}")
            print(f"   MFE (Puncak Untung Selama Posisi Buka): +${real_mfe:.2f} (+{pips_mfe:.1f} pips)")
            print(f"   MAE (Puncak Rugi Selama Posisi Buka): -${real_mae:.2f} (-{pips_mae:.1f} pips)")
            print("-" * 65)

mt5.shutdown()
