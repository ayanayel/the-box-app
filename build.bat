@echo off
cd /d "%~dp0"
py -m venv .venv || goto fail
.venv\Scripts\python -m pip install -r requirements.txt pyinstaller || goto fail
.venv\Scripts\python -m PyInstaller --noconfirm --clean --onefile --windowed --name "The Box" --icon assets\pixelverse.ico --add-data "assets;assets" --collect-all winrt --collect-all keyring main.py || goto fail
echo.
echo Done. Your app is dist\The Box.exe
pause
exit /b 0
:fail
echo Build failed. Copy the messages above.
pause
exit /b 1
