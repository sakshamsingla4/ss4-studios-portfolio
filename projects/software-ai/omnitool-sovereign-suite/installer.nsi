; ===================================================================
; SS4 Studios OmniTool Sovereign Suite - NSIS Installer Script
; Architect: Saksham Singla
; Brand: SS4 Studios
; ===================================================================

!include "MUI2.nsh"
!include "FileFunc.nsh"

; General Definitions
!define PRODUCT_NAME "SS4 Studios OmniTool Sovereign Suite"
!define PRODUCT_PUBLISHER "SS4 Studios"
!define PRODUCT_ARCHITECT "Saksham Singla"
!define PRODUCT_VERSION "1.0.0.0"
!define PRODUCT_EXE "SS4StudiosOmniToolSovereignSuite.exe"
!define PRODUCT_UNINST_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\${PRODUCT_NAME}"

Name "${PRODUCT_NAME}"
OutFile "dist\SS4StudiosOmniToolSovereignSuite_Setup.exe"
InstallDir "$PROGRAMFILES64\SS4 Studios\OmniTool Sovereign Suite"
InstallDirRegKey HKLM "Software\SS4 Studios\OmniTool Sovereign Suite" "InstallDir"
RequestExecutionLevel admin

; UI Settings & Branding
!define MUI_ABORTWARNING
!define MUI_ICON "store_assets\icon.ico"
!define MUI_UNICON "store_assets\icon.ico"
BrandingText "SS4 Studios - Architect: Saksham Singla"

; Pages
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\${PRODUCT_EXE}"
!define MUI_FINISHPAGE_RUN_TEXT "Launch SS4 Studios OmniTool Sovereign Suite"
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "English"

Section "MainSection" SEC01
  SetOutPath "$INSTDIR"
  SetOverwrite on
  
  ; Copy all files compiled from PyInstaller --onedir
  File /r "dist\SS4StudiosOmniToolSovereignSuite\*.*"
  
  ; Write uninstaller
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  
  ; Start Menu Shortcuts
  CreateDirectory "$SMPROGRAMS\SS4 Studios"
  CreateShortcut "$SMPROGRAMS\SS4 Studios\${PRODUCT_NAME}.lnk" "$INSTDIR\${PRODUCT_EXE}" "" "$INSTDIR\${PRODUCT_EXE}" 0
  CreateShortcut "$SMPROGRAMS\SS4 Studios\Uninstall.lnk" "$INSTDIR\Uninstall.exe" "" "$INSTDIR\Uninstall.exe" 0
  
  ; Desktop Shortcut
  CreateShortcut "$DESKTOP\${PRODUCT_NAME}.lnk" "$INSTDIR\${PRODUCT_EXE}" "" "$INSTDIR\${PRODUCT_EXE}" 0
  
  ; Registry entries for Add/Remove Programs
  WriteRegStr HKLM "${PRODUCT_UNINST_KEY}" "DisplayName" "${PRODUCT_NAME}"
  WriteRegStr HKLM "${PRODUCT_UNINST_KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKLM "${PRODUCT_UNINST_KEY}" "DisplayIcon" '"$INSTDIR\${PRODUCT_EXE}"'
  WriteRegStr HKLM "${PRODUCT_UNINST_KEY}" "DisplayVersion" "${PRODUCT_VERSION}"
  WriteRegStr HKLM "${PRODUCT_UNINST_KEY}" "Publisher" "${PRODUCT_PUBLISHER}"
  WriteRegStr HKLM "${PRODUCT_UNINST_KEY}" "Comments" "High-Performance 100% Offline Master Productivity & Media Workstation created by ${PRODUCT_PUBLISHER} (Architect: ${PRODUCT_ARCHITECT})"
SectionEnd

Section "Uninstall"
  Delete "$DESKTOP\${PRODUCT_NAME}.lnk"
  Delete "$SMPROGRAMS\SS4 Studios\${PRODUCT_NAME}.lnk"
  Delete "$SMPROGRAMS\SS4 Studios\Uninstall.lnk"
  RMDir "$SMPROGRAMS\SS4 Studios"
  
  RMDir /r "$INSTDIR"
  
  DeleteRegKey HKLM "${PRODUCT_UNINST_KEY}"
  DeleteRegKey HKLM "Software\SS4 Studios\OmniTool Sovereign Suite"
SectionEnd
