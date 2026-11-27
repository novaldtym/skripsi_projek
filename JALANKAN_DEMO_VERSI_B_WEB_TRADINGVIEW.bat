@echo off
cd /d "%~dp0"
echo Menyalakan Demo Sempro Versi B (Flask + TradingView Lightweight Charts)...
start "" http://127.0.0.1:5050
python demo_sempro\app_web_tv.py
pause
