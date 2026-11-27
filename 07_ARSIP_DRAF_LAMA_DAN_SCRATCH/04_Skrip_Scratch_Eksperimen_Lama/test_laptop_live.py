import urllib.request, json, time

def fetch_json(url, timeout=10):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode('utf-8'))
    except Exception as e:
        return {"error": str(e)}

print("1. Mengambil /api/status dari Laptop...")
status_data = fetch_json("http://192.168.0.169:5000/api/status")
if "error" in status_data:
    print("Error:", status_data["error"])
else:
    print("Server Status:", status_data.get("status"))
    print("M15 Skripsi Running:", status_data.get("m15_running"))
    print("PRO Running:", status_data.get("pro_running"))
    print("M15 Skripsi Status Text:", status_data.get("m15", {}).get("status_str"))
    print("M15 PRO Status Text:", status_data.get("m15_pro", {}).get("status_str"))

print("\n2. Mengambil /api/summary dari Laptop...")
summary_data = fetch_json("http://192.168.0.169:5000/api/summary")
if "error" in summary_data:
    print("Error:", summary_data["error"])
else:
    print("Active Skripsi ID:", summary_data.get("active_skripsi_model_id"))
    print("Active PRO ID:", summary_data.get("active_pro_model_id"))
    print("Balance:", summary_data.get("current_balance"))
    print("Equity:", summary_data.get("equity"))
    print("Active Positions Count:", len(summary_data.get("open_positions", [])))

print("\n3. Memeriksa Telemetri M15 & PRO...")
print("Skripsi Gating & Probabilities:")
m15_info = status_data.get("m15", {})
print(f"  Buy: {m15_info.get('prob_buy')}%, Sell: {m15_info.get('prob_sell')}%, Noise: {m15_info.get('prob_noise')}%")
pro_info = status_data.get("m15_pro", {})
print("PRO Gating & Probabilities:")
print(f"  Buy: {pro_info.get('prob_buy')}%, Sell: {pro_info.get('prob_sell')}%, Noise: {pro_info.get('prob_noise')}%")
