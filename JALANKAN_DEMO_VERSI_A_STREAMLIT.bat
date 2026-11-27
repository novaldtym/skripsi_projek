@echo off
cd /d "%~dp0"
echo Menyalakan Demo Sempro Versi A (Streamlit + Plotly)...
start "" http://localhost:8501
python -m streamlit run demo_sempro\app_streamlit.py --server.port 8501 --server.headless true
pause
