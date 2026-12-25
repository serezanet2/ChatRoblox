@echo off
cd /d "%~dp0"
pyinstaller --noconfirm --clean --windowed --onefile --name ChatRoblox_Setup --icon icon.ico --add-data "ChatRoblox.exe;." Installer.py
pause
