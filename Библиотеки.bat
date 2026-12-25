@echo off
cd /d "%~dp0"

echo ============================================
echo  Установка библиотек для ChatRoblox
echo ============================================

python -m pip install --upgrade pip

echo.
echo [1/2] Базовые библиотеки (чат + установщик)...
python -m pip install PyQt6 pywin32 keyboard websockets qfluentwidgets qframelesswindow pyinstaller

echo.
echo [2/2] Готово.
pause
