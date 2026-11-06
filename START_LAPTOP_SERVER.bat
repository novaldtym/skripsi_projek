@echo off
title PELUNCUR LAPTOP SERVER - AUTONOMOUS TRADING BOT
color 0A

echo =====================================================================
echo    MEMULAI SISTEM LAPTOP SERVER DEDICATED TRADING BOT (XAUUSD M15)
echo =====================================================================
echo.

cd /d "%~dp0"

:: 1. Verifikasi Python
python --version >nul 2>&1
if errorlevel 1 (
    color 0C
    echo [ERROR] Python tidak terdeteksi di PATH!
    echo Silakan install Python 3.10/3.11 dan pastikan centang "Add Python to PATH".
    pause
    exit /b 1
)

:: 2. Jalankan MT5 jika belum berjalan
tasklist /FI "IMAGENAME eq terminal64.exe" 2>NUL | find /I /N "terminal64.exe">NUL
if "%ERRORLEVEL%"=="0" (
    echo [OK] MetaTrader 5 sudah aktif berjalan.
) else (
    echo [INFO] Menjalankan MetaTrader 5 Exness...
    if exist "C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe" (
        start "" "C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
    ) else if exist "C:\Program Files\MetaTrader 5\terminal64.exe" (
        start "" "C:\Program Files\MetaTrader 5\terminal64.exe"
    ) else (
        echo [WARNING] Path terminal64.exe tidak ditemukan di lokasi standar. Pastikan MT5 dibuka manual.
    )
    timeout /t 5 /nobreak >nul
)

:: 3. Jalankan Web Dashboard Server (Port 5000)
echo [1/3] Menjalankan Web Dashboard Server...
start "WEB DASHBOARD (Port 5000)" cmd /k "title WEB DASHBOARD (5000) && python Web_Dashboard_Server.py"

timeout /t 2 /nobreak >nul

:: 4. Jalankan Bot Skripsi 65F (Port 48901)
echo [2/3] Menjalankan Bot Skripsi 65F Kanonikal...
start "BOT SKRIPSI 65F (Port 48901)" cmd /k "title BOT SKRIPSI 65F (48901) && python Eksekusi_Otomatis_Trading_Bot.py"

timeout /t 2 /nobreak >nul

:: 5. Jalankan Bot PRO 73F (Port 48903)
echo [3/3] Menjalankan Bot PRO 73F Geometric Master...
start "BOT PRO 73F (Port 48903)" cmd /k "title BOT PRO 73F (48903) && python Eksekusi_Otomatis_Trading_Bot_M15_PRO.py"

echo.
echo =====================================================================
echo  SEMUA MODUL SERVER BERHASIL DIJALANKAN!
echo  - Dashboard: http://localhost:5000
echo  - Anda dapat menutup layar laptop sekarang (Pastikan setting Lid: Do Nothing).
echo  - Untuk menghentikan sistem, jalankan: STOP_LAPTOP_SERVER.bat
echo =====================================================================
echo.
timeout /t 10

