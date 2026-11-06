@echo off
title QUANTLGB - KUNCI DAN JALANKAN NGROK TUNNEL PERMANEN
color 0B
cd /d "%~dp0"

echo ============================================================================
echo   QUANTLGB 24/7 - STATUS NGROK TUNNEL PERMANEN KE HP
echo   Domain Resmi: https://refinish-deduce-feline.ngrok-free.dev
echo ============================================================================
echo.

:: 1. Bersihkan shortcut usang di Startup agar jendela ini tidak terbuka lagi saat booting
powershell -NoProfile -Command "$s=Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Startup'; Get-ChildItem -Path $s -Filter '*ngrok*.lnk' -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue; Get-ChildItem -Path $s -Filter '*KUNCI*.lnk' -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue" >nul 2>nul

:: 2. Tulis domain resmi
echo https://refinish-deduce-feline.ngrok-free.dev> "%~dp0public_url.txt"

:: 3. Periksa apakah port 5000 sudah aktif
netstat -ano | findstr :5000 | findstr LISTENING >nul
if not errorlevel 1 (
    echo [OK] Web Dashboard & Tunnel Statis SUDAH AKTIF melayani koneksi HP!
    echo Domain: https://refinish-deduce-feline.ngrok-free.dev
    echo Jendela ini akan tertutup otomatis dalam 2 detik...
    timeout /t 2 /nobreak >nul
    exit /b 0
)

:: 4. Jika port 5000 belum aktif, jalankan starter 1-klik terpadu
echo [INFO] Menyalakan seluruh sistem trading bot secara otomatis...
call "%~dp0Buka_Aplikasi_Trading_Bot.bat"
exit /b 0
