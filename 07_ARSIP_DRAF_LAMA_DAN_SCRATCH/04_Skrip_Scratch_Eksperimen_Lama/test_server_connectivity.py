import urllib.request
import json

urls = [
    'http://192.168.0.169:5000/api/status',
    'http://127.0.0.1:5000/api/status',
    'https://refinish-deduce-feline.ngrok-free.dev/api/status'
]

for url in urls:
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Test', 'ngrok-skip-browser-warning': 'true'})
        with urllib.request.urlopen(req, timeout=4) as resp:
            data = json.loads(resp.read().decode())
            print(f"SUCCESS {url}: {data.get('status', 'OK')}, active_models: {data.get('models', {})}")
    except Exception as e:
        print(f"FAILED {url}: {e}")
