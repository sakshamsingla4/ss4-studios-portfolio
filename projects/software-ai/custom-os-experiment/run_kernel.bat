@echo off
title SS4 Studios Custom OS - Bare-Metal Kernel
echo ========================================================
echo   SS4 STUDIOS CUSTOM OPERATING SYSTEM (BARE-METAL)
echo   Booting Multiboot x86 Microkernel with Built-in Apps...
echo ========================================================
echo.

set QEMU_BIN=""
if exist "C:\Program Files\qemu\qemu-system-i386.exe" set QEMU_BIN="C:\Program Files\qemu\qemu-system-i386.exe"
if exist "C:\Program Files\qemu\qemu-system-x86_64.exe" set QEMU_BIN="C:\Program Files\qemu\qemu-system-x86_64.exe"

if %QEMU_BIN%=="" (
    where qemu-system-i386 >nul 2>&1
    if not errorlevel 1 set QEMU_BIN=qemu-system-i386
)
if %QEMU_BIN%=="" (
    where qemu-system-x86_64 >nul 2>&1
    if not errorlevel 1 set QEMU_BIN=qemu-system-x86_64
)

if %QEMU_BIN%=="" (
    echo [NOTICE] QEMU installer is finishing or not found in standard paths.
    echo You can also test with VirtualBox/VMware using dist\ss4-baremetal-kernel.iso!
    echo Attempting default execution...
    qemu-system-x86_64 -kernel kernel\ss4_kernel.bin
) else (
    echo Launching VM via %QEMU_BIN%...
    %QEMU_BIN% -kernel kernel\ss4_kernel.bin -name "SS4 Studios Bare-Metal OS"
)

pause
