PEON TO CHAMP - build kit

1. Install Python (python.org, tick "Add to PATH").
2. Double-click build_exe.bat -> dist\PeonToChamp.exe

No Python? Push this folder to GitHub; the Actions tab builds the exe (Artifacts -> PeonToChamp-exe).

Files the game creates (in %APPDATA%\PeonToChamp\):
  peon_save.json      your progress
  peon_settings.json  audio / display / graphics options and tutorial progress
Delete them to start completely fresh. Older saves still load.
Sound is generated in code - no audio files to ship. If there is no audio device the game simply runs silent.
