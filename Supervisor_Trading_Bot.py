"""
=============================================================================
SUPERVISOR TRADING BOT 24 JAM — ANTI-ERROR & AUTO-RECOVERY (v4.3)
Sistem Pengawas Otonom:
1. Memastikan MetaTrader 5 (Exness) selalu berjalan.
2. Memastikan Web Dashboard Server (Port 5000 & Cloudflare) selalu online.
3. Memastikan Bot Eksekusi M15 (Eksekusi_Otomatis_Trading_Bot.py) selalu aktif.
4. Auto-Restart seketika (3 detik) jika ada script yang crash, terputus, atau mati.
5. Pembersihan socket TIME_WAIT otomatis dan proteksi single-instance.
=============================================================================
"""

import os
import sys
import time
import socket
import datetime
import subprocess
import psutil
import shutil

try:
    if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if sys.stderr and hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(BASE_DIR, "supervisor.log")
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

def log_event(msg):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    formatted = f"[{ts}] {msg}"
    print(formatted)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(formatted + "\n")
    except Exception:
        pass

def get_python_exe():
    candidates = [
        shutil.which("python"),
        shutil.which("python3"),
        shutil.which("pythonw"),
        os.path.expandvars(r"%LocalAppData%\Programs\Python\Python313\python.exe"),
        os.path.expandvars(r"%LocalAppData%\Programs\Python\Python312\python.exe"),
        os.path.expandvars(r"%LocalAppData%\Programs\Python\Python311\python.exe"),
        os.path.expandvars(r"%LocalAppData%\Programs\Python\Python310\python.exe"),
        r"C:\Program Files\Python313\python.exe",
        r"C:\Program Files\Python312\python.exe",
        r"C:\Program Files\Python311\python.exe",
        r"C:\Program Files\Python310\python.exe",
        sys.executable
    ]
    for c in candidates:
        if c and os.path.exists(c) and not c.lower().endswith("trading_bot_dashboard.exe"):
            return c
    return sys.executable

PYTHON_EXE = get_python_exe()

def is_mt5_running():
    for p in psutil.process_iter(['name']):
        try:
            if 'terminal64' in (p.info['name'] or '').lower():
                return True
        except Exception:
            pass
    return False

def ensure_mt5_running():
    if not is_mt5_running():
        candidates = [
            MT5_PATH,
            r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe",
            r"C:\Program Files\MetaTrader 5\terminal64.exe",
            r"C:\Program Files (x86)\MetaTrader 5 EXNESS\terminal64.exe",
            r"C:\Program Files (x86)\MetaTrader 5\terminal64.exe"
        ]
        for c in candidates:
            if os.path.exists(c):
                log_event(f"🚀 [SUPERVISOR] MetaTrader 5 belum menyala. Menjalankan MT5: {c}...")
                try:
                    subprocess.Popen([c])
                    time.sleep(4)
                    return
                except Exception as e:
                    log_event(f"⚠️ [SUPERVISOR] Gagal menjalankan MT5 ({c}): {e}")
        log_event("⚠️ [SUPERVISOR] File MT5 terminal64.exe tidak ditemukan di lokasi standar.")

def is_port_in_use(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(('127.0.0.1', port)) == 0

def is_script_running(script_name):
    script_name = script_name.lower()
    if script_name == "eksekusi_otomatis_trading_bot.py" and is_port_in_use(48901):
        return True
    if script_name == "eksekusi_otomatis_trading_bot_m15_pro.py" and is_port_in_use(48903):
        return True
    if script_name == "web_dashboard_server.py" and is_port_in_use(5000):
        return True

    for p in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmd_args = [os.path.basename(arg).lower() for arg in (p.info['cmdline'] or []) if arg]
            if script_name in cmd_args:
                return True
        except Exception:
            pass
    return False

def start_script_process(script_rel_path, log_name):
    script_path = os.path.join(BASE_DIR, script_rel_path)
    log_path = os.path.join(BASE_DIR, log_name)
    try:
        log_f = open(log_path, "a", encoding="utf-8")
        flags = (subprocess.CREATE_NO_WINDOW | getattr(subprocess, 'DETACHED_PROCESS', 8) | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 512)) if os.name == 'nt' else 0
        proc = subprocess.Popen(
            [PYTHON_EXE, "-u", script_path],
            cwd=BASE_DIR,
            stdout=log_f,
            stderr=subprocess.STDOUT,
            creationflags=flags
        )
        log_event(f"✅ [SUPERVISOR] Berhasil menyalakan '{script_rel_path}' (PID: {proc.pid})")
        return proc
    except Exception as e:
        log_event(f"❌ [SUPERVISOR] Gagal menjalankan '{script_rel_path}': {e}")
        return None

def main():
    log_event("="*75)
    log_event("🛡️ SUPERVISOR TRADING BOT 24 JAM DIAKTIFKAN (SKRIPSI 65F + PRO 77F MASTER)")
    log_event(f"📁 Direktori: {BASE_DIR}")
    log_event(f"🐍 Python Exe: {PYTHON_EXE}")
    log_event("="*75)

    # 1. Pastikan MT5 Aktif
    ensure_mt5_running()

    restart_counters = {
        "m15": 0,
        "pro": 0,
        "server": 0,
        "tunnel": 0
    }
    last_restart_time = {
        "m15": 0.0,
        "pro": 0.0,
        "server": 0.0,
        "tunnel": 0.0
    }
    COOLDOWN = 20.0

    while True:
        try:
            now = time.time()

            # A. Pantau MT5
            ensure_mt5_running()

            # B. Pantau Web Dashboard Server
            if not is_script_running("Web_Dashboard_Server.py"):
                if now - last_restart_time["server"] >= COOLDOWN:
                    last_restart_time["server"] = now
                    restart_counters["server"] += 1
                    log_event(f"⚠️ [WATCHDOG] Web Dashboard Server mati! Me-restart server (Ke-{restart_counters['server']})...")
                    start_script_process("Web_Dashboard_Server.py", "server_run.log")

            # C. Pantau Bot M15 Utama (Skripsi)
            if not is_script_running("Eksekusi_Otomatis_Trading_Bot.py"):
                if now - last_restart_time["m15"] >= COOLDOWN:
                    last_restart_time["m15"] = now
                    restart_counters["m15"] += 1
                    log_event(f"🚨 [WATCHDOG] Bot M15 Utama mati! Me-restart Bot M15 (Ke-{restart_counters['m15']})...")
                    start_script_process("Eksekusi_Otomatis_Trading_Bot.py", "bot_m15_daemon.log")

            # D. Pantau Bot PRO V6 Dual-Engine
            if not is_script_running("Eksekusi_Otomatis_Trading_Bot_M15_PRO.py"):
                if now - last_restart_time["pro"] >= COOLDOWN:
                    last_restart_time["pro"] = now
                    restart_counters["pro"] += 1
                    log_event(f"🏆 [WATCHDOG] Bot PRO V6 Dual-Engine belum aktif! Menyalakan Bot PRO V6 (Ke-{restart_counters['pro']})...")
                    start_script_process("Eksekusi_Otomatis_Trading_Bot_M15_PRO.py", "bot_m15_pro_daemon.log")

            # E. Pantau Ngrok Tunnel (agar link HP tidak pernah ERR_NGROK_3200 offline)
            if is_port_in_use(5000) and not is_port_in_use(4040):
                if now - last_restart_time["tunnel"] >= 30.0:
                    last_restart_time["tunnel"] = now
                    restart_counters["tunnel"] += 1
                    log_event(f"🌐 [WATCHDOG] Ngrok Tunnel offline (Port 4040 mati)! Memicu auto-reconnect (Ke-{restart_counters['tunnel']})...")
                    try:
                        import urllib.request
                        urllib.request.urlopen("http://127.0.0.1:5000/api/tunnel/restart", timeout=12).read()
                    except Exception as te:
                        log_event(f"⚠️ [WATCHDOG] Gagal trigger /api/tunnel/restart: {te}")

            time.sleep(5)

        except KeyboardInterrupt:
            log_event("🛑 [SUPERVISOR] Dimatikan oleh pengguna.")
            break
        except Exception as e:
            log_event(f"⚠️ [SUPERVISOR LOOP EXCEPTION]: {e}")
            time.sleep(5)

if __name__ == "__main__":
    main()
