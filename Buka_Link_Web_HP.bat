@echo off
title LINK MONITORING BOT TRADING AI (HP & PC)
cd /d "%~dp0"
color 0a
cls

echo ===============================================================================
echo            LINK MONITORING BOT TRADING AI (AKTIF DI MANA SAJA)
echo ===============================================================================
echo.

:: Periksa apakah server port 5000 aktif
powershell -Command "if (!(Get-NetTCPConnection -LocalPort 5000 -ErrorAction SilentlyContinue)) { exit 1 }" >nul 2>&1
if %errorlevel% neq 0 (
    echo [*] Server Web belum menyala. Menjalankan server di latar belakang...
    wscript "d:\SKRIPSI INFORMATIKA\Jalankan_Web_Monitoring_Background.vbs"
    echo [*] Sedang menyiapkan Ngrok Permanent HTTPS Tunnel (menunggu 4 detik)...
    timeout /t 4 /nobreak >nul
)

if exist public_url.txt (
    set /p CURRENT_URL=<public_url.txt
) else (
    set "CURRENT_URL=https://refinish-deduce-feline.ngrok-free.dev"
)

echo.
echo  =============================================================================
echo   Link Publik HP Permanen : %CURRENT_URL%
echo   Link Wi-Fi Lokal        : http://localhost:5000
echo  =============================================================================
echo.
echo  [1] Link HTTPS telah otomatis DISALIN ke Clipboard Anda!
echo      (Tinggal tekan CTRL+V / Paste untuk kirim ke WhatsApp / HP).
echo.
echo  [2] Membuka dashboard di browser Anda...
echo.

echo %CURRENT_URL%| clip
start "" "%CURRENT_URL%"

echo Tekan sembarang tombol untuk keluar...
pause >nul
exit
