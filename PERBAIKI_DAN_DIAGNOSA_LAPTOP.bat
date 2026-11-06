@echo off
title [PERBAIKAN & DIAGNOSTIK LAPTOP SERVER] - QUANTLGB BOT
color 0E

echo ============================================================================
echo        PERBAIKAN OTOMATIS: ERROR ACCESS VIOLATION DI LAPTOP SERVER
echo ============================================================================
echo.

:: 1. Cek Bitness Python (Paling Sering Jadi Penyebab Access Violation)
echo [1/4] Memeriksa Arsitektur Python...
python -c "import struct, sys; b = struct.calcsize('P')*8; sys.exit(0 if b == 64 else 1)" >nul 2>&1
if errorlevel 1 (
    color 0C
    echo [PENYEBAB UTAMA DITEMUKAN!]
    echo Python yang terpasang di laptop ini adalah versi 32-BIT!
    echo Terminal MetaTrader 5 Exness adalah aplikasi 64-BIT (terminal64.exe).
    echo Percampuran Python 32-bit dengan MT5 64-bit PASTI menyebabkan:
    echo "exception: access violation reading 0x0000000000000000"
    echo.
    echo SOLUSI:
    echo 1. Hapus (Uninstall) Python 32-bit dari Control Panel.
    echo 2. Unduh Python 64-bit resmi: https://www.python.org/ftp/python/3.13.2/python-3.13.2-amd64.exe
    echo 3. Saat install, WAJIB CENTANG "Add python.exe to PATH".
    echo.
    pause
    exit /b 1
)
echo [OK] Python terverifikasi 64-BIT!
echo.

:: 2. Cek Visual C++ Runtime (Penyebab Access Violation Kedua)
echo [2/4] Memeriksa Microsoft Visual C++ 2015-2022 Redistributable (x64)...
echo Mengunduh & memperbarui runtime C++ resmi jika belum ada...
powershell -Command "try { $url = 'https://aka.ms/vs/17/release/vc_redist.x64.exe'; $out = '$env:TEMP\vc_redist.x64.exe'; Invoke-WebRequest -Uri $url -OutFile $out; Start-Process -FilePath $out -ArgumentList '/install /passive /norestart' -Wait; Write-Host '[OK] Visual C++ Runtime Siap!' } catch { Write-Host '[INFO] Melewati instalasi VC++: ' $_.Exception.Message }"
echo.

:: 3. Reinstall Clean LightGBM & MetaTrader5
echo [3/4] Memperbarui Library LightGBM & MetaTrader5 ke versi stabil...
pip install --upgrade --no-cache-dir MetaTrader5 lightgbm
echo.

:: 4. Jalankan Tes Diagnostik Menyeluruh
echo [4/4] Menjalankan Diagnostik Lengkap...
echo ----------------------------------------------------------------------------
python DIAGNOSA_ERROR_LAPTOP.py
echo ----------------------------------------------------------------------------
echo.
echo ============================================================================
echo HASIL DIAGNOSTIK SELESAI!
echo Jika seluruh tes di atas bertanda OK:
echo Jalankan kembali bot dengan: python JALANKAN_DI_LAPTOP_SERVER.bat
echo ============================================================================
echo.
pause

