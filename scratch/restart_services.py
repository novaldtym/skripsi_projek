import psutil
import time

for p in psutil.process_iter(['pid', 'name', 'cmdline']):
    cmd = ' '.join(p.info['cmdline'] or []).lower()
    if 'web_dashboard_server.py' in cmd or 'eksekusi_otomatis_trading_bot.py' in cmd or 'eksekusi_otomatis_trading_bot_m15_pro.py' in cmd:
        pid = p.info['pid']
        print(f"Terminating PID {pid}: {cmd}")
        try:
            p.terminate()
        except Exception as e:
            print(f"Error terminating {pid}: {e}")

print("Waiting 6 seconds for Supervisor to auto-restart with new code...")
time.sleep(6)

for p in psutil.process_iter(['pid', 'name', 'cmdline']):
    cmd = ' '.join(p.info['cmdline'] or []).lower()
    if 'web_dashboard_server.py' in cmd or 'eksekusi_otomatis_trading_bot.py' in cmd or 'eksekusi_otomatis_trading_bot_m15_pro.py' in cmd:
        print(f"Active PID {p.info['pid']}: {cmd}")

