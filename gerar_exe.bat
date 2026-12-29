@echo off
cd /d "%~dp0"
.venv\Scripts\python -m PyInstaller --onefile --windowed --name ChessFight --icon icone.ico --version-file versao_exe.txt --add-data "recursos;recursos" --noconfirm --log-level ERROR ChessFight.py
