@echo off
setlocal
cd /d "%~dp0"
echo Building FocusBoard for Windows...
py -3 -m pip install --upgrade pyinstaller
if errorlevel 1 goto failed
py -3 -m PyInstaller --noconfirm --clean --onefile --windowed --name FocusBoard --icon "assets\FocusBoard.ico" FocusBoard.py
if errorlevel 1 goto failed
echo.
echo Build complete: dist\FocusBoard.exe
pause
exit /b 0
:failed
echo.
echo Build failed. Check the error above.
pause
exit /b 1
