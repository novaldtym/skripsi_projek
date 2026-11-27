"""
=============================================================================
HYBRID TUNNEL MANAGER (NGROK STATIC + CLOUDFLARE FAILOVER)
Menyediakan URL Publik HTTPS statis & permanen agar dashboard bot trading
dapat diakses dari HP / Internet di mana saja secara stabil & bebas blokir.
Domain Resmi: https://refinish-deduce-feline.ngrok-free.dev
=============================================================================
"""

import os
import sys
import time
import atexit
import shutil
import urllib.request
import json
import threading
import subprocess
import re
import zipfile
import io

try:
    if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if sys.stderr and hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

AUTH_TOKEN = "3LGi9XPdEmcRxYLHAihF1HcibZA_4n5zyH8DG449fuRESfXde"
STATIC_DOMAIN = "refinish-deduce-feline.ngrok-free.dev"
STATIC_URL = f"https://{STATIC_DOMAIN}"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
URL_FILE = os.path.join(BASE_DIR, "public_url.txt")
LOCAL_CONFIG = os.path.join(BASE_DIR, "ngrok.yml")
LOG_FILE = os.path.join(BASE_DIR, "ngrok_tunnel.log")

TUNNEL_PROCESS = None
ACTIVE_PUBLIC_URL = STATIC_URL
ACTIVE_PROVIDER = "none"
_TUNNEL_LOCK = threading.Lock()
_IS_STARTING = False
NO_WINDOW_FLAG = getattr(subprocess, 'CREATE_NO_WINDOW', 0x08000000)

def download_ngrok_binary():
    """Mengunduh ngrok.exe resmi secara otomatis dari CDN jika belum ada di laptop/server"""
    target_path = os.path.join(BASE_DIR, "ngrok.exe")
    if os.path.isfile(target_path) and os.path.getsize(target_path) > 1000000:
        return target_path

    print("[Tunnel] Mengunduh binary ngrok.exe resmi (12 MB)...")
    try:
        url = "https://bin.ngrok.com/c/bNyj1mQVY4c/ngrok-v3-stable-windows-amd64.zip"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            zip_bytes = resp.read()
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
            for member in z.namelist():
                if member.lower().endswith("ngrok.exe"):
                    with z.open(member) as src, open(target_path, "wb") as dst:
                        shutil.copyfileobj(src, dst)
                    print(f"[Tunnel] [SUKSES] ngrok.exe terpasang otomatis di: {target_path}")
                    return target_path
    except Exception as e:
        print(f"[Tunnel] Gagal mengunduh ngrok otomatis dari CDN: {e}")
    return None

def find_ngrok_binary():
    """Mencari lokasi binary ngrok.exe di workspace, mempermudah, atau sistem"""
    candidates = [
        os.path.join(BASE_DIR, "ngrok.exe"),
        os.path.join(BASE_DIR, "mempermudah", "ngrok.exe"),
        r"C:\Users\server\AppData\Local\ngrok\ngrok.exe",
        r"C:\Users\nouval\AppData\Local\Microsoft\WinGet\Links\ngrok.exe",
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "ngrok", "ngrok.exe"),
        shutil.which("ngrok"),
        shutil.which("ngrok.exe"),
    ]
    for c in candidates:
        if c and os.path.isfile(c) and os.path.exists(c):
            return os.path.abspath(c)

    # Jika tidak ada di mana pun, unduh otomatis dalam 4 detik
    return download_ngrok_binary()

def find_cloudflared_binary():
    """Mencari lokasi binary cloudflared.exe di workspace atau sistem"""
    candidates = [
        os.path.join(BASE_DIR, "cloudflared.exe"),
        os.path.join(BASE_DIR, "mempermudah", "cloudflared.exe"),
        shutil.which("cloudflared"),
        shutil.which("cloudflared.exe"),
        r"C:\Program Files (x86)\cloudflared\cloudflared.exe",
        r"C:\Program Files\cloudflared\cloudflared.exe"
    ]
    for c in candidates:
        if c and os.path.isfile(c) and os.path.exists(c):
            return os.path.abspath(c)
    return None

def kill_existing_tunnels():
    """Menghentikan instance ngrok.exe / cloudflared.exe yang mungkin masih menggantung"""
    for proc_name in ["ngrok.exe", "cloudflared.exe"]:
        try:
            subprocess.run(
                ["taskkill", "/F", "/IM", proc_name],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=NO_WINDOW_FLAG
            )
        except Exception:
            pass
    time.sleep(0.5)

kill_existing_ngrok = kill_existing_tunnels

def check_ngrok_alive():
    """Mengecek apakah API Ngrok lokal 127.0.0.1:4040 merespon dan domain aktif"""
    try:
        req = urllib.request.Request("http://127.0.0.1:4040/api/tunnels", headers={"User-Agent": "TunnelHealthCheck"})
        with urllib.request.urlopen(req, timeout=1.5) as r:
            data = json.loads(r.read().decode())
            for t in data.get("tunnels", []):
                if STATIC_DOMAIN in t.get("public_url", ""):
                    return True
            if len(data.get("tunnels", [])) > 0:
                return True
    except Exception:
        pass
    return False

def is_tunnel_alive():
    """Mengecek apakah proses tunnel masih aktif dan melayani koneksi"""
    global TUNNEL_PROCESS, ACTIVE_PUBLIC_URL
    if check_ngrok_alive():
        return True
    if ACTIVE_PROVIDER == "cloudflare" and TUNNEL_PROCESS is not None and TUNNEL_PROCESS.poll() is None:
        return True
    return False

def cleanup_tunnel():
    """Menghentikan tunnel saat server ditutup"""
    global TUNNEL_PROCESS, ACTIVE_PUBLIC_URL
    if TUNNEL_PROCESS is not None:
        try:
            print("[Tunnel] Menutup secure tunnel...")
            TUNNEL_PROCESS.terminate()
            TUNNEL_PROCESS.wait(timeout=2)
        except Exception:
            try:
                TUNNEL_PROCESS.kill()
            except Exception:
                pass
        TUNNEL_PROCESS = None

atexit.register(cleanup_tunnel)

def _sync_url_file(url):
    global ACTIVE_PUBLIC_URL
    ACTIVE_PUBLIC_URL = url
    try:
        with open(URL_FILE, "w", encoding="utf-8") as f:
            f.write(url)
    except Exception:
        pass

def start_cloudflared_fallback(port=5000):
    """Fallback ke Cloudflare Tunnel jika Ngrok terblokir atau bermasalah"""
    global TUNNEL_PROCESS, ACTIVE_PUBLIC_URL, ACTIVE_PROVIDER
    c_exe = find_cloudflared_binary()
    if not c_exe:
        print("[Tunnel] Cloudflared binary tidak ditemukan.")
        return None

    print("[Tunnel] Mengaktifkan Cloudflare Quick Tunnel sebagai failover...")
    try:
        cmd = [c_exe, "tunnel", "--url", f"http://127.0.0.1:{port}"]
        log_f = open(LOG_FILE, "a", encoding="utf-8", errors="ignore")
        TUNNEL_PROCESS = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            creationflags=NO_WINDOW_FLAG,
            text=True,
            bufsize=1
        )

        found_url = None
        start_t = time.time()
        while time.time() - start_t < 12:
            if TUNNEL_PROCESS.poll() is not None:
                break
            line = TUNNEL_PROCESS.stdout.readline()
            if not line:
                time.sleep(0.2)
                continue
            log_f.write(line)
            log_f.flush()
            m = re.search(r"https://[a-zA-Z0-9\-]+\.trycloudflare\.com", line)
            if m:
                found_url = m.group(0)
                break

        if found_url:
            ACTIVE_PROVIDER = "cloudflare"
            _sync_url_file(found_url)
            print(f"[Tunnel] [OK] Cloudflare Tunnel Aktif! URL: {found_url}")
            return found_url
    except Exception as e:
        print(f"[Tunnel] Error cloudflared fallback: {e}")

    return None

_WATCHDOG_STARTED = False

def run_tunnel_worker(port=5000):
    """Worker background untuk mengelola tunnel (Ngrok Static -> Cloudflare Fallback)"""
    global TUNNEL_PROCESS, _IS_STARTING, ACTIVE_PROVIDER, ACTIVE_PUBLIC_URL

    log_f = None
    try:
        kill_existing_tunnels()
        time.sleep(0.5)

        ngrok_exe = find_ngrok_binary()
        ngrok_success = False

        if ngrok_exe:
            try:
                print(f"[Tunnel] Menghubungkan Ngrok Static Domain: {STATIC_URL}...")
                # Buka unblock file Windows SmartScreen jika ada
                if os.name == 'nt':
                    try:
                        subprocess.run(["powershell", "-NoProfile", "-Command", f"Unblock-File -Path '{ngrok_exe}'"],
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
                    except Exception:
                        pass

                # Tambahkan token ke config
                subprocess.run([ngrok_exe, "config", "add-authtoken", AUTH_TOKEN],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               creationflags=NO_WINDOW_FLAG, timeout=4)

                cmd = [
                    ngrok_exe, "http", f"127.0.0.1:{port}",
                    f"--url={STATIC_URL}",
                    f"--authtoken={AUTH_TOKEN}",
                    "--log=stdout"
                ]
                log_f = open(LOG_FILE, "a", encoding="utf-8", errors="ignore")
                TUNNEL_PROCESS = subprocess.Popen(
                    cmd,
                    stdout=log_f,
                    stderr=subprocess.STDOUT,
                    creationflags=NO_WINDOW_FLAG
                )

                # Tunggu respon API 127.0.0.1:4040
                for _ in range(25):
                    time.sleep(0.5)
                    if TUNNEL_PROCESS.poll() is not None:
                        break
                    if check_ngrok_alive():
                        ngrok_success = True
                        break

                if ngrok_success:
                    ACTIVE_PROVIDER = "ngrok"
                    _sync_url_file(STATIC_URL)
                    _IS_STARTING = False
                    print(f"[Tunnel] [OK] Ngrok Static Domain Aktif & Terhubung: {STATIC_URL}")
                    while TUNNEL_PROCESS and TUNNEL_PROCESS.poll() is None:
                        time.sleep(3)
            except Exception as ex:
                print(f"[Tunnel] Ngrok error: {ex}")

        # Jika Ngrok gagal, langsung luncurkan Cloudflare Tunnel sebagai fallback
        if not ngrok_success:
            print("[Tunnel] Beralih ke Cloudflare Tunnel agar link publik tetap online...")
            cf_url = start_cloudflared_fallback(port)
            _IS_STARTING = False
            if cf_url:
                while TUNNEL_PROCESS and TUNNEL_PROCESS.poll() is None:
                    time.sleep(3)
    finally:
        _IS_STARTING = False
        if log_f is not None:
            try:
                log_f.close()
            except Exception:
                pass


def start_tunnel_watchdog(port=5000, check_interval=20):
    """Menjalankan pengawas 24/7 agar Ngrok otomatis menyala kembali jika terputus / laptop baru menyala."""
    global _WATCHDOG_STARTED
    if _WATCHDOG_STARTED:
        return
    _WATCHDOG_STARTED = True

    def _watchdog_loop():
        # Mulai tunnel pertama kali saat server hidup
        try:
            start_ngrok_tunnel(port=port, wait_seconds=8)
        except Exception as e:
            print(f"[Tunnel Watchdog] Inisialisasi awal gagal: {e}")

        while True:
            time.sleep(check_interval)
            try:
                if not is_tunnel_alive() and not _IS_STARTING:
                    print("[Tunnel Watchdog] Ngrok tunnel terdeteksi offline! Menghubungkan ulang otomatis...")
                    start_ngrok_tunnel(port=port, wait_seconds=10)
            except Exception as e:
                print(f"[Tunnel Watchdog] Error loop: {e}")

    t = threading.Thread(target=_watchdog_loop, daemon=True)
    t.start()

def start_ngrok_tunnel(port=5000, wait_seconds=8):
    """
    Memulai Tunnel secara background thread aman
    """
    global _IS_STARTING, ACTIVE_PUBLIC_URL

    if check_ngrok_alive():
        return STATIC_URL

    with _TUNNEL_LOCK:
        if check_ngrok_alive():
            return STATIC_URL

        if not _IS_STARTING:
            _IS_STARTING = True
            t = threading.Thread(target=run_tunnel_worker, args=(port,), daemon=True)
            t.start()

    start_time = time.time()
    while time.time() - start_time < wait_seconds:
        if check_ngrok_alive():
            return STATIC_URL
        time.sleep(0.4)

    return STATIC_URL

def get_public_url():
    """Mengembalikan URL aktif saat ini (selalu prioritaskan Static Ngrok)"""
    global ACTIVE_PUBLIC_URL
    if ACTIVE_PUBLIC_URL and "trycloudflare" not in ACTIVE_PUBLIC_URL:
        return ACTIVE_PUBLIC_URL
    return STATIC_URL

# Tuliskan URL statis ke public_url.txt segera saat diimpor
_sync_url_file(STATIC_URL)
start_tunnel = start_ngrok_tunnel
