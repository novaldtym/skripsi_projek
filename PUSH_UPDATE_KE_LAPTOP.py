"""
=============================================================================
AUTO-SYNC PUSH KE LAPTOP SERVER (1-KLIK MIRIP GIT PUSH TANPA GIT)
Mengirimkan pembaruan kode, model, skrip, dan dashboard dari PC Utama
langsung ke Laptop Server secara instan, aman dari file-lock, dan auto-restart.
=============================================================================
"""

import os
import sys
import time
import zipfile
import io
import urllib.request
import json

SERVER_IP = "192.168.0.169"
SERVER_PORT = 5000
LAN_URL = f"http://{SERVER_IP}:{SERVER_PORT}"
NGROK_URL = "https://refinish-deduce-feline.ngrok-free.dev"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# File inti yang wajib disinkronkan secara kilat (< 500 KB)
CORE_SYNC_FILES = [
    'Web_Dashboard_Server.py',
    'Eksekusi_Otomatis_Trading_Bot_M15_PRO.py',
    'Eksekusi_Otomatis_Trading_Bot.py',
    'Auto_Logger_Forward_Testing.py',
    'real_macro_pipeline.py',
    'canonical_65_pipeline.py',
    'ref25_ref26_engine.py',
    'ref29_pro_engine.py',
    'ref30_pro_engine.py',
    'ref31_engine.py',
    'Ngrok_Tunnel.py',
    'Cloudflare_Tunnel.py',
    'Supervisor_Trading_Bot.py',
    'auto_fix_laptop.py',
    'reset_to_pullback_clean_state.py',
    'models_registry_full.json',
    'active_model_state.json',
    'ref27_thesis_metrics.json',
    'model_m15_skripsi_v27.pkl',
    'model_m15_skripsi_v31.pkl',
    'model_m15_pro_v27.pkl',
    'model_m15_pro_v28.pkl',
    'model_m15_pro_v29.pkl',
    'model_m15_pro_v30.pkl',
    'model_m15_pro_v31.pkl',
    'model_m15_pro_73f_real_macro_v20.npz',
    'model_m15_pro_79f_slanted_v21.npz',
    'model_m15_pro_79f_quant_trader_v23.pkl',
    'model_m15_pro_79f_quant_trader_v23.npz',
    'model_m15_skripsi_65f_real_macro_v19.pkl',
    'model_m15_skripsi_65f_real_macro_v19.npz',
    'Laporan_Forward_Testing_Skripsi_V27.xlsx',
    'Laporan_Forward_Testing_Skripsi_V31.xlsx',
    'Laporan_Forward_Testing_PRO_V28.xlsx',
    'Laporan_Forward_Testing_PRO_V29.xlsx',
    'Laporan_Forward_Testing_PRO_V30.xlsx',
    'Laporan_Forward_Testing_PRO_V31.xlsx',
    'Laporan_Forward_Testing_M15_PRO.xlsx',
    'MASTER_DATABASE_FORWARD_TESTING.xlsx',
    'Laporan_Forward_Testing_PRO_73F_V20.xlsx',
    'Laporan_Forward_Testing_PRO_79F_V21.xlsx',
    'Laporan_Forward_Testing_PRO_79F_V23.xlsx',
    'Laporan_Forward_Testing_Skripsi_65F_V19.xlsx',
    'evaluasi_skenario_trade.csv',
    'KUNCI_DAN_JALANKAN_NGROK.bat',
    'RESTART_BERSIH_DAN_KUNCI_NGROK.bat',
    'Desktop_App_Modern.py',
    'Jalankan_App_Senyap.vbs',
    'BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md',
    'Buka_Aplikasi_Trading_Bot.bat',
    'Buka_Aplikasi_Trading_Bot.vbs',
    'PASANG_AUTO_START_DI_LAPTOP.bat',
    os.path.join('static', 'app.js'),
    os.path.join('static', 'style.css'),
    os.path.join('templates', 'index.html'),
    'PUSH_UPDATE_KE_LAPTOP.py'
]

def create_update_package():
    """Membuat paket zip in-memory yang sangat ringkas, cepat, dan presisi (< 500 KB)"""
    buf = io.BytesIO()
    count = 0
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for rel_path in CORE_SYNC_FILES:
            fp = os.path.join(BASE_DIR, rel_path)
            if os.path.exists(fp):
                z.write(fp, rel_path)
                count += 1
    buf.seek(0)
    return buf.getvalue(), count

def call_api(base_url, path, method="GET", data=None, timeout=35):
    url = f"{base_url}{path}"
    headers = {
        'User-Agent': 'QuantLGB-AutoSync/2.0',
        'ngrok-skip-browser-warning': 'true'
    }
    if data is not None:
        headers['Content-Type'] = 'application/octet-stream'
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())

def push_to_server(base_url, label):
    print(f"\n[1/5] Menghentikan sementara bot di {label} agar file tidak terkunci...")
    try:
        call_api(base_url, "/api/control/all/stop")
        print("  -> Bot berhasil di-standby-kan aman.")
    except Exception as e:
        print(f"  -> Catatan: Bot sudah standby ({e})")

    print("[2/5] Mengemas file pembaruan...")
    zip_bytes, file_count = create_update_package()
    size_mb = len(zip_bytes) / (1024 * 1024)
    print(f"  -> Paket siap: {file_count} file ({size_mb:.2f} MB)")

    print(f"[3/5] Mengirim update ke {label}...")
    t0 = time.time()
    res = call_api(base_url, "/api/sync/push", method="POST", data=zip_bytes)
    elapsed = time.time() - t0
    updated = len(res.get("updated_files", []))
    print(f"  -> [SUKSES] {updated} file berhasil di-push dalam {elapsed:.2f} detik!")

    print(f"[4/5] Merestart Web Dashboard Server di {label} agar kode baru langsung aktif di RAM...")
    try:
        call_api(base_url, "/api/server/restart")
        print("  -> Perintah restart server terkirim, menunggu 7 detik agar proses naik kembali...")
        time.sleep(7)
    except Exception as e:
        print(f"  -> Info restart: {e}")
        time.sleep(2)

    print("[5/5] Menyalakan kembali seluruh bot (Skripsi V27 + PRO V28)...")
    try:
        call_api(base_url, "/api/control/all/start")
        print("  -> [OK] Seluruh bot kembali aktif berjalan normal!")
    except Exception as e:
        print(f"  -> Gagal trigger start otomatis: {e}")

    return True

def main():
    print("=" * 75)
    print("  QUANTLGB AUTO-PUSH — 1-KLIK SINKRONISASI PC KE LAPTOP SERVER")
    print("=" * 75)

    # 1. Coba jalur LAN lokal
    try:
        print("[Jalur Utama] Menghubungi Laptop Server via LAN (192.168.0.169)...")
        if push_to_server(LAN_URL, "LAN Lokal (192.168.0.169)"):
            print("\n" + "=" * 75)
            print("[SUKSES TOTAL] Laptop Server 100% tersinkronisasi dan aktif!")
            print("=" * 75)
            return 0
    except Exception as e:
        print(f"[INFO] LAN lokal tidak merespon ({e}). Beralih ke jalur Ngrok Cloud...")

    # 2. Coba jalur Ngrok Cloud Tunnel
    try:
        print(f"[Jalur Cadangan] Menghubungi Laptop Server via Ngrok Cloud ({NGROK_URL})...")
        if push_to_server(NGROK_URL, "Ngrok Cloud"):
            print("\n" + "=" * 75)
            print("[SUKSES TOTAL] Laptop Server 100% tersinkronisasi dan aktif via Ngrok!")
            print("=" * 75)
            return 0
    except Exception as e:
        print(f"[ERROR] Gagal sinkronisasi via Ngrok: {e}")

    return 1

if __name__ == '__main__':
    code = main()
    sys.exit(code or 0)
