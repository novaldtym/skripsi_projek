import urllib.request
import json

url = 'http://192.168.0.169:5000/api/status'
req = urllib.request.Request(url, headers={'User-Agent': 'Test', 'ngrok-skip-browser-warning': 'true'})
try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode())
        logs = data.get('daemon_logs', {}).get('bot_m15_pro_daemon.log', [])
        print("PRO daemon logs:")
        for line in logs[-15:]:
            print(line)
        
        m15_logs = data.get('daemon_logs', {}).get('bot_m15_daemon.log', [])
        print("\nM15 daemon logs:")
        for line in m15_logs[-15:]:
            print(line)
except Exception as e:
    print("Error:", e)
