@echo off
title SS4 Studios OS - Native Linux Test Launcher
echo ========================================================
echo   SS4 STUDIOS CUSTOM OPERATING SYSTEM (NATIVE LINUX)
echo ========================================================
echo.
echo Choose how you would like to test your new operating system:
echo.
echo [1] Boot in VirtualBox (Requires VirtualBox installed)
echo [2] Install VirtualBox automatically via Winget
echo [3] Flash to USB to boot on a real computer
echo [4] Open Output Folder with ISO files
echo.
set /p opt="Select an option (1-4): "

if "%opt%"=="1" (
    echo.
    echo Launching VirtualBox with SS4 Studios OS ISO...
    if exist "C:\Program Files\Oracle\VirtualBox\VirtualBox.exe" (
        start "" "C:\Program Files\Oracle\VirtualBox\VirtualBox.exe"
    ) else (
        echo VirtualBox not found in standard path. Please install it with Option 2!
    )
)

if "%opt%"=="2" (
    echo.
    echo Installing Oracle VirtualBox via Windows Package Manager...
    winget install --id Oracle.VirtualBox --accept-package-agreements --accept-source-agreements
    echo Done! Now you can create a VM and select dist\SS4-Studios-Native-Linux-x86_64.iso
)

if "%opt%"=="3" (
    echo.
    echo To boot on a real PC:
    echo 1. Open Rufus (https://rufus.ie/)
    echo 2. Plug in your USB stick
    echo 3. Select: %~dp0dist\SS4-Studios-Native-Linux-x86_64.iso
    echo 4. Click Start, then restart your PC and boot from USB!
)

if "%opt%"=="4" (
    explorer.exe "%~dp0dist"
)

pause
