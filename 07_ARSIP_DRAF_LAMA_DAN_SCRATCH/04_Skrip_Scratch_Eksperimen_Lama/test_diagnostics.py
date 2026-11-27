import sys
sys.path.insert(0, 'd:/SKRIPSI INFORMATIKA')
from Web_Dashboard_Server import get_trade_diagnostics

print('=== PRO DIAGNOSTICS ===')
pro_d = get_trade_diagnostics(bot_filter='pro_only')
print('Count:', len(pro_d))
for p in pro_d:
    print(f"  Ticket={p['ticket']}, Result={p['result']}, PnL={p['profit']}, Close75M={p['close_75m']}, V75={p['validasi_75m']}, Model={p['model']}")

print('\n=== SKRIPSI DIAGNOSTICS ===')
sk_d = get_trade_diagnostics(bot_filter='m15_only')
print('Count:', len(sk_d))
for s in sk_d:
    print(f"  Ticket={s['ticket']}, Result={s['result']}, PnL={s['profit']}, Close75M={s['close_75m']}, V75={s['validasi_75m']}, Model={s['model']}")

