@echo off
echo Starting Noor Al-Khair Clinic Server...
call venv\Scripts\activate.bat
start http://127.0.0.1:3000
python app.py
pause
