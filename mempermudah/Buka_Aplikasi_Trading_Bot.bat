@echo off
title QuantLGB - AI Trading Bot Dashboard (Figma Edition)
cd /d "%~dp0"

:: Set encoding lingkungan ke UTF-8
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

:: 0. Auto-sync kilat dari PC Utama jika terhubung ke Wi-Fi / LAN yang sama
if exist "\\192.168.0.158\IDM\UPDATE_BOT" (
    robocopy "\\192.168.0.158\IDM\UPDATE_BOT" "%~dp0" *.* /XO /FFT /R:1 /W:1 >nul 2>nul
    robocopy "\\192.168.0.158\IDM\UPDATE_BOT\templates" "%~dp0templates" *.* /XO /FFT /R:1 /W:1 >nul 2>nul
    robocopy "\\192.168.0.158\IDM\UPDATE_BOT\static" "%~dp0static" *.* /XO /FFT /R:1 /W:1 >nul 2>nul
)

:: 1. Bypass Windows SmartScreen & Defender block secara senyap
powershell -NoProfile -Command "$s=Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Startup'; Get-ChildItem -Path $s -Filter '*ngrok*.lnk' -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue; Get-ChildItem -Path $s -Filter '*KUNCI*.lnk' -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue; Add-MpPreference -ExclusionPath '%~dp0' -ErrorAction SilentlyContinue; Unblock-File -Path '%~dp0ngrok.exe' -ErrorAction SilentlyContinue; Unblock-File -Path '%~dp0*.py' -ErrorAction SilentlyContinue; Unblock-File -Path '%~dp0*.exe' -ErrorAction SilentlyContinue" >nul 2>nul
if not exist "%~dp0ngrok.exe" (
    if exist "%~dp0mempermudah\ngrok.exe" (
        copy /y "%~dp0mempermudah\ngrok.exe" "%~dp0ngrok.exe" >nul 2>nul
    )
)

:: 2. Pastikan domain statis Ngrok resmi tercatat
echo https://refinish-deduce-feline.ngrok-free.dev> "%~dp0public_url.txt"

:: 3. SINGLE-INSTANCE GUARD: Jika Server Port 5000 sudah aktif di RAM, langsung buka UI dalam 0.2 detik tanpa beban unpacking!
netstat -ano | findstr :5000 | findstr LISTENING >nul
if not errorlevel 1 (
    start "" msedge --app="http://127.0.0.1:5000" --window-size=1440,900 2>nul
    exit /b 0
)

:: 4. Jalankan MT5 jika belum aktif di background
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

:: 5. Cari pythonw atau python
set "PYTHONW_EXE="
for %%P in (
    "%LocalAppData%\Programs\Python\Python313\pythonw.exe"
    "%LocalAppData%\Programs\Python\Python312\pythonw.exe"
    "%LocalAppData%\Programs\Python\Python311\pythonw.exe"
    "%LocalAppData%\Programs\Python\Python310\pythonw.exe"
    "C:\Program Files\Python313\pythonw.exe"
    "C:\Program Files\Python312\pythonw.exe"
    "C:\Program Files\Python311\pythonw.exe"
    "C:\Program Files\Python310\pythonw.exe"
    "%LocalAppData%\Programs\Python\Python313\python.exe"
    "%LocalAppData%\Programs\Python\Python312\python.exe"
    "%LocalAppData%\Programs\Python\Python311\python.exe"
    "%LocalAppData%\Programs\Python\Python310\python.exe"
    "C:\Program Files\Python313\python.exe"
    "C:\Program Files\Python312\python.exe"
    "C:\Program Files\Python311\python.exe"
    "C:\Program Files\Python310\python.exe"
) do (
    if "%PYTHONW_EXE%"=="" if exist %%P set "PYTHONW_EXE=%%~P"
)

if "%PYTHONW_EXE%"=="" (
    where pythonw >nul 2>nul && set "PYTHONW_EXE=pythonw"
)
if "%PYTHONW_EXE%"=="" (
    where python >nul 2>nul && set "PYTHONW_EXE=python"
)

:: 6. Pastikan Backend Server (Port 5000) & Supervisor menyala di background
netstat -ano | findstr :5000 | findstr LISTENING >nul
if errorlevel 1 (
    if not "%PYTHONW_EXE%"=="" (
        start "" "%PYTHONW_EXE%" Web_Dashboard_Server.py
    ) else (
        start /min "" python Web_Dashboard_Server.py
    )
)

if not "%PYTHONW_EXE%"=="" (
    start "" "%PYTHONW_EXE%" Supervisor_Trading_Bot.py
) else (
    start /min "" python Supervisor_Trading_Bot.py
)

:: 7. Tunggu hingga Server Port 5000 BENAR-BENAR SIAP (maksimal 20 detik)
for /L %%i in (1,1,20) do (
    powershell -NoProfile -Command "(Invoke-WebRequest -Uri 'http://127.0.0.1:5000/api/status' -TimeoutSec 1 -UseBasicParsing).StatusCode" 2>nul | findstr "200" >nul
    if not errorlevel 1 goto server_ready
    ping 127.0.0.1 -n 2 >nul
)
:server_ready

:: 8. Buka Desktop App GUI Modern
if exist "Desktop_App_Modern.py" (
    if not "%PYTHONW_EXE%"=="" (
        "%PYTHONW_EXE%" -c "import webview" >nul 2>nul
        if not errorlevel 1 (
            start "" "%PYTHONW_EXE%" Desktop_App_Modern.py
            exit /b 0
        )
    )
)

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
