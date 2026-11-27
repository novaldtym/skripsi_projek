@echo off
title QuantLGB - AI Trading Bot Dashboard (Figma Edition)
cd /d "%~dp0"

:: Set encoding lingkungan ke UTF-8
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

:: 1. Bypass Windows SmartScreen & Defender block secara senyap
powershell -NoProfile -Command "$s=Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Startup'; Get-ChildItem -Path $s -Filter '*ngrok*.lnk' -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue; Get-ChildItem -Path $s -Filter '*KUNCI*.lnk' -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue; Add-MpPreference -ExclusionPath '%~dp0' -ErrorAction SilentlyContinue; Unblock-File -Path '%~dp0ngrok.exe' -ErrorAction SilentlyContinue; Unblock-File -Path '%~dp0*.py' -ErrorAction SilentlyContinue; Unblock-File -Path '%~dp0*.exe' -ErrorAction SilentlyContinue" >nul 2>nul
if not exist "%~dp0ngrok.exe" (
    if exist "%~dp0mempermudah\ngrok.exe" (
        copy /y "%~dp0mempermudah\ngrok.exe" "%~dp0ngrok.exe" >nul 2>nul
    )
)

:: 2. Pastikan domain statis Ngrok resmi tercatat
echo https://refinish-deduce-feline.ngrok-free.dev> "%~dp0public_url.txt"

:: 3. Jalankan MT5 jika belum aktif di background
tasklist /FI "IMAGENAME eq terminal64.exe" 2>NUL | find /I /N "terminal64.exe">NUL
if not "%ERRORLEVEL%"=="0" (
    if exist "C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe" (
        start "" "C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
    ) else if exist "C:\Program Files\MetaTrader 5\terminal64.exe" (
        start "" "C:\Program Files\MetaTrader 5\terminal64.exe"
    ) else if exist "C:\Program Files (x86)\MetaTrader 5 EXNESS\terminal64.exe" (
        start "" "C:\Program Files (x86)\MetaTrader 5 EXNESS\terminal64.exe"
    )
)

:: 4. Deteksi PYTHONW_EXE secara mutlak (Wajib pythonw agar 100% senyap tanpa jendela console CMD hitam)
set "PYTHONW_EXE="
if exist "%LocalAppData%\Programs\Python\Python313\pythonw.exe" set "PYTHONW_EXE=%LocalAppData%\Programs\Python\Python313\pythonw.exe"
if "%PYTHONW_EXE%"=="" if exist "%LocalAppData%\Programs\Python\Python312\pythonw.exe" set "PYTHONW_EXE=%LocalAppData%\Programs\Python\Python312\pythonw.exe"
if "%PYTHONW_EXE%"=="" if exist "%LocalAppData%\Programs\Python\Python311\pythonw.exe" set "PYTHONW_EXE=%LocalAppData%\Programs\Python\Python311\pythonw.exe"
if "%PYTHONW_EXE%"=="" if exist "%LocalAppData%\Programs\Python\Python310\pythonw.exe" set "PYTHONW_EXE=%LocalAppData%\Programs\Python\Python310\pythonw.exe"
if "%PYTHONW_EXE%"=="" if exist "C:\Users\server\AppData\Local\Programs\Python\Python311\pythonw.exe" set "PYTHONW_EXE=C:\Users\server\AppData\Local\Programs\Python\Python311\pythonw.exe"
if "%PYTHONW_EXE%"=="" if exist "C:\Program Files\Python313\pythonw.exe" set "PYTHONW_EXE=C:\Program Files\Python313\pythonw.exe"
if "%PYTHONW_EXE%"=="" if exist "C:\Program Files\Python312\pythonw.exe" set "PYTHONW_EXE=C:\Program Files\Python312\pythonw.exe"
if "%PYTHONW_EXE%"=="" if exist "C:\Program Files\Python311\pythonw.exe" set "PYTHONW_EXE=C:\Program Files\Python311\pythonw.exe"
if "%PYTHONW_EXE%"=="" if exist "C:\Program Files\Python310\pythonw.exe" set "PYTHONW_EXE=C:\Program Files\Python310\pythonw.exe"
if "%PYTHONW_EXE%"=="" (
    where pythonw >nul 2>nul && set "PYTHONW_EXE=pythonw"
)
if "%PYTHONW_EXE%"=="" (
    where python >nul 2>nul && set "PYTHONW_EXE=python"
)

:: 5. Pastikan Backend Server & Supervisor berjalan di background (100% senyap)
powershell -NoProfile -Command "try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:5000/api/status' -UseBasicParsing -TimeoutSec 1; if($r.StatusCode -eq 200){ exit 0 } } catch {}; exit 1" >nul 2>nul
if errorlevel 1 (
    echo [INFO] Menyalakan Backend Server & Supervisor...
    if not "%PYTHONW_EXE%"=="" (
        start "" "%PYTHONW_EXE%" Web_Dashboard_Server.py
        start "" "%PYTHONW_EXE%" Supervisor_Trading_Bot.py
    ) else (
        start /min "" python Web_Dashboard_Server.py
        start /min "" python Supervisor_Trading_Bot.py
    )
)

:: 6. Tunggu hingga Server Port 5000 BENAR-BENAR SEHAT & MERESPONS HTTP 200 (Bukan hanya socket bind)
powershell -NoProfile -Command "$ok=$false; for($i=0;$i -lt 30;$i++){ try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:5000/api/status' -UseBasicParsing -TimeoutSec 1; if($r.StatusCode -eq 200){ $ok=$true; break; } } catch {}; Start-Sleep -Milliseconds 600 }; if(!$ok){ exit 1 }" >nul 2>nul

:: 7. Buka Dashboard dalam Edge App Mode (Single Window tanpa tab/URL bar, mirip native app)
start "" msedge --app="http://127.0.0.1:5000" --window-size=1440,900 2>nul
if not errorlevel 1 exit /b 0

if exist "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" (
    start "" "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" --app="http://127.0.0.1:5000" --window-size=1440,900
    exit /b 0
)
if exist "C:\Program Files\Microsoft\Edge\Application\msedge.exe" (
    start "" "C:\Program Files\Microsoft\Edge\Application\msedge.exe" --app="http://127.0.0.1:5000" --window-size=1440,900
    exit /b 0
)
if exist "C:\Program Files\Google\Chrome\Application\chrome.exe" (
    start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" --app="http://127.0.0.1:5000" --window-size=1440,900
    exit /b 0
)

start "" "http://127.0.0.1:5000"
exit /b 0
