import sys, time
sys.path.append(r'd:\SKRIPSI INFORMATIKA')
import Web_Dashboard_Server as wds

t0 = time.time()
paths = wds.get_active_excel_paths()
print('get_active_excel_paths:', time.time() - t0, paths)

t0 = time.time()
wds.get_recent_trade_logs()
print('get_recent_trade_logs:', time.time() - t0)

