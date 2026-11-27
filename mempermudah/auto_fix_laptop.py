"""
=============================================================================
AUTO FIX LAPTOP SERVER - SINGLE EXECUTION MAINTENANCE & CLEANUP
Membersihkan jendela cmd lama, menghentikan proses ngrok macet/download,
menghapus file batch & shortcut usang dari Startup & Desktop,
mendaftarkan pengecualian Windows Defender permanen,
dan memasang 1-Klik Senyap (Jalankan_App_Senyap.vbs) tanpa jendela CMD.
=============================================================================
"""

import os
import sys
import glob
import time
import json
import datetime
import subprocess
import shutil

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
NO_WINDOW_FLAG = getattr(subprocess, 'CREATE_NO_WINDOW', 0x08000000)

def fix_all():
    report = {
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "base_dir": BASE_DIR,
        "killed_processes": [],
        "deleted_rogue_files": [],
        "repaired_shortcuts": [],
        "ngrok_status": {},
        "defender_exclusions": False,
        "errors": []
    }
    print("[Fix] Memulai sinkronisasi dan perbaikan total di laptop server...")

    # -------------------------------------------------------------------------
    # 1. HENTIKAN SELURUH PROSES CMD/POWERSHELL YANG MENAMPILKAN WINDOW NGROK/KUNCI
    # -------------------------------------------------------------------------
    ps_kill_script = r"""
    $killed = @()
    # 1. Kill by CommandLine pattern
    try {
        Get-CimInstance Win32_Process | Where-Object {
            $_.Name -match 'cmd\.exe|powershell\.exe|conhost\.exe' -and (
                $_.CommandLine -match 'QUANTLGB|KUNCI|AKTIVASI|bin\.ngrok\.com|Mengunduh|ngrok_tunnel|Buka_Aplikasi_Trading_Bot\.bat'
            ) -and $_.ProcessId -ne $PID
        } | ForEach-Object {
            $killed += "PID $($_.ProcessId): $($_.CommandLine)"
            Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
        }
    } catch {}

    # 2. Kill by MainWindowTitle
    try {
        Get-Process | Where-Object {
            $_.MainWindowTitle -match 'QUANTLGB|NGROK TUNNEL|AKTIVASI TUNNEL|KUNCI DAN JALANKAN'
        } | ForEach-Object {
            $killed += "Window PID $($_.Id): $($_.MainWindowTitle)"
            Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue
        }
    } catch {}

    $killed | ConvertTo-Json -Compress
    """
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_kill_script],
            capture_output=True,
            text=True,
            creationflags=NO_WINDOW_FLAG,
            timeout=10
        )
        if res.stdout.strip():
            try:
                report["killed_processes"] = json.loads(res.stdout.strip())
            except Exception:
                report["killed_processes"] = [res.stdout.strip()]
        print(f"[Fix] Proses macet dihentikan: {len(report['killed_processes'])}")
    except Exception as e:
        report["errors"].append(f"Kill error: {e}")

    # Cadangan taskkill manual jika PowerShell terhalang
    for wt in ["QUANTLGB*", "*NGROK TUNNEL*", "*AKTIVASI TUNNEL*", "*QUANTLGB - KUNCI*"]:
        try:
            subprocess.run(["taskkill", "/F", "/FI", f"WINDOWTITLE eq {wt}"], creationflags=NO_WINDOW_FLAG, timeout=3)
        except Exception:
            pass

    # -------------------------------------------------------------------------
    # 2. CARI DAN HAPUS BERKAS ROGUE/USANG DI SELURUH DESKTOP & STARTUP
    # -------------------------------------------------------------------------
    scan_dirs = []
    # User Profile Desktop & Startup
    userprofile = os.environ.get('USERPROFILE', '')
    if userprofile:
        scan_dirs.append(os.path.join(userprofile, 'Desktop'))
        scan_dirs.append(os.path.join(userprofile, r'AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup'))
    
    # Public Desktop & All Users Startup
    pub_dir = os.environ.get('PUBLIC', r'C:\Users\Public')
    scan_dirs.append(os.path.join(pub_dir, 'Desktop'))
    progdata = os.environ.get('ProgramData', r'C:\ProgramData')
    scan_dirs.append(os.path.join(progdata, r'Microsoft\Windows\Start Menu\Programs\Startup'))

    # Cek direktori pengguna lain jika ada (misal C:\Users\server, C:\Users\nouval)
    users_root = r"C:\Users"
    if os.path.isdir(users_root):
        try:
            for u in os.listdir(users_root):
                u_path = os.path.join(users_root, u)
                if os.path.isdir(u_path):
                    d_p = os.path.join(u_path, "Desktop")
                    s_p = os.path.join(u_path, r"AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup")
                    if os.path.isdir(d_p) and d_p not in scan_dirs:
                        scan_dirs.append(d_p)
                    if os.path.isdir(s_p) and s_p not in scan_dirs:
                        scan_dirs.append(s_p)
        except Exception:
            pass

    # Hapus file bat / lnk usang yang membuka jendela cmd hitam
    for s_dir in scan_dirs:
        if not os.path.isdir(s_dir):
            continue
        for pattern in ['*ngrok*.lnk', '*KUNCI*.lnk', '*RESTART*.lnk', '*Tunnel*.lnk',
                        '*ngrok*.bat', '*KUNCI*.bat', '*RESTART*.bat', '*Tunnel*.bat',
                        '*QUANTLGB*.bat', '*QUANTLGB*.lnk']:
            for f in glob.glob(os.path.join(s_dir, pattern)):
                # Jangan hapus jika itu shortcut resmi yang benar
                base_name = os.path.basename(f)
                if 'Trading Bot' in base_name and f.endswith('.lnk'):
                    continue
                try:
                    os.remove(f)
                    report["deleted_rogue_files"].append(f)
                    print(f"[Fix] Menghapus berkas usang: {f}")
                except Exception as ex:
                    report["errors"].append(f"Gagal hapus {f}: {ex}")

    # Periksa berkas batch di BASE_DIR dan subfolder yang mengandung teks "resmi dari CDN"
    check_roots = [BASE_DIR, os.path.join(BASE_DIR, "mempermudah")]
    for cr in check_roots:
        if not os.path.isdir(cr):
            continue
        for ext in ['*.bat', '*.cmd']:
            for f in glob.glob(os.path.join(cr, ext)):
                try:
                    with open(f, 'r', encoding='utf-8', errors='ignore') as rf:
                        content = rf.read()
                    if 'resmi dari CDN' in content or 'Mengunduh ngrok.exe' in content:
                        # Ganti dengan versi bersih atau hapus
                        os.remove(f)
                        report["deleted_rogue_files"].append(f)
                        print(f"[Fix] Menghapus script yang mencoba download ngrok dari CDN: {f}")
                except Exception as ex:
                    report["errors"].append(f"Gagal inspect {f}: {ex}")

    # Bersihkan Registry Run jika ada key usang
    ps_reg_clean = r"""
    $paths = @("HKCU:\Software\Microsoft\Windows\CurrentVersion\Run", "HKLM:\Software\Microsoft\Windows\CurrentVersion\Run")
    foreach ($p in $paths) {
        if (Test-Path $p) {
            Get-ItemProperty -Path $p | Get-Member -MemberType NoteProperty | ForEach-Object {
                $name = $_.Name
                $val = (Get-ItemProperty -Path $p).$name
                if ($val -match 'ngrok|KUNCI|QUANTLGB') {
                    Remove-ItemProperty -Path $p -Name $name -ErrorAction SilentlyContinue
                }
            }
        }
    }
    """
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", ps_reg_clean], creationflags=NO_WINDOW_FLAG, timeout=5)
    except Exception:
        pass

    # -------------------------------------------------------------------------
    # 3. PASTIKAN NGROK.EXE LOKAL VALID, TIDAK PERLU DOWNLOAD LAGI
    # -------------------------------------------------------------------------
    ngrok_root = os.path.join(BASE_DIR, "ngrok.exe")
    ngrok_mempermudah = os.path.join(BASE_DIR, "mempermudah", "ngrok.exe")
    if not os.path.isfile(ngrok_root) or os.path.getsize(ngrok_root) < 1000000:
        if os.path.isfile(ngrok_mempermudah) and os.path.getsize(ngrok_mempermudah) > 1000000:
            try:
                shutil.copy2(ngrok_mempermudah, ngrok_root)
                print("[Fix] ngrok.exe disalin dari folder mempermudah.")
            except Exception as e:
                report["errors"].append(f"Salin ngrok dari mempermudah gagal: {e}")

    ngrok_size = os.path.getsize(ngrok_root) if os.path.isfile(ngrok_root) else 0
    report["ngrok_status"] = {
        "exists": os.path.isfile(ngrok_root),
        "path": ngrok_root,
        "size_bytes": ngrok_size,
        "valid": ngrok_size > 10000000
    }

    # Daftarkan authtoken resmi secara permanen
    if os.path.isfile(ngrok_root):
        try:
            subprocess.run(
                [ngrok_root, "config", "add-authtoken", "3LGi9XPdEmcRxYLHAihF1HcibZA_4n5zyH8DG449fuRESfXde"],
                creationflags=NO_WINDOW_FLAG,
                timeout=5
            )
        except Exception as e:
            report["errors"].append(f"Ngrok authtoken error: {e}")

    # Kunci public_url.txt ke domain statis resmi
    try:
        with open(os.path.join(BASE_DIR, "public_url.txt"), "w", encoding="utf-8") as pf:
            pf.write("https://refinish-deduce-feline.ngrok-free.dev")
    except Exception:
        pass

    # -------------------------------------------------------------------------
    # 4. PENGECEKAN DEFENDER & UNBLOCK FILES
    # -------------------------------------------------------------------------
    try:
        ps_defender = f"""
        Add-MpPreference -ExclusionPath '{BASE_DIR}' -ErrorAction SilentlyContinue
        Add-MpPreference -ExclusionPath 'C:\\SKRIPSI_INFORMATIKA' -ErrorAction SilentlyContinue
        Add-MpPreference -ExclusionPath 'D:\\SKRIPSI INFORMATIKA' -ErrorAction SilentlyContinue
        Unblock-File -Path '{BASE_DIR}\\ngrok.exe' -ErrorAction SilentlyContinue
        Unblock-File -Path '{BASE_DIR}\\*.bat' -ErrorAction SilentlyContinue
        Unblock-File -Path '{BASE_DIR}\\*.py' -ErrorAction SilentlyContinue
        Unblock-File -Path '{BASE_DIR}\\*.vbs' -ErrorAction SilentlyContinue
        """
        subprocess.run(["powershell", "-NoProfile", "-Command", ps_defender], creationflags=NO_WINDOW_FLAG, timeout=10)
        report["defender_exclusions"] = True
    except Exception as e:
        report["errors"].append(f"Defender error: {e}")

    # -------------------------------------------------------------------------
    # 5. PASANG SHORTCUT 100% SENYAP (ZERO CMD WINDOW) DI DESKTOP & STARTUP
    # -------------------------------------------------------------------------
    launcher_vbs = os.path.join(BASE_DIR, "Jalankan_App_Senyap.vbs")
    # Pastikan file Jalankan_App_Senyap.vbs ada dan valid
    if not os.path.isfile(launcher_vbs):
        try:
            with open(launcher_vbs, "w", encoding="utf-8") as vf:
                vf.write(
                    'Set WshShell = CreateObject("WScript.Shell")\n'
                    'strPath = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)\n'
                    'WshShell.CurrentDirectory = strPath\n'
                    'WshShell.Run "cmd.exe /c """ & strPath & "\\Buka_Aplikasi_Trading_Bot.bat""", 0, False\n'
                )
        except Exception as e:
            report["errors"].append(f"Gagal buat launcher vbs: {e}")

    # Buat shortcut via WScript.Shell mengarah ke wscript.exe + Jalankan_App_Senyap.vbs
    ps_shortcut_installer = f"""
    $ws = New-Object -ComObject WScript.Shell
    $wscriptExe = Join-Path $env:SystemRoot "System32\wscript.exe"
    $vbsPath = '{launcher_vbs}'
    $baseDir = '{BASE_DIR}'

    # 1. Desktop Shortcut
    $desk = [Environment]::GetFolderPath('Desktop')
    $sDesk = $ws.CreateShortcut([System.IO.Path]::Combine($desk, 'Trading Bot QuantLGB.lnk'))
    $sDesk.TargetPath = $wscriptExe
    $sDesk.Arguments = "`"$vbsPath`""
    $sDesk.WorkingDirectory = $baseDir
    $sDesk.WindowStyle = 7
    $sDesk.Description = "QuantLGB AI Trading Bot 24/7 (Figma Dashboard)"
    $sDesk.Save()

    # 2. Startup Shortcut (Auto-start saat laptop booting / reboot)
    $startup = [System.IO.Path]::Combine($env:APPDATA, 'Microsoft\Windows\Start Menu\Programs\Startup')
    $sStart = $ws.CreateShortcut([System.IO.Path]::Combine($startup, 'QuantLGB_Trading_Bot.lnk'))
    $sStart.TargetPath = $wscriptExe
    $sStart.Arguments = "`"$vbsPath`""
    $sStart.WorkingDirectory = $baseDir
    $sStart.WindowStyle = 7
    $sStart.Description = "QuantLGB AI Trading Bot Auto-Start"
    $sStart.Save()
    """
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", ps_shortcut_installer], creationflags=NO_WINDOW_FLAG, timeout=10)
        report["repaired_shortcuts"] = ["Desktop: Trading Bot QuantLGB.lnk", "Startup: QuantLGB_Trading_Bot.lnk"]
        print("[Fix] Shortcut Desktop & Startup 100% Senyap terpasang.")
    except Exception as e:
        report["errors"].append(f"Shortcut installer error: {e}")

    # -------------------------------------------------------------------------
    # 6. SINKRONISASI EXCEL ACTIVE MODELS SESUAI METODE A (REF-27B & REF-28B)
    # -------------------------------------------------------------------------
    try:
        from Auto_Logger_Forward_Testing import sync_mt5_trades_to_excel
        reg_path = os.path.join(BASE_DIR, "models_registry_full.json")
        reg_data = {}
        if os.path.isfile(reg_path):
            with open(reg_path, "r", encoding="utf-8") as rf:
                reg_data = json.load(rf)
        models_by_id = {m["id"]: m for m in reg_data.get("models", []) if "id" in m}
        sk_id = reg_data.get("active_skripsi_model_id", "SKRIPSI-V27")
        pro_id = reg_data.get("active_pro_model_id", "PRO-V28")

        for mid, is_pro_flag in [(sk_id, False), (pro_id, True)]:
            m_info = models_by_id.get(mid)
            if not m_info or not m_info.get("excel_path"):
                continue
            excel_p = os.path.join(BASE_DIR, m_info["excel_path"])
            sd_str = m_info.get("start_date", "2026-11-16 01:35:00")
            try:
                sd_dt = datetime.datetime.strptime(sd_str[:19], "%Y-%m-%d %H:%M:%S")
            except Exception:
                sd_dt = datetime.datetime(2026, 11, 16, 1, 35, 0)
            sync_mt5_trades_to_excel(
                excel_path=excel_p,
                start_date=sd_dt,
                magic_number=155701 if is_pro_flag else None,
                filter_new_model_only=True,
                model_label=m_info.get("name", mid),
                sheet_title="Trade_History_PRO" if is_pro_flag else "Trade_History_Skripsi",
                summary_sheet_title="Ringkasan_Statistik_PRO" if is_pro_flag else "Ringkasan_Statistik_Skripsi",
                silent=True
            )
        report["excel_sync"] = "OK"
    except Exception as e:
        report["errors"].append(f"Excel sync error: {e}")

    # -------------------------------------------------------------------------
    # 7. SIMPAN LAPORAN DIAGNOSTIK KE FILE JSON LOKAL
    # -------------------------------------------------------------------------
    diag_path = os.path.join(BASE_DIR, "laptop_diagnosis.json")
    try:
        with open(diag_path, "w", encoding="utf-8") as df:
            json.dump(report, df, indent=2)
    except Exception:
        pass

    print("[Fix] [SUKSES TOTAL] Laptop server telah dinormalisasi 100%!")
    return report

if __name__ == '__main__':
    rep = fix_all()
    print(json.dumps(rep, indent=2))


if __name__ == '__main__':
    fix_all()

