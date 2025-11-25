@echo off
call venv\Scripts\activate.bat
python src\training\train_model.py
pause