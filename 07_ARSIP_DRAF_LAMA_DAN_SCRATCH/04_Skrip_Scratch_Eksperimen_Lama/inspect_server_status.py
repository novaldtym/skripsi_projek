import urllib.request
import json

url = 'http://192.168.0.169:5000/api/status'
try:
    req = urllib.request.Request(url, headers={'User-Agent': 'Test'})
    with urllib.request.urlopen(req, timeout=5) as resp:
        data = json.loads(resp.read().decode())
        print("Server status JSON:")
        print(json.dumps(data, indent=2))
except Exception as e:
    print("Error:", e)
