@echo off
title SS4 NEXUS — Launching...
cd /d "%~dp0"
python main.py
if errorlevel 1 (
    echo.
    echo An error occurred running SS4 NEXUS.
    pause
)
