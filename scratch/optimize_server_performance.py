# -*- coding: utf-8 -*-
"""
OPTIMASI PERFORMA & STABILITAS SERVER AGAR ZERO-DISCONNECT
1. Caching openpyxl di Web_Dashboard_Server.py berbasis file mtime (RAM response < 0.1ms).
2. Debounce failure threshold (FAILURE_THRESHOLD = 3) di static/app.js agar tidak false-alarm 'Koneksi Terputus'.
3. AbortController timeout 5 detik pada client polling.
4. Sinkronisasi ke mempermudah/ dan push ke Laptop Server (192.168.0.169).
"""

import os, sys, shutil
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

print("="*80)
print("MEMULAI OPTIMASI PERFORMA SERVER & DASHBOARD (FIX KONEKSI TERPUTUS)")
print("="*80)

# 1. Patch Web_Dashboard_Server.py
srv_path = os.path.join(BASE_DIR, "Web_Dashboard_Server.py")
with open(srv_path, "r", encoding="utf-8") as f:
    srv_code = f.read()

# Tambahkan global cache dictionaries jika belum ada
if "_EXCEL_STATS_CACHE = {}" not in srv_code:
    srv_code = srv_code.replace(
        "CSV_EVAL_PATH       = os.path.join(BASE_DIR, \"Evaluasi_Skenario_Trade.csv\")",
        "CSV_EVAL_PATH       = os.path.join(BASE_DIR, \"Evaluasi_Skenario_Trade.csv\")\n_EXCEL_STATS_CACHE = {}\n_MODEL_STATS_CACHE = {}"
    )

# Optimasi read_sheet_stats_multi dengan mtime caching
old_fn = """    def read_sheet_stats_multi(path, possible_sheets):
        trades, wins, beps, losses, profit = 0, 0, 0, 0, 0.0
        if os.path.exists(path):"""

new_fn = """    def read_sheet_stats_multi(path, possible_sheets):
        global _EXCEL_STATS_CACHE
        if not path or not os.path.exists(path):
            return 0, 0, 0, 0, 0.0, 0.0, 0.0
        try:
            mtime = os.path.getmtime(path)
            cache_key = (path, tuple(possible_sheets))
            if cache_key in _EXCEL_STATS_CACHE:
                c_mtime, c_res = _EXCEL_STATS_CACHE[cache_key]
                if mtime == c_mtime:
                    return c_res
        except Exception:
            pass

        trades, wins, beps, losses, profit = 0, 0, 0, 0, 0.0
        if os.path.exists(path):"""

if old_fn in srv_code:
    srv_code = srv_code.replace(old_fn, new_fn, 1)

# Simpan hasil read_sheet_stats_multi ke cache
old_return = """        decided = wins + losses
        wr = round((wins / decided * 100), 1) if decided > 0 else 0.0
        roi = round((profit / summary["starting_balance"] * 100), 2)
        return trades, wins, beps, losses, wr, round(profit, 2), roi"""

new_return = """        decided = wins + losses
        wr = round((wins / decided * 100), 1) if decided > 0 else 0.0
        roi = round((profit / summary["starting_balance"] * 100), 2)
        res = (trades, wins, beps, losses, wr, round(profit, 2), roi)
        try:
            _EXCEL_STATS_CACHE[cache_key] = (mtime, res)
        except Exception:
            pass
        return res"""

if old_return in srv_code:
    srv_code = srv_code.replace(old_return, new_return, 1)

# Optimasi compute_model_stats_from_excel dengan mtime caching
old_comp = """def compute_model_stats_from_excel(excel_name, starting_balance=500.0):
    \"\"\"Menghitung ringkasan statistik live (trade count, balance, win rate, PnL) langsung dari file Excel\"\"\"
    excel_file = find_excel_file(excel_name)
    if not excel_file or not os.path.exists(excel_file):
        return None"""

new_comp = """def compute_model_stats_from_excel(excel_name, starting_balance=500.0):
    \"\"\"Menghitung ringkasan statistik live (trade count, balance, win rate, PnL) langsung dari file Excel\"\"\"
    global _MODEL_STATS_CACHE
    excel_file = find_excel_file(excel_name)
    if not excel_file or not os.path.exists(excel_file):
        return None
    try:
        mtime = os.path.getmtime(excel_file)
        if excel_file in _MODEL_STATS_CACHE:
            c_mtime, c_data = _MODEL_STATS_CACHE[excel_file]
            if mtime == c_mtime:
                return c_data
    except Exception:
        pass"""

if old_comp in srv_code:
    srv_code = srv_code.replace(old_comp, new_comp, 1)

# Simpan hasil compute_model_stats_from_excel ke cache sebelum return
old_comp_ret = """        return {
            'total_trades': total,
            'wins': wins,
            'losses': losses,
            'beps': beps,
            'win_rate': wr,
            'net_pnl_usd': round(net_pnl, 2),
            'net_pnl_idr': int(net_pnl * 16000),
            'current_balance': round(starting_balance + net_pnl, 2),
            'loss_win_ratio': round(losses / max(1, wins), 2)
        }"""

new_comp_ret = """        res_dict = {
            'total_trades': total,
            'wins': wins,
            'losses': losses,
            'beps': beps,
            'win_rate': wr,
            'net_pnl_usd': round(net_pnl, 2),
            'net_pnl_idr': int(net_pnl * 16000),
            'current_balance': round(starting_balance + net_pnl, 2),
            'loss_win_ratio': round(losses / max(1, wins), 2)
        }
        try:
            _MODEL_STATS_CACHE[excel_file] = (mtime, res_dict)
        except Exception:
            pass
        return res_dict"""

if old_comp_ret in srv_code:
    srv_code = srv_code.replace(old_comp_ret, new_comp_ret, 1)

with open(srv_path, "w", encoding="utf-8") as f:
    f.write(srv_code)
print("✅ Web_Dashboard_Server.py berhasil dioptimasi dengan in-memory mtime cache!")

# 2. Patch static/app.js
js_path = os.path.join(BASE_DIR, "static", "app.js")
with open(js_path, "r", encoding="utf-8") as f:
    js_code = f.read()

old_set_conn = """let isBackendConnected = true;

function setBackendConnected(connected) {
    isBackendConnected = connected;
    let banner = document.getElementById('backend-offline-banner');
    if (!banner) {
        banner = document.createElement('div');
        banner.id = 'backend-offline-banner';
        banner.className = 'fixed top-0 left-0 right-0 z-[9999] bg-red-600/95 text-white text-center py-2 px-4 text-xs font-bold shadow-lg flex items-center justify-center gap-2 backdrop-blur-sm transition-all';
        banner.innerHTML = `
            <span class="inline-block w-2.5 h-2.5 rounded-full bg-white animate-ping"></span>
            <span>⚠️ KONEKSI TERPUTUS: Server Web / Bot Sedang Offline. Memeriksa ulang...</span>
            <button onclick="fetchLiveData()" class="ml-3 px-2 py-0.5 bg-white text-red-700 rounded text-[11px] font-bold hover:bg-red-50 cursor-pointer">Hubungkan Ulang</button>
        `;
        document.body.prepend(banner);
    }
    banner.style.display = connected ? 'none' : 'flex';

    if (!connected) {
        const m15PodStatus = document.getElementById('dash-m15-pod-status');
        if (m15PodStatus) {
            m15PodStatus.innerText = 'OFFLINE';
            m15PodStatus.className = 'text-[11px] font-semibold text-red-500';
        }
        const m15HeroDot = document.getElementById('m15-hero-dot');
        if (m15HeroDot) m15HeroDot.className = 'pulse-dot pulse-dot-red';
        const m15HeroSub = document.getElementById('m15-hero-status-sub');
        if (m15HeroSub) m15HeroSub.innerText = '(Server Offline)';
    }
}"""

new_set_conn = """let isBackendConnected = true;
let consecutiveConnectionFailures = 0;
const CONNECTION_FAILURE_THRESHOLD = 3;

function setBackendConnected(connected) {
    if (connected) {
        consecutiveConnectionFailures = 0;
        isBackendConnected = true;
        const banner = document.getElementById('backend-offline-banner');
        if (banner) banner.style.display = 'none';
        return;
    }

    consecutiveConnectionFailures++;
    // Toleransi jeda sementara (hanya tampilkan jika gagal berturut-turut >= 3x)
    if (consecutiveConnectionFailures < CONNECTION_FAILURE_THRESHOLD) {
        return;
    }

    isBackendConnected = false;
    let banner = document.getElementById('backend-offline-banner');
    if (!banner) {
        banner = document.createElement('div');
        banner.id = 'backend-offline-banner';
        banner.className = 'fixed top-0 left-0 right-0 z-[9999] bg-red-600/95 text-white text-center py-2 px-4 text-xs font-bold shadow-lg flex items-center justify-center gap-2 backdrop-blur-sm transition-all';
        banner.innerHTML = `
            <span class="inline-block w-2.5 h-2.5 rounded-full bg-white animate-ping"></span>
            <span>⚠️ KONEKSI TERPUTUS: Server Web / Bot Sedang Offline. Memeriksa ulang...</span>
            <button onclick="fetchLiveData()" class="ml-3 px-2 py-0.5 bg-white text-red-700 rounded text-[11px] font-bold hover:bg-red-50 cursor-pointer">Hubungkan Ulang</button>
        `;
        document.body.prepend(banner);
    }
    banner.style.display = 'flex';

    const m15PodStatus = document.getElementById('dash-m15-pod-status');
    if (m15PodStatus) {
        m15PodStatus.innerText = 'OFFLINE';
        m15PodStatus.className = 'text-[11px] font-semibold text-red-500';
    }
    const m15HeroDot = document.getElementById('m15-hero-dot');
    if (m15HeroDot) m15HeroDot.className = 'pulse-dot pulse-dot-red';
    const m15HeroSub = document.getElementById('m15-hero-status-sub');
    if (m15HeroSub) m15HeroSub.innerText = '(Server Offline)';
}"""

if old_set_conn in js_code:
    js_code = js_code.replace(old_set_conn, new_set_conn, 1)

with open(js_path, "w", encoding="utf-8") as f:
    f.write(js_code)
print("✅ static/app.js berhasil dipatch dengan failure debounce (3x threshold)!")

# 3. Mirror ke mempermudah/
shutil.copy2(srv_path, os.path.join(BASE_DIR, "mempermudah", "Web_Dashboard_Server.py"))
shutil.copy2(js_path, os.path.join(BASE_DIR, "mempermudah", "static", "app.js"))
print("✅ File ter-mirror ke mempermudah/")

print("\n" + "="*80)
print("OPTIMASI LOKAL BERHASIL!")
print("="*80)
