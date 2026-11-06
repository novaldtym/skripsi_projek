@echo off
title [PULL LAPORAN TRADING] - TARIK EXCEL HASIL FORWARD TESTING DARI LAPTOP
color 0B

:: ============================================================================
:: KONFIGURASI IP LAPTOP SERVER (Sesuai RDP Anda: 192.168.0.169)
:: ============================================================================
set LAPTOP_IP=192.168.0.169
set LAPTOP_SHARE=\\%LAPTOP_IP%\SKRIPSI_INFORMATIKA
set LOCAL_DIR=D:\SKRIPSI INFORMATIKA

echo ============================================================================
echo   TARIK LAPORAN FORWARD TESTING DARI LAPTOP SERVER KE PC UTAMA
echo ============================================================================
echo Sumber Server : %LAPTOP_SHARE%
echo Tujuan Lokal  : %LOCAL_DIR%
echo.

ping -n 1 %LAPTOP_IP% >nul 2>&1
if errorlevel 1 (
    color 0C
    echo [ERROR] Gagal terhubung ke IP %LAPTOP_IP%!
    echo Pastikan Laptop Server menyala dan terhubung ke WiFi.
    pause
    exit /b 1
)

if not exist "%LAPTOP_SHARE%" (
    color 0C
    echo [ERROR] Folder share '%LAPTOP_SHARE%' tidak ditemukan!
    pause
    exit /b 1
)

echo Menyalin Excel Laporan Forward Testing terbaru dari Laptop Server...
echo ----------------------------------------------------------------------------
robocopy "%LAPTOP_SHARE%" "%LOCAL_DIR%" Laporan_Forward_Testing_*.xlsx /FFT /R:2 /W:2

echo ----------------------------------------------------------------------------
echo ============================================================================
echo [SUKSES] Laporan Excel Forward Testing Terbaru Berhasil Ditarik ke PC Utama!
echo Anda sekarang dapat membuka dan menganalisis file Excel di PC Utama tanpa
echo mengganggu jalannya bot di Laptop.
echo ============================================================================
echo.
pause

