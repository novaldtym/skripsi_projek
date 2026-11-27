import urllib.request, json, time

try:
    req = urllib.request.Request("http://192.168.0.169:5000/api/summary", headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=10) as resp:
        d = json.loads(resp.read().decode('utf-8'))
        t15 = d.get('telemetry_m15')
        t_pro = d.get('telemetry_pro')
        print("Telemetry M15 di Summary:")
        if t15:
            print(f"  Model: {t15.get('active_model_id')}")
            print(f"  Status: {t15.get('status_str')}")
            print(f"  Prob Buy: {t15.get('prob_buy')}%, Sell: {t15.get('prob_sell')}%")
            print(f"  Timestamp: {t15.get('timestamp')} (Live: {t15.get('is_live')})")
        else:
            print("  None")
        print("\nTelemetry PRO di Summary:")
        if t_pro:
            print(f"  Model: {t_pro.get('active_model_id')}")
            print(f"  Status: {t_pro.get('status_str')}")
            print(f"  Prob Buy: {t_pro.get('prob_buy')}%, Sell: {t_pro.get('prob_sell')}%")
            print(f"  Timestamp: {t_pro.get('timestamp')} (Live: {t_pro.get('is_live')})")
        else:
            print("  None")
except Exception as e:
    print("Error:", e)
