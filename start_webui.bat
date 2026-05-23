@echo off
echo.
echo   Chat Files Extractor -- Web UI
echo   ================================
echo.
pip install flask -q
echo   Starting server at http://localhost:5050
echo.
cd /d "%~dp0"
python web_ui\server.py
pause
