@echo off
:: build.bat — Build Battleship.exe for Windows x64
:: Requirements: Python 3.11+, pip install pyinstaller pygame numpy

echo ==========================================
echo  Battleship — Windows x64 Build Script
echo ==========================================

:: Install deps if needed
pip install pygame numpy pyinstaller --quiet

:: PyInstaller command
pyinstaller ^
    --onefile ^
    --windowed ^
    --name "Battleship" ^
    --icon "assets/images/icon.ico" ^
    --add-data "assets;assets" ^
    --add-data "config;config" ^
    --add-data "game;game" ^
    --add-data "ui;ui" ^
    main.py

echo.
echo Build complete! Executable is in dist\Battleship.exe
pause
