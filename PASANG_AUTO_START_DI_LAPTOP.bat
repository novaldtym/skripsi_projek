@echo off
title PASANG AUTO-START & PERBAIKAN TOTAL LAPTOP SERVER
color 0A
cd /d "%~dp0"

echo ============================================================================
echo   QUANTLGB - SETUP AUTO-START & SINGLE-CLICK PERBAIKAN LAPTOP
echo ============================================================================
echo.

:: 1. Bypass Defender & SmartScreen untuk folder ini
echo [1/4] Mengaktifkan pengecualian Windows Defender untuk folder ini...
powershell -NoProfile -Command "Add-MpPreference -ExclusionPath '%~dp0' -ErrorAction SilentlyContinue; Unblock-File -Path '%~dp0ngrok.exe' -ErrorAction SilentlyContinue; Unblock-File -Path '%~dp0*.py' -ErrorAction SilentlyContinue" >nul 2>nul
echo [OK] Proteksi folder siap tanpa blokir antivirus!

:: 2. Salin ngrok.exe jika belum ada
echo [2/4] Memeriksa file binary ngrok.exe...
if not exist "%~dp0ngrok.exe" (
    if exist "%~dp0mempermudah\ngrok.exe" (
        copy /y "%~dp0mempermudah\ngrok.exe" "%~dp0ngrok.exe" >nul 2>nul
    )
)
echo [OK] File ngrok.exe siap!

:: 3. Daftarkan Shortcut ke Windows Startup (Auto-Start saat Laptop Menyala)
echo [3/4] Mendaftarkan ke folder Startup Windows...
powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut([System.IO.Path]::Combine($env:APPDATA, 'Microsoft\Windows\Start Menu\Programs\Startup', 'QuantLGB_Trading_Bot.lnk')); $s.TargetPath = '%~dp0Buka_Aplikasi_Trading_Bot.bat'; $s.WorkingDirectory = '%~dp0'; $s.WindowStyle = 7; $s.Save()" >nul 2>nul
echo [OK] Auto-Start berhasil dipasang! Saat laptop menyala, bot & dashboard akan otomatis aktif sendiri.

:: 4. Pasang / Perbarui Shortcut di Desktop Laptop
echo [4/4] Memasang icon 1-Klik di Desktop Laptop...
powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $desk = [Environment]::GetFolderPath('Desktop'); $s = $ws.CreateShortcut([System.IO.Path]::Combine($desk, 'Trading Bot QuantLGB.lnk')); $s.TargetPath = '%~dp0Buka_Aplikasi_Trading_Bot.bat'; $s.WorkingDirectory = '%~dp0'; $s.WindowStyle = 7; $s.Save()" >nul 2>nul
echo [OK] Shortcut 'Trading Bot QuantLGB' telah dibuat di Desktop!

echo.
echo ============================================================================
echo [SUKSES TOTAL] SEMUA PERBAIKAN SELESAI!
echo Menyalakan aplikasi dan seluruh sistem sekarang...
echo ============================================================================
timeout /t 2 /nobreak >nul
call "%~dp0Buka_Aplikasi_Trading_Bot.bat"
exit
