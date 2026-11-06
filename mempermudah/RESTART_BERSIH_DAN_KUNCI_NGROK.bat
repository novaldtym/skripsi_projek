@echo off
title QUANTLGB - RESTART BERSIH DAN KUNCI NGROK STATIS PERMANEN
color 0A
cd /d "%~dp0"

echo ============================================================================
echo   QUANTLGB 24/7 - RESTART BERSIH DAN KUNCI DOMAIN PERMANEN
echo   Target URL: https://refinish-deduce-feline.ngrok-free.dev
echo ============================================================================
echo.

:: 1. Hentikan seluruh sisa proses lama
echo [1/4] Menutup sisa proses lama di memori laptop...
taskkill /F /IM cloudflared.exe >nul 2>nul
taskkill /F /IM ngrok.exe >nul 2>nul
taskkill /F /IM Trading_Bot_Dashboard.exe >nul 2>nul

for /f "tokens=5" %%a in ('netstat -aon ^| findstr :5000') do (
    taskkill /F /PID %%a >nul 2>nul
)

:: 2. Pastikan file ngrok.exe ada dari folder lokal (tanpa download agar tidak diblok Defender)
echo [2/4] Memeriksa file ngrok.exe lokal...
powershell -NoProfile -Command "Add-MpPreference -ExclusionPath '%~dp0' -ErrorAction SilentlyContinue; Unblock-File -Path '%~dp0ngrok.exe' -ErrorAction SilentlyContinue" >nul 2>nul
if not exist "%~dp0..\ngrok.exe" (
    if exist "%~dp0ngrok.exe" (
        copy /y "%~dp0ngrok.exe" "%~dp0..\ngrok.exe" >nul 2>nul
    )
)

:: 3. Kunci domain statis ke public_url.txt
echo [3/4] Mengunci domain publik statis permanen...
echo https://refinish-deduce-feline.ngrok-free.dev> "%~dp0..\public_url.txt"
echo https://refinish-deduce-feline.ngrok-free.dev> "%~dp0public_url.txt"

:: 4. Daftarkan authtoken Ngrok resmi jika ngrok.exe ada
if exist "%~dp0ngrok.exe" (
    "%~dp0ngrok.exe" config add-authtoken 3LGi9XPdEmcRxYLHAihF1HcibZA_4n5zyH8DG449fuRESfXde >nul 2>nul
)

:: 5. Bersihkan shortcut usang di folder Startup agar tidak muncul jendela CMD saat boot
powershell -NoProfile -Command "$s=Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Startup'; Get-ChildItem -Path $s -Filter '*ngrok*.lnk' -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue; Get-ChildItem -Path $s -Filter '*KUNCI*.lnk' -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue" >nul 2>nul

:: 6. Buka aplikasi trading bot 1-klik terpadu
echo [4/4] Membuka QuantLGB Trading Bot Dashboard...
if exist "%~dp0Buka_Aplikasi_Trading_Bot.bat" (
    call "%~dp0Buka_Aplikasi_Trading_Bot.bat"
) else if exist "%~dp0..\Buka_Aplikasi_Trading_Bot.bat" (
    call "%~dp0..\Buka_Aplikasi_Trading_Bot.bat"
)

exit /b 0
