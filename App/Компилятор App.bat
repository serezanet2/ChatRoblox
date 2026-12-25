@echo off
cd /d "%~dp0"
pyinstaller --noconfirm --clean --windowed --onefile ^
  --name ChatRoblox ^
  --icon icon.ico ^
  --add-data "icon.ico;." ^
  --hidden-import websockets ^
  --hidden-import win32gui ^
  --hidden-import win32api ^
  --hidden-import win32process ^
  --exclude-module tkinter --exclude-module unittest --exclude-module pydoc --exclude-module doctest ^
  --exclude-module numpy --exclude-module pandas --exclude-module matplotlib --exclude-module scipy --exclude-module PIL ^
  --exclude-module supabase --exclude-module postgrest --exclude-module realtime --exclude-module gotrue ^
  --exclude-module storage3 --exclude-module httpx --exclude-module httpcore --exclude-module h11 ^
  --exclude-module anyio --exclude-module sniffio --exclude-module certifi --exclude-module idna ^
  App.py
pause
