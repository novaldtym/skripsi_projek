import sys
sys.path.insert(0, 'd:/SKRIPSI INFORMATIKA')
from Web_Dashboard_Server import get_recent_trade_logs

trades = get_recent_trade_logs()
print('Total recent trade logs:', len(trades))
for t in trades[:10]:
    print(f"Ticket={t['ticket']}, Model={t['model']}, Type={t['type']}, PnL={t['profit']}, C75={t.get('close_75m')}, V75={t.get('validasi_75m')}")

