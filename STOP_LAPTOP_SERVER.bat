@echo off
title STOP LAPTOP SERVER - TRADING BOT
color 0C

echo =====================================================================
echo    MENGHENTIKAN SISTEM LAPTOP SERVER TRADING BOT
echo =====================================================================
echo.

echo Menghentikan proses Python bot dan dashboard...

taskkill /F /FI "WINDOWTITLE eq WEB DASHBOARD (5000)*" >nul 2>&1
taskkill /F /FI "WINDOWTITLE eq BOT SKRIPSI 65F (48901)*" >nul 2>&1
taskkill /F /FI "WINDOWTITLE eq BOT PRO 73F (48903)*" >nul 2>&1

:: Opsi mematikan proses python jika dijalankan via taskkill
for /f "tokens=5" %%a in ('netstat -aon ^| find ":5000" ^| find "LISTENING"') do taskkill /f /pid %%a >nul 2>&1
for /f "tokens=5" %%a in ('netstat -aon ^| find ":48901" ^| find "LISTENING"') do taskkill /f /pid %%a >nul 2>&1
for /f "tokens=5" %%a in ('netstat -aon ^| find ":48903" ^| find "LISTENING"') do taskkill /f /pid %%a >nul 2>&1

echo.
echo =====================================================================
echo  SEMUA PROSES BOT & DASHBOARD TELAH DIHENTIKAN DENGAN AMAN.
echo =====================================================================
echo.
pause

