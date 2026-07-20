@echo off
cd /d "%~dp0.."
call .venv\Scripts\activate.bat
pip install -q streamlit
streamlit run dashboard\app.py --server.headless true
