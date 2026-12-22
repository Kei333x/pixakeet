@echo off
rem Crea dist\PhotoSuite.exe (file unico) in un ambiente isolato, secondo PhotoSuite.spec
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" python -m venv .venv || exit /b 1
".venv\Scripts\python.exe" -m pip install --quiet --upgrade -r requirements-dev.txt || exit /b 1
".venv\Scripts\python.exe" -m pytest || exit /b 1
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean PhotoSuite.spec || exit /b 1
echo Creato dist\PhotoSuite.exe
