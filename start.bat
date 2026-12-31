@echo off
cd /d "%~dp0"
echo Serving Character Map at http://localhost:8000/tools/character-map.html
echo Press Ctrl+C in this window to stop the server.
timeout /t 2 /nobreak >nul
start "" "http://localhost:8000/tools/character-map.html"
where python >nul 2>nul
if %errorlevel%==0 (
  python -m http.server 8000 --bind 127.0.0.1
) else (
  py -m http.server 8000 --bind 127.0.0.1
)