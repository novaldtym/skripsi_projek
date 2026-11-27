import urllib.request
import json

url = 'http://192.168.0.169:5000/api/status'
req = urllib.request.Request(url, headers={'User-Agent': 'Test', 'ngrok-skip-browser-warning': 'true'})
with urllib.request.urlopen(req, timeout=10) as resp:
    data = json.loads(resp.read().decode())
    m15_dec = data.get('m15', {}).get('decision_history', [])
    pro_dec = data.get('pro', {}).get('decision_history', [])
    print("Latest M15 decisions:")
    for d in m15_dec[:5]:
        print(f"  {d.get('time')} | {d.get('action')} | {d.get('detail')} | Buy: {d.get('buy_pct')}% | Sell: {d.get('sell_pct')}%")
    print("Latest PRO decisions:")
    for d in pro_dec[:5]:
        print(f"  {d.get('time')} | {d.get('action')} | {d.get('detail')} | Buy: {d.get('buy_pct')}% | Sell: {d.get('sell_pct')}%")
