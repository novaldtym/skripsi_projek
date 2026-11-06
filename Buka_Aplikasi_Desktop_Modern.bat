@echo off
title QuantLGB - AI Trading Bot Dashboard (Figma Edition)
cd /d "%~dp0"

:: Set encoding lingkungan ke UTF-8
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

:: 1. Bypass Windows SmartScreen & Defender block secara senyap
powershell -NoProfile -Command "$s=Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Startup'; Get-ChildItem -Path $s -Filter '*ngrok*.lnk' -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue; Get-ChildItem -Path $s -Filter '*KUNCI*.lnk' -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue; Add-MpPreference -ExclusionPath '%~dp0' -ErrorAction SilentlyContinue; Unblock-File -Path '%~dp0ngrok.exe' -ErrorAction SilentlyContinue; Unblock-File -Path '%~dp0*.py' -ErrorAction SilentlyContinue" >nul 2>nul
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

:: 4. Cari pythonw atau python (prioritas pythonw agar ZERO CMD WINDOW)
set PYTHONW_EXE=
if exist "%LocalAppData%\Programs\Python\Python313\pythonw.exe" (
    set "PYTHONW_EXE=%LocalAppData%\Programs\Python\Python313\pythonw.exe"
) else if exist "%LocalAppData%\Programs\Python\Python312\pythonw.exe" (
    set "PYTHONW_EXE=%LocalAppData%\Programs\Python\Python312\pythonw.exe"
) else if exist "%LocalAppData%\Programs\Python\Python311\pythonw.exe" (
    set "PYTHONW_EXE=%LocalAppData%\Programs\Python\Python311\pythonw.exe"
) else if exist "%LocalAppData%\Programs\Python\Python310\pythonw.exe" (
    set "PYTHONW_EXE=%LocalAppData%\Programs\Python\Python310\pythonw.exe"
) else if exist "C:\Program Files\Python313\pythonw.exe" (
    set "PYTHONW_EXE=C:\Program Files\Python313\pythonw.exe"
) else if exist "C:\Program Files\Python312\pythonw.exe" (
    set "PYTHONW_EXE=C:\Program Files\Python312\pythonw.exe"
) else if exist "C:\Program Files\Python311\pythonw.exe" (
    set "PYTHONW_EXE=C:\Program Files\Python311\pythonw.exe"
) else if exist "C:\Program Files\Python310\pythonw.exe" (
    set "PYTHONW_EXE=C:\Program Files\Python310\pythonw.exe"
) else (
    where pythonw >nul 2>nul
    if %errorlevel% equ 0 (
        set PYTHONW_EXE=pythonw
    ) else (
        where python >nul 2>nul
        if %errorlevel% equ 0 (
            set PYTHONW_EXE=python
        )
    )
)

:: 5. Pastikan Backend Server (Port 5000) & Supervisor menyala di background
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

:: 6. Tunggu hingga Server Port 5000 benar-benar siap (maksimal 6 detik)
for /L %%i in (1,1,12) do (
    netstat -ano | findstr :5000 | findstr LISTENING >nul
    if not errorlevel 1 goto server_ready
    ping 127.0.0.1 -n 2 >nul
)
:server_ready

:: 7. Buka Jendela Aplikasi Desktop Standalone (Bebas Address Bar, Bebas Tabs, Bebas Error)
if not "%PYTHONW_EXE%"=="" (
    "%PYTHONW_EXE%" -c "import webview" >nul 2>nul
    if not errorlevel 1 (
        start "" "%PYTHONW_EXE%" Desktop_App_Modern.py
        exit /b 0
    )
)

:: Jika tidak ada library webview di laptop, luncurkan Edge App Mode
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
if exist "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe" (
    start "" "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe" --app="http://127.0.0.1:5000" --window-size=1440,900
    exit /b 0
)

start "" "http://127.0.0.1:5000"
exit /b 0
