"""
=============================================================================
QUANTLGB MODERN DESKTOP APP — FIGMA EDITION (v5.2 Bulletproof Engine)
Teknologi: Edge App Mode / PyWebView + Flask + Poppins UI
Arsitektur Standalone: Single Window, Silent Background Daemons, Zero Crash
=============================================================================
"""

import os
import sys
import time
import socket
import subprocess
import threading
import shutil
import urllib.request
import json

PORT = 5000
SINGLE_INSTANCE_PORT = 48999
_instance_socket = None

def acquire_single_instance_lock():
    global _instance_socket
    try:
        _instance_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        _instance_socket.bind(('127.0.0.1', SINGLE_INSTANCE_PORT))
        _instance_socket.listen(1)
        return True
    except socket.error:
        return False

def find_project_dir():
    """Mencari direktori proyek trading bot secara dinamis & akurat"""
    candidates = []
    if getattr(sys, 'frozen', False):
        candidates.append(os.path.dirname(sys.executable))
    candidates.append(os.path.dirname(os.path.abspath(__file__)))
    candidates.extend([
        r"D:\SKRIPSI INFORMATIKA",
        r"C:\SKRIPSI_INFORMATIKA",
        r"C:\SKRIPSI INFORMATIKA",
        os.getcwd()
    ])
    for c in candidates:
        if c and os.path.exists(os.path.join(c, "Web_Dashboard_Server.py")):
            return c
    return candidates[0]

BASE_DIR = find_project_dir()
SERVER_SCRIPT = os.path.join(BASE_DIR, "Web_Dashboard_Server.py")
SUPERVISOR_SCRIPT = os.path.join(BASE_DIR, "Supervisor_Trading_Bot.py")

# Import webview secara aman (graceful fallback jika library belum ada di laptop)
HAS_WEBVIEW = False
try:
    import webview
    HAS_WEBVIEW = True
except Exception:
    HAS_WEBVIEW = False

def get_valid_python_exe():
    """Mendeteksi executable python / pythonw secara andal di semua varian instalasi Windows"""
    candidates = [
        shutil.which("pythonw"),
        shutil.which("python"),
        shutil.which("py"),
        os.path.expandvars(r"%LocalAppData%\Programs\Python\Python313\pythonw.exe"),
        os.path.expandvars(r"%LocalAppData%\Programs\Python\Python313\python.exe"),
        os.path.expandvars(r"%LocalAppData%\Programs\Python\Python312\pythonw.exe"),
        os.path.expandvars(r"%LocalAppData%\Programs\Python\Python312\python.exe"),
        os.path.expandvars(r"%LocalAppData%\Programs\Python\Python311\pythonw.exe"),
        os.path.expandvars(r"%LocalAppData%\Programs\Python\Python311\python.exe"),
        os.path.expandvars(r"%LocalAppData%\Programs\Python\Python310\pythonw.exe"),
        os.path.expandvars(r"%LocalAppData%\Programs\Python\Python310\python.exe"),
        r"C:\Program Files\Python313\pythonw.exe",
        r"C:\Program Files\Python313\python.exe",
        r"C:\Program Files\Python312\pythonw.exe",
        r"C:\Program Files\Python312\python.exe",
        r"C:\Program Files\Python311\pythonw.exe",
        r"C:\Program Files\Python311\python.exe",
        r"C:\Program Files\Python310\pythonw.exe",
        r"C:\Program Files\Python310\python.exe",
        r"C:\Python312\python.exe",
        r"C:\Python311\python.exe",
        r"C:\Python310\python.exe",
    ]
    for c in candidates:
        if c and os.path.exists(c) and not c.lower().endswith("trading_bot_dashboard.exe"):
            return c
    return "python"

def is_port_in_use(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(('127.0.0.1', port)) == 0

def is_backend_healthy():
    """Memverifikasi server port 5000 benar-benar merespons HTTP 200"""
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{PORT}/api/status", headers={'User-Agent': 'QuantLGB-HealthCheck'})
        with urllib.request.urlopen(req, timeout=1.0) as resp:
            return resp.status == 200
    except Exception:
        return False

def is_mt5_running():
    try:
        import psutil
        for p in psutil.process_iter(['name']):
            try:
                if 'terminal64' in (p.info['name'] or '').lower():
                    return True
            except Exception:
                pass
    except Exception:
        pass
    return False

def ensure_mt5_running():
    """Memastikan MetaTrader 5 menyala di background"""
    if is_mt5_running():
        return True

    candidates = [
        r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe",
        r"C:\Program Files\MetaTrader 5\terminal64.exe",
        r"C:\Program Files (x86)\MetaTrader 5 EXNESS\terminal64.exe",
        r"C:\Program Files (x86)\MetaTrader 5\terminal64.exe"
    ]
    for c in candidates:
        if os.path.exists(c):
            try:
                flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
                subprocess.Popen([c], creationflags=flags)
                print(f"[Desktop App] MetaTrader 5 berhasil dinyalakan: {c}")
                time.sleep(3)
                return True
            except Exception as e:
                print(f"[Desktop App] Gagal menyalakan MT5 ({c}): {e}")
    return False

def is_supervisor_running():
    try:
        import psutil
        for p in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                cmd = " ".join(p.info['cmdline'] or []).lower()
                if "supervisor_trading_bot.py" in cmd:
                    return True
            except Exception:
                pass
    except Exception:
        pass
    return False

def spawn_supervisor_process():
    """Menjalankan Supervisor_Trading_Bot.py sebagai background daemon mandiri (24 jam)"""
    if is_supervisor_running():
        return None
    py_exec = get_valid_python_exe()
    try:
        flags = (subprocess.CREATE_NO_WINDOW | getattr(subprocess, 'DETACHED_PROCESS', 8) | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 512)) if os.name == 'nt' else 0
        proc = subprocess.Popen(
            [py_exec, SUPERVISOR_SCRIPT],
            cwd=BASE_DIR,
            creationflags=flags
        )
        print(f"[Desktop App] Berhasil spawn Supervisor Trading Bot mandiri (PID: {proc.pid})")
        return proc
    except Exception as e:
        print(f"[Desktop App] Gagal spawn supervisor: {e}")
        return None

def spawn_backend_process():
    """Menjalankan Web_Dashboard_Server.py sebagai background process mandiri"""
    py_exec = get_valid_python_exe()
    try:
        log_path = os.path.join(BASE_DIR, "web_dashboard_server.log")
        log_f = open(log_path, "a", encoding="utf-8")
        flags = (subprocess.CREATE_NO_WINDOW | getattr(subprocess, 'DETACHED_PROCESS', 8) | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 512)) if os.name == 'nt' else 0
        proc = subprocess.Popen(
            [py_exec, SERVER_SCRIPT],
            cwd=BASE_DIR,
            stdout=log_f,
            stderr=subprocess.STDOUT,
            creationflags=flags
        )
        return proc
    except Exception as e:
        print(f"[Desktop App] Gagal spawn backend process: {e}")
        return None

def ensure_server_running():
    """Menjalankan seluruh ekosistem: MT5, Supervisor, dan Backend Server secara mandiri"""
    ensure_mt5_running()
    spawn_supervisor_process()

    if is_backend_healthy():
        print(f"[Desktop App] Backend Server QuantLGB terdeteksi aktif dan sehat di port {PORT}.")
        return None

    if not is_port_in_use(PORT):
        print(f"[Desktop App] Menyalakan Backend Server QuantLGB di port {PORT}...")
        spawn_backend_process()

    # Tunggu backend benar-benar merespons HTTP (maksimal 30 detik)
    for _ in range(60):
        time.sleep(0.5)
        if is_backend_healthy():
            print(f"[Desktop App] Backend Server berhasil menyala & merespons HTTP di port {PORT}!")
            return True

    return is_backend_healthy()

def server_keepalive_watchdog():
    """Watchdog: memastikan MT5, Supervisor, dan Backend tetap hidup 24/7 di latar belakang"""
    time.sleep(5)
    while True:
        try:
            time.sleep(4)
            ensure_mt5_running()

            if not is_supervisor_running():
                spawn_supervisor_process()

            if not is_port_in_use(PORT):
                print(f"[Desktop App Watchdog] Koneksi backend terputus! Menghidupkan kembali...")
                spawn_backend_process()
                for _ in range(20):
                    time.sleep(0.5)
                    if is_backend_healthy():
                        break
        except Exception:
            time.sleep(4)

def is_app_window_open():
    try:
        import psutil
        for p in psutil.process_iter(['name', 'cmdline']):
            try:
                cmd = " ".join(p.info['cmdline'] or []).lower()
                if "127.0.0.1:5000" in cmd and ("msedge" in cmd or "chrome" in cmd):
                    return True
            except Exception:
                pass
    except Exception:
        pass
    return False

def launch_standalone_app_window(target_url):
    """Membuka jendela mandiri aplikasi via Edge App Mode atau Chrome (100% Native Frameless, No Address Bar, Ultra Ringan)"""
    if is_app_window_open():
        print("[Desktop App] Jendela aplikasi sudah terbuka. Menghindari pembukaan ganda.")
        return True

    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    edge_args = [
        f"--app={target_url}",
        "--window-size=1440,900",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-background-networking",
        "--disable-features=TranslateUI",
        "--disable-extensions",
        "--disable-component-update"
    ]
    for c in candidates:
        if os.path.exists(c):
            try:
                cmd = [c] + edge_args
                subprocess.Popen(cmd)
                print(f"[Desktop App] Membuka jendela App Mode via: {c}")
                return True
            except Exception as e:
                print(f"[Desktop App] Gagal buka app mode: {e}")

    # Fallback jika tidak ada Edge/Chrome
    import webbrowser
    webbrowser.open(target_url)
    return True

def main():
    if not acquire_single_instance_lock():
        print("[Desktop App] QuantLGB Desktop App sudah aktif berjalan di latar belakang! Keluar untuk mencegah duplikasi.")
        sys.exit(0)

    ensure_server_running()

    # Jalankan watchdog di thread latar belakang
    watchdog_thread = threading.Thread(target=server_keepalive_watchdog, daemon=True)
    watchdog_thread.start()

    target_url = f"http://127.0.0.1:{PORT}/?t={int(time.time())}"

    # Pastikan backend sudah merespons sebelum membuka jendela GUI
    for _ in range(30):
        if is_backend_healthy():
            break
        time.sleep(0.5)

    # 1. Jika pywebview tersedia (seperti di PC), gunakan PyWebView murni
    if HAS_WEBVIEW:
        try:
            window_title = "QuantLGB — AI Trading Bot Dashboard (Figma Edition)"
            webview.settings['ALLOW_DOWNLOADS'] = True
            webview.settings['OPEN_DEVTOOLS_IN_DEBUG'] = False

            window = webview.create_window(
                title=window_title,
                url=target_url,
                width=1440,
                height=900,
                min_size=(1024, 680),
                resizable=True,
                fullscreen=False,
                background_color='#0B0F19',
                easy_drag=False
            )
            webview.start(gui='winforms', debug=False)
            return
        except Exception as e:
            print(f"[Desktop App] PyWebView info ({e}), beralih ke App Mode...")

    # 2. Fallback: Edge App Mode (100% frameless desktop window tanpa browser bar)
    launch_standalone_app_window(target_url)

if __name__ == '__main__':
    main()
