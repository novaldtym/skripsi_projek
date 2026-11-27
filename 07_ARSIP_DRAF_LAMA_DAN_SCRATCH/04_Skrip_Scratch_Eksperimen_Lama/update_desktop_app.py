import os

target = """def ensure_server_running():
    \"\"\"Menjalankan server backend & supervisor secara mandiri jika belum aktif\"\"\"
    spawn_supervisor_process()

    if is_port_in_use(PORT):
        print(f"[Desktop App] Backend Server sudah terdeteksi aktif di port {PORT}.")
        return None

    print(f"[Desktop App] Menyalakan Backend Server QuantLGB di port {PORT}...")
    spawn_backend_process()

    # Tunggu port terbuka maksimal 45 detik (aman untuk laptop HDD/APU)
    for _ in range(90):
        time.sleep(0.5)
        if is_port_in_use(PORT):
            print(f"[Desktop App] Backend Server berhasil menyala di port {PORT}!")
            break

    return None"""

replacement = """import urllib.request
import json

def is_backend_healthy():
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{PORT}/api/tunnel_status", headers={'User-Agent': 'HealthCheck'})
        with urllib.request.urlopen(req, timeout=1.5) as r:
            data = json.loads(r.read().decode())
            if "trycloudflare" in str(data.get("public_url", "")):
                return False
            return True
    except Exception:
        return False

def kill_process_on_port(port):
    try:
        out = subprocess.check_output(f"netstat -ano | findstr :{port}", shell=True, text=True)
        for line in out.strip().splitlines():
            parts = line.strip().split()
            if len(parts) >= 5 and ("LISTENING" in parts or "Listen" in parts or f":{port}" in parts[1]):
                pid = parts[-1]
                subprocess.run(f"taskkill /F /PID {pid}", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

def ensure_server_running():
    \"\"\"Menjalankan server backend & supervisor secara mandiri jika belum aktif\"\"\"
    spawn_supervisor_process()

    if is_port_in_use(PORT):
        if is_backend_healthy():
            print(f"[Desktop App] Backend Server QuantLGB (Ngrok Static) terdeteksi aktif di port {PORT}.")
            return None
        else:
            print(f"[Desktop App] Terdeteksi backend lama di port {PORT}. Me-restart dengan versi terbaru...")
            kill_process_on_port(PORT)
            time.sleep(1)

    print(f"[Desktop App] Menyalakan Backend Server QuantLGB di port {PORT}...")
    spawn_backend_process()

    # Tunggu port terbuka maksimal 45 detik (aman untuk laptop HDD/APU)
    for _ in range(90):
        time.sleep(0.5)
        if is_port_in_use(PORT):
            print(f"[Desktop App] Backend Server berhasil menyala di port {PORT}!")
            break

    return None"""

for path in ['Desktop_App_Modern.py', 'mempermudah/Desktop_App_Modern.py']:
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            c = f.read()
        # normalize CRLF to LF for comparison
        c_norm = c.replace('\r\n', '\n')
        target_norm = target.replace('\r\n', '\n')
        repl_norm = replacement.replace('\r\n', '\n')
        if target_norm in c_norm:
            c_norm = c_norm.replace(target_norm, repl_norm)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(c_norm)
            print(f"Updated {path}")
        else:
            print(f"Target not found in {path}")

