@echo off
title [SYNC TO LAPTOP SERVER] - SINKRONISASI KODE DAN MODEL AI
color 0A

:: ============================================================================
:: KONFIGURASI IP LAPTOP SERVER (Sesuai RDP Anda: 192.168.0.169)
:: ============================================================================
set LAPTOP_IP=192.168.0.169
set LAPTOP_SHARE=\\%LAPTOP_IP%\SKRIPSI_INFORMATIKA
set LOCAL_DIR=D:\SKRIPSI INFORMATIKA

echo ============================================================================
echo   SINKRONISASI OTOMATIS: PC UTAMA -^> LAPTOP TUMBAL SERVER
echo ============================================================================
echo Target Server : %LAPTOP_SHARE%
echo Sumber Lokal  : %LOCAL_DIR%
echo.

:: 1. Cek Konektivitas ke Laptop
echo [1/3] Memeriksa koneksi jaringan ke Laptop Server %LAPTOP_IP%...
ping -n 1 %LAPTOP_IP% >nul 2>&1
if errorlevel 1 (
    color 0C
    echo [ERROR] Gagal terhubung ke IP %LAPTOP_IP%!
    echo Pastikan Laptop Server menyala dan terhubung WiFi yang sama.
    echo.
    pause
    exit /b 1
)
echo [OK] Koneksi ke Laptop Server TERSEDIA!
echo.

:: 2. Memeriksa Folder Share
echo [2/3] Memeriksa akses folder share %LAPTOP_SHARE%...
if not exist "%LAPTOP_SHARE%" (
    color 0E
    echo [INFO] Folder share langsung belum terbuka. Mencoba otentikasi...
    net use "%LAPTOP_SHARE%" /user:server "" >nul 2>&1
)

if not exist "%LAPTOP_SHARE%" (
    color 0C
    echo.
    echo ============================================================================
    echo [PERHATIAN] FOLDER SHARE BELUM DIAKTIFKAN DI LAPTOP SERVER!
    echo ============================================================================
    echo Cara termudah tanpa perlu setup sharing:
    echo 1. Di PC ini, buka folder: D:\SKRIPSI INFORMATIKA\mempermudah
    echo 2. Tekan Ctrl+A lalu Ctrl+C
    echo 3. Buka jendela RDP Laptop Server, buka folder D:\SKRIPSI INFORMATIKA
    echo 4. Tekan Ctrl+V (Replace all)
    echo ============================================================================
    echo.
    pause
    exit /b 1
)
echo [OK] Folder share siap diakses!
echo.

:: 3. Sinkronisasi File dengan ROBOCOPY
echo [3/3] Melakukan sinkronisasi model AI dan skrip ke Laptop...
echo ----------------------------------------------------------------------------
robocopy "%LOCAL_DIR%" "%LAPTOP_SHARE%" *.py *.pkl *.npz *.txt *.json *.bat *.exe *.yml /XO /FFT /R:2 /W:2 /XF "Laporan_Forward_Testing_*.xlsx" /XD ".git" "__pycache__" ".gemini" "scratch" "data_synthetic_10x"
if exist "%LOCAL_DIR%\templates" (
    robocopy "%LOCAL_DIR%\templates" "%LAPTOP_SHARE%\templates" *.* /XO /FFT /R:2 /W:2
)
if exist "%LOCAL_DIR%\static" (
    robocopy "%LOCAL_DIR%\static" "%LAPTOP_SHARE%\static" *.* /XO /FFT /R:2 /W:2
)

echo ----------------------------------------------------------------------------
echo ============================================================================
echo [SUKSES] Seluruh Model AI, Web Dashboard, dan Skrip Baru Tersinkron ke Laptop!
echo ============================================================================
echo.
pause
