@echo off
rem Crea dist\Pixakeet.exe (file unico) e l'installer in un ambiente isolato, secondo Pixakeet.spec
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" python -m venv .venv || exit /b 1
".venv\Scripts\python.exe" -m pip install --quiet --upgrade -r requirements-dev.txt || exit /b 1
rem La prima volta compila la libheif senza parti GPL: servono Docker e PowerShell 7
if not exist "vendor\libheif\libheif.dll" pwsh -NoProfile -File tools\libheif\build.ps1 || exit /b 1
".venv\Scripts\python.exe" -m pytest || exit /b 1
".venv\Scripts\python.exe" tools\notices.py || exit /b 1
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean Pixakeet.spec || exit /b 1
".venv\Scripts\python.exe" tools\notices.py --check dist\Pixakeet.exe || exit /b 1
echo Creato dist\Pixakeet.exe
".venv\Scripts\python.exe" tools\installer\build.py || exit /b 1
