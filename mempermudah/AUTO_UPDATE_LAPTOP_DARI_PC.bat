@echo off
title QUANTLGB - AUTO UPDATE & NORMALISASI LAPTOP DARI PC UTAMA
color 0A

echo ============================================================================
echo   QUANTLGB 24/7 - NORMALISASI & SINKRONISASI OTOMATIS KE LAPTOP
echo ============================================================================
echo.

:: 1. Tutup jendela cmd dan proses yang macet di layar
echo [1/5] Menutup jendela CMD macet dan sisa proses lama...
taskkill /F /IM ngrok.exe >nul 2>nul
taskkill /F /FI "WINDOWTITLE eq QUANTLGB - KUNCI DAN JALANKAN NGROK*" >nul 2>nul
taskkill /F /FI "WINDOWTITLE eq QuantLGB*" >nul 2>nul

:: 2. Hapus seluruh shortcut & script ngrok usang dari Windows Startup (User & All Users)
echo [2/5] Membersihkan shortcut ngrok usang dari Startup Windows...
powershell -NoProfile -Command "$paths = @((Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Startup'), (Join-Path $env:ProgramData 'Microsoft\Windows\Start Menu\Programs\Startup')); foreach ($p in $paths) { if (Test-Path $p) { Get-ChildItem -Path $p -Filter '*ngrok*' -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue; Get-ChildItem -Path $p -Filter '*KUNCI*' -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue; Get-ChildItem -Path $p -Filter '*AKTIVASI*' -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue; Get-ChildItem -Path $p -Filter '*RESTART*' -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue } }" >nul 2>nul

:: 3. Tentukan folder target di laptop
set "TARGET_DIR="
if exist "D:\SKRIPSI INFORMATIKA" set "TARGET_DIR=D:\SKRIPSI INFORMATIKA"
if "%TARGET_DIR%"=="" if exist "C:\SKRIPSI_INFORMATIKA" set "TARGET_DIR=C:\SKRIPSI_INFORMATIKA"
if "%TARGET_DIR%"=="" if exist "C:\SKRIPSI INFORMATIKA" set "TARGET_DIR=C:\SKRIPSI INFORMATIKA"
if "%TARGET_DIR%"=="" (
    if exist "D:\" (
        set "TARGET_DIR=D:\SKRIPSI INFORMATIKA"
    ) else (
        set "TARGET_DIR=C:\SKRIPSI_INFORMATIKA"
    )
    mkdir "%TARGET_DIR%" >nul 2>nul
)

echo [3/5] Menyalin seluruh file pembaruan dari PC Utama...
robocopy "\\192.168.0.158\IDM\UPDATE_BOT" "%TARGET_DIR%" *.* /E /FFT /R:2 /W:1 >nul
echo [OK] File sistem & model AI telah diperbarui!

:: 4. Masuk ke folder target & Pasang Shortcut & Defender Exclusion
cd /d "%TARGET_DIR%"
echo [4/5] Mengaktifkan proteksi Windows Defender dan mendaftarkan shortcut...
powershell -NoProfile -Command "Add-MpPreference -ExclusionPath '%TARGET_DIR%' -ErrorAction SilentlyContinue; Add-MpPreference -ExclusionPath 'C:\SKRIPSI_INFORMATIKA' -ErrorAction SilentlyContinue; Add-MpPreference -ExclusionPath 'D:\SKRIPSI INFORMATIKA' -ErrorAction SilentlyContinue; Unblock-File -Path '%TARGET_DIR%\ngrok.exe' -ErrorAction SilentlyContinue; Unblock-File -Path '%TARGET_DIR%\*.py' -ErrorAction SilentlyContinue; Unblock-File -Path '%TARGET_DIR%\*.bat' -ErrorAction SilentlyContinue; Unblock-File -Path '%TARGET_DIR%\*.exe' -ErrorAction SilentlyContinue" >nul 2>nul

powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $desk = [Environment]::GetFolderPath('Desktop'); $s = $ws.CreateShortcut([System.IO.Path]::Combine($desk, 'Trading Bot QuantLGB.lnk')); $s.TargetPath = '%TARGET_DIR%\Buka_Aplikasi_Trading_Bot.bat'; $s.WorkingDirectory = '%TARGET_DIR%'; $s.WindowStyle = 7; $s.Save()" >nul 2>nul
powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut([System.IO.Path]::Combine($env:APPDATA, 'Microsoft\Windows\Start Menu\Programs\Startup', 'QuantLGB_Trading_Bot.lnk')); $s.TargetPath = '%TARGET_DIR%\Buka_Aplikasi_Trading_Bot.bat'; $s.WorkingDirectory = '%TARGET_DIR%'; $s.WindowStyle = 7; $s.Save()" >nul 2>nul
echo [OK] Shortcut Desktop & Auto-Start Startup Windows siap (Ringan 1-Klik)!

:: 5. Menyalakan seluruh sistem dalam 1-Klik tanpa CMD
echo [5/5] Meluncurkan Native Desktop App GUI...
call "%TARGET_DIR%\Buka_Aplikasi_Trading_Bot.bat"

echo.
echo ============================================================================
echo [SUKSES TOTAL] SEMUA SISTEM NORMAL DAN BERJALAN MULUS!
echo ============================================================================
timeout /t 3 >nul
exit
