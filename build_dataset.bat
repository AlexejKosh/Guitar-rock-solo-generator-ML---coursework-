@echo off
call venv\Scripts\activate.bat
python src\data_preparing\dataset_builder.py
pause