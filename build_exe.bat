@echo off
REM Builds PeonToChamp.exe  (needs Python 3.9+ from python.org, with "Add to PATH" ticked)
py -m pip install --upgrade pygame pyinstaller
py -m PyInstaller --onefile --windowed --clean --name PeonToChamp peon_to_champ.py
echo.
echo Done! Your game is at: dist\PeonToChamp.exe
pause
