import urllib.request, json

print("=== 1. DIAGNOSIS LAPTOP SERVER ===")
try:
    req = urllib.request.Request("http://192.168.0.169:5000/api/admin/processes")
    with urllib.request.urlopen(req, timeout=5) as resp:
        data = json.loads(resp.read().decode('utf-8'))
        print("Daftar Proses di Laptop:")
        for p in data.get('processes', []):
            cmd = p.get('cmdline', '')
            if any(k in cmd for k in ['Bot', 'bot', 'Dashboard', 'MT5', 'terminal', 'python']):
                print(f"  - PID {p.get('pid')}: {p.get('name')} -> {cmd[:90]}")
except Exception as e:
    print("Error /api/admin/processes:", e)

print("\n=== 2. SUMMARY DASHBOARD ===")
try:
    req = urllib.request.Request("http://192.168.0.169:5000/api/summary")
    with urllib.request.urlopen(req, timeout=5) as resp:
        d = json.loads(resp.read().decode('utf-8'))
        for k in ['active_skripsi_model_id', 'active_pro_model_id', 'current_balance', 'equity', 'bid', 'ask']:
            print(f"  {k}: {d.get(k)}")
except Exception as e:
    print("Error /api/summary:", e)

print("\n=== 3. TELEMETRY STATUS ===")
try:
    req = urllib.request.Request("http://192.168.0.169:5000/api/status")
    with urllib.request.urlopen(req, timeout=5) as resp:
        st = json.loads(resp.read().decode('utf-8'))
        print(f"  Status: {st.get('status')}")
        print(f"  M15 Skripsi Status: {st.get('m15', {}).get('status_str')}")
        print(f"  M15 PRO Status: {st.get('m15_pro', {}).get('status_str')}")
        print(f"  M15 Skripsi Last Update: {st.get('m15', {}).get('timestamp')}")
        print(f"  M15 PRO Last Update: {st.get('m15_pro', {}).get('timestamp')}")
except Exception as e:
    print("Error /api/status:", e)
