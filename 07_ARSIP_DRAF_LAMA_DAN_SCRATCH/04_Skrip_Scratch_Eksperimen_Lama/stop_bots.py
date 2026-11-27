import psutil
import os

curr_pid = os.getpid()
for p in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        if p.info['pid'] == curr_pid: continue
        cmd = ' '.join(p.info['cmdline'] or []).lower()
        if 'python' in p.info['name'].lower():
            if 'eksekusi_otomatis_trading_bot' in cmd or 'supervisor_trading_bot' in cmd:
                print('Killing PID:', p.info['pid'])
                p.kill()
    except Exception as e:
        pass
print('Done stopping bot processes.')
