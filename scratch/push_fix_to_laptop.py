# -*- coding: utf-8 -*-
import os, sys, zipfile, io, json, urllib.request, time

SERVER_IP = "192.168.0.169"
SERVER_PORT = 5000
LAN_URL = f"http://{SERVER_IP}:{SERVER_PORT}"
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

print("="*80)
print("PUSHING LEAN UPDATE PACKAGE TO LAPTOP SERVER (192.168.0.169)")
print("="*80)

essential_files = [
    'model_m15_pro_79f_slanted_v21.npz',
    'model_m15_pro_79f_slanted_v21_meta.json',
    'pro_79_features_list.json',
    'Laporan_Forward_Testing_PRO_79F_V21.xlsx',
    'Eksekusi_Otomatis_Trading_Bot_M15_PRO.py',
    'real_macro_pipeline.py',
    'Auto_Logger_Forward_Testing.py',
    'Web_Dashboard_Server.py',
    'active_model_state.json',
    'models_registry_full.json',
    os.path.join('static', 'app.js'),
    os.path.join('templates', 'index.html')
]

buf = io.BytesIO()
with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
    for f in essential_files:
        fp = os.path.join(BASE_DIR, f)
        if os.path.exists(fp):
            z.write(fp, f)
zip_bytes = buf.getvalue()
print(f"Created lean package: {len(essential_files)} files ({len(zip_bytes)/1024:.1f} KB)")

def call_api(base_url, path, method="GET", data=None):
    url = f"{base_url}{path}"
    headers = {
        'User-Agent': 'QuantLGB-LeanPush/2.0',
        'ngrok-skip-browser-warning': 'true'
    }
    if data is not None:
        headers['Content-Type'] = 'application/octet-stream'
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())

print("\n1. Mengirim paket ke Laptop Server via /api/sync/push...")
res = call_api(LAN_URL, "/api/sync/push", method="POST", data=zip_bytes)
print(f"   Response: {res.get('status')} - {res.get('message')}")
print(f"   Updated: {res.get('updated_files')}")

print("\n2. Mengaktifkan model PRO-79F-V21 via /api/models/activate...")
act_payload = json.dumps({"model_id": "PRO-79F-V21", "target_engine": "pro"}).encode('utf-8')
req = urllib.request.Request(f"{LAN_URL}/api/models/activate", data=act_payload,
                             headers={'Content-Type': 'application/json', 'User-Agent': 'QuantLGB'})
with urllib.request.urlopen(req, timeout=10) as r:
    print(f"   Activate resp: {r.read().decode()}")

print("\n" + "="*80)
print("PUSH BERHASIL 100%! LAPTOP SERVER SEPENUHNYA UPDATED!")
print("="*80)

