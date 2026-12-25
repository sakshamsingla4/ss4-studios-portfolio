
; ==========================================
; SS4 STUDIOS - SS4 NEXUS INSTALLER
; Version 1.0.0
; ==========================================

!include "MUI2.nsh"

; Application information
!define APP_NAME "SS4 NEXUS"
!define APP_VERSION "1.0.0"
!define APP_PUBLISHER "SS4 Studios"
!define APP_EXE "SS4_NEXUS.exe"
!define APP_ID "SS4NEXUS"

; PyInstaller ONEDIR output folder
!define APP_SOURCE "dist\SS4_NEXUS"

; Installer output
Name "${APP_NAME}"
OutFile "SS4_NEXUS_Setup.exe"

; Per-user installation (no administrator required)
RequestExecutionLevel user

InstallDir "$LOCALAPPDATA\Programs\SS4 Studios\SS4 NEXUS"

; Compression
SetCompressor /SOLID lzma

; Modern installer interface
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "Welcome to SS4 NEXUS Setup"
!define MUI_WELCOMEPAGE_TEXT "Install SS4 NEXUS by SS4 Studios on your computer."

!define MUI_FINISHPAGE_RUN "$INSTDIR\${APP_EXE}"
!define MUI_FINISHPAGE_RUN_TEXT "Launch SS4 NEXUS"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "English"

; ==========================================
; INSTALLATION
; ==========================================

Section "Install SS4 NEXUS" SEC_MAIN

    SetShellVarContext current

    SetOutPath "$INSTDIR"

    ; Copy the entire PyInstaller ONEDIR bundle
    File /r "${APP_SOURCE}\*"

    ; Create uninstaller
    WriteUninstaller "$INSTDIR\Uninstall.exe"

    ; Start Menu shortcut
    CreateDirectory "$SMPROGRAMS\SS4 Studios\SS4 NEXUS"

    CreateShortcut "$SMPROGRAMS\SS4 Studios\SS4 NEXUS\SS4 NEXUS.lnk" "$INSTDIR\${APP_EXE}"

    ; Desktop shortcut
    CreateShortcut "$DESKTOP\SS4 NEXUS.lnk" "$INSTDIR\${APP_EXE}"

    ; Windows installed application registration
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_ID}" "DisplayName" "${APP_NAME}"

    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_ID}" "DisplayVersion" "${APP_VERSION}"

    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_ID}" "Publisher" "${APP_PUBLISHER}"

    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_ID}" "InstallLocation" "$INSTDIR"

    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_ID}" "UninstallString" '"$INSTDIR\Uninstall.exe"'

    WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_ID}" "NoModify" 1

    WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_ID}" "NoRepair" 1

SectionEnd

; ==========================================
; UNINSTALLATION
; ==========================================

Section "Uninstall"

    SetShellVarContext current

    ; Remove shortcuts
    Delete "$DESKTOP\SS4 NEXUS.lnk"

    Delete "$SMPROGRAMS\SS4 Studios\SS4 NEXUS\SS4 NEXUS.lnk"

    RMDir "$SMPROGRAMS\SS4 Studios\SS4 NEXUS"
    RMDir "$SMPROGRAMS\SS4 Studios"

    ; Remove Windows application registration
    DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_ID}"

    ; Remove installed application files
    ; Keep user documents and settings outside this folder.
    RMDir /r "$INSTDIR"

SectionEnd
