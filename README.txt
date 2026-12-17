PEON TO CHAMP - build kit

EASIEST (Windows):
 1. Install Python from python.org (tick "Add python.exe to PATH").
 2. Double-click build_exe.bat
 3. Your game appears at dist\PeonToChamp.exe  (single file, no Python needed to run it).

NO PYTHON? Push this folder to a free GitHub repo. The included workflow builds the .exe
automatically (Actions tab -> latest run -> Artifacts -> PeonToChamp-exe).

Notes:
 - Saves go to %APPDATA%\PeonToChamp\peon_save.json
 - Windows SmartScreen may warn about an unsigned app: "More info" -> "Run anyway".
 - macOS/Linux: pyinstaller --onefile --windowed --name PeonToChamp peon_to_champ.py
