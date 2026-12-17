@echo off
REM Builds game_vladyslav_kataian.exe (one standalone file) on Windows.
cd /d "%~dp0"
py -m pip install --upgrade pyinstaller
py -m PyInstaller --onefile --windowed --clean --name game_vladyslav_kataian game.py
echo.
echo Ready: %~dp0dist\game_vladyslav_kataian.exe
pause
