@echo off
title SS4 Studios Custom OS - Zero-G Sci-Fi Edition
echo ========================================================
echo   SS4 STUDIOS OPERATING SYSTEM (SCI-FI ZERO-G EDITION)
echo   Initializing 120Hz Hardware-Accelerated Compositor...
echo ========================================================
echo.
echo Launching local server at http://localhost:8080/ ...
start "" http://localhost:8080/
python -m http.server 8080
pause
