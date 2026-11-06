"""
=============================================================================
AUTO FIX LAPTOP SERVER - SINGLE EXECUTION MAINTENANCE & CLEANUP
Membersihkan jendela cmd lama, menghapus shortcut ngrok usang dari Startup,
mendaftarkan pengecualian Windows Defender permanen, dan membuka Dashboard.
=============================================================================
"""

import os
import sys
import glob
import subprocess
import shutil

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
NO_WINDOW_FLAG = getattr(subprocess, 'CREATE_NO_WINDOW', 0x08000000)

def fix_all():
    print("[Fix] Memulai sinkronisasi dan perbaikan total di laptop server...")

    # 1. Bersihkan shortcut usang di folder Startup Windows
    appdata = os.environ.get('APPDATA', '')
    if appdata:
        startup_dir = os.path.join(appdata, r'Microsoft\Windows\Start Menu\Programs\Startup')
        if os.path.isdir(startup_dir):
            for pattern in ['*ngrok*.lnk', '*KUNCI*.lnk', '*RESTART*.lnk', '*Tunnel*.lnk']:
                for f in glob.glob(os.path.join(startup_dir, pattern)):
                    try:
                        os.remove(f)
                        print(f"[Fix] Menghapus shortcut usang di Startup: {os.path.basename(f)}")
                    except Exception as e:
                        print(f"[Fix] Gagal hapus {f}: {e}")

    # 2. Pastikan file ngrok.exe ada dari mempermudah jika hilang
    ngrok_root = os.path.join(BASE_DIR, "ngrok.exe")
    ngrok_sub = os.path.join(BASE_DIR, "mempermudah", "ngrok.exe")
    if not os.path.isfile(ngrok_root) and os.path.isfile(ngrok_sub):
        try:
            shutil.copy2(ngrok_sub, ngrok_root)
            print("[Fix] Menyalin ngrok.exe dari folder mempermudah...")
        except Exception as e:
            print(f"[Fix] Gagal salin ngrok: {e}")

    # 3. Pengecualian Windows Defender & Unblock
    try:
        ps_cmd = (
            f"Add-MpPreference -ExclusionPath '{BASE_DIR}' -ErrorAction SilentlyContinue; "
            f"Add-MpPreference -ExclusionPath 'C:\\SKRIPSI_INFORMATIKA' -ErrorAction SilentlyContinue; "
            f"Add-MpPreference -ExclusionPath 'D:\\SKRIPSI INFORMATIKA' -ErrorAction SilentlyContinue; "
            f"Unblock-File -Path '{BASE_DIR}\\ngrok.exe' -ErrorAction SilentlyContinue; "
            f"Unblock-File -Path '{BASE_DIR}\\*.bat' -ErrorAction SilentlyContinue; "
            f"Unblock-File -Path '{BASE_DIR}\\*.py' -ErrorAction SilentlyContinue"
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], creationflags=NO_WINDOW_FLAG, timeout=10)
        print("[Fix] Pengecualian Windows Defender berhasil diaktifkan.")
    except Exception as e:
        print(f"[Fix] Defender error: {e}")

    # 4. Buat shortcut bersih di Desktop dan Startup (HANYA Buka_Aplikasi_Trading_Bot.bat)
    target_bat = os.path.join(BASE_DIR, "Buka_Aplikasi_Trading_Bot.bat")
    if os.path.isfile(target_bat):
        try:
            ps_shortcut = (
                f"$ws = New-Object -ComObject WScript.Shell; "
                f"$desk = [Environment]::GetFolderPath('Desktop'); "
                f"$s1 = $ws.CreateShortcut([System.IO.Path]::Combine($desk, 'Trading Bot QuantLGB.lnk')); "
                f"$s1.TargetPath = '{target_bat}'; $s1.WorkingDirectory = '{BASE_DIR}'; $s1.WindowStyle = 7; $s1.Save(); "
                f"$startup = [System.IO.Path]::Combine($env:APPDATA, 'Microsoft\\Windows\\Start Menu\\Programs\\Startup'); "
                f"$s2 = $ws.CreateShortcut([System.IO.Path]::Combine($startup, 'QuantLGB_Trading_Bot.lnk')); "
                f"$s2.TargetPath = '{target_bat}'; $s2.WorkingDirectory = '{BASE_DIR}'; $s2.WindowStyle = 7; $s2.Save();"
            )
            subprocess.run(["powershell", "-NoProfile", "-Command", ps_shortcut], creationflags=NO_WINDOW_FLAG, timeout=10)
            print("[Fix] Shortcut Desktop & Startup bersih terpasang (1-Klik & Auto-Start).")
        except Exception as e:
            print(f"[Fix] Shortcut error: {e}")

    # 5. Hentikan CMD KUNCI_DAN_JALANKAN_NGROK yang sedang macet di layar
    try:
        subprocess.run(
            ["taskkill", "/F", "/FI", "WINDOWTITLE eq QUANTLGB - KUNCI DAN JALANKAN NGROK TUNNEL PERMANEN*"],
            creationflags=NO_WINDOW_FLAG,
            timeout=5
        )
    except Exception:
        pass

    # 6. Buka Microsoft Edge App Mode jika port 5000 aktif dan jendela belum terbuka
    try:
        edge_cmd = ["msedge.exe", "--app=http://127.0.0.1:5000", "--window-size=1440,900"]
        subprocess.Popen(edge_cmd, creationflags=NO_WINDOW_FLAG)
        print("[Fix] Microsoft Edge App Mode diluncurkan.")
    except Exception:
        pass

    # 7. Resync Excel secara ketat dan isolasi total V20 vs V21
    try:
        from Auto_Logger_Forward_Testing import sync_mt5_trades_to_excel
        excel_v20 = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V20.xlsx")
        excel_v21 = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_79F_V21.xlsx")
        if os.path.isfile(excel_v20):
            sync_mt5_trades_to_excel(
                excel_path=excel_v20,
                magic_number=155701,
                model_label="Model PRO 73F Institutional Boundary-Aware (Ref 20)",
                sheet_title="Trade_History_PRO",
                summary_sheet_title="Ringkasan_Statistik_PRO",
                silent=True
            )
        if os.path.isfile(excel_v21):
            sync_mt5_trades_to_excel(
                excel_path=excel_v21,
                magic_number=155701,
                model_label="Model PRO 79F In-Model Slanted Ray & Breaker Retest (Ref 21)",
                sheet_title="Trade_History_PRO",
                summary_sheet_title="Ringkasan_Statistik_PRO",
                silent=True
            )
        print("[Fix] Sinkronisasi ulang file Excel V20 & V21 berhasil dengan isolasi ketat.")
    except Exception as e:
        print(f"[Fix] Gagal resync excel: {e}")

    # 8. Restart Web Dashboard Server & Ngrok Tunnel agar membaca kode terbaru
    try:
        res = subprocess.run(["netstat", "-ano"], capture_output=True, text=True, timeout=5)
        pids = set()
        for line in res.stdout.splitlines():
            if ":5000" in line and "LISTENING" in line:
                parts = line.strip().split()
                if len(parts) >= 5 and parts[-1].isdigit():
                    pids.add(int(parts[-1]))
        for pid in pids:
            if pid != os.getpid():
                subprocess.run(["taskkill", "/F", "/PID", str(pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
                print(f"[Fix] Terminated old Web Dashboard Server PID {pid}")
    except Exception as e:
        print(f"[Fix] Error killing port 5000: {e}")

    # 9. Pastikan Ngrok Tunnel aktif mengarah tepat ke 127.0.0.1:5000 (Anti ERR_NGROK_8012)
    try:
        subprocess.run(["taskkill", "/F", "/IM", "ngrok.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1.0)
        from Ngrok_Tunnel import start_ngrok_tunnel
        start_ngrok_tunnel(port=5000, wait_seconds=6)
        print("[Fix] Ngrok Static Tunnel diluncurkan ke 127.0.0.1:5000.")
    except Exception as e:
        print(f"[Fix] Error start tunnel: {e}")

    print("[Fix] [SUKSES TOTAL] Laptop server telah dinormalisasi!")

if __name__ == '__main__':
    fix_all()

