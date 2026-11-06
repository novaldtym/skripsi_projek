@echo off
title Hentikan Semua Bot Trading dan Server
cd /d "%~dp0"
color 0c
cls

echo ===============================================================================
echo        MENGHENTIKAN SELURUH SISTEM TRADING BOT, SUPERVISOR, & SERVER WEB
echo ===============================================================================
echo.

echo [1/5] Menutup Supervisor Trading Bot...
powershell -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*Supervisor_Trading_Bot.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" 2>nul

echo [2/5] Menutup Bot M15 Skripsi & Bot PRO...
powershell -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*Eksekusi_Otomatis_Trading_Bot*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" 2>nul

echo [3/5] Menutup Web Dashboard Server (Port 5000)...
powershell -Command "Stop-Process -Id (Get-NetTCPConnection -LocalPort 5000 -ErrorAction SilentlyContinue).OwningProcess -Force -ErrorAction SilentlyContinue" 2>nul
powershell -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*Web_Dashboard_Server.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" 2>nul

echo [4/5] Menutup Ngrok & Cloudflare Tunnel...
taskkill /F /IM ngrok.exe 2>nul
taskkill /F /IM cloudflared.exe 2>nul

echo [5/5] Menutup Desktop App (.exe / pythonw)...
powershell -Command "Get-CimInstance Win32_Process | Where-Object { $_.Name -like '*Trading_Bot_Dashboard*' -or $_.CommandLine -like '*Desktop_App_Modern.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" 2>nul

echo.
echo ===============================================================================
echo ✅ Seluruh sistem bot, supervisor, dan server telah berhasil dihentikan total!
echo ===============================================================================
echo.
timeout /t 3
exit
