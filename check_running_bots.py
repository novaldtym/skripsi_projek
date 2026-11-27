import psutil

print("Scanning running processes...")
for p in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        cmd = ' '.join(p.info['cmdline'] or [])
        if 'python' in p.info['name'].lower():
            for kw in ['eksekusi', 'trading', 'quant', 'dashboard', 'logger', 'bot', 'ngrok', 'server']:
                if kw in cmd.lower():
                    print(f"PID {p.info['pid']}: {cmd}")
                    break
    except:
        pass

