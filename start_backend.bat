@echo off
cd C:\Users\alexa\plataforma-judicial\backend
call venv\Scripts\activate.bat
set PYTHONUNBUFFERED=1
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 > backend.log 2>&1