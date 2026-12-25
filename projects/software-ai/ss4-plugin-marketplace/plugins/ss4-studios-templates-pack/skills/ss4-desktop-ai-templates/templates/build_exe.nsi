; SS4 Studios Windows Installer Script (NSIS)
!define APPNAME "SS4 Studios AI"
!define COMPANYNAME "SS4 Studios"
!define VERSIONMAJOR 1
!define VERSIONMINOR 0

Name "${APPNAME}"
OutFile "SS4_Studios_AI_Setup.exe"
InstallDir "$LOCALAPPDATA\${COMPANYNAME}\${APPNAME}"
RequestExecutionLevel user

Page directory
Page instfiles

Section "Install"
    SetOutPath "$INSTDIR"
    File /r "dist\SS4_Studios_AI\*.*"
    CreateShortCut "$DESKTOP\${APPNAME}.lnk" "$INSTDIR\SS4_Studios_AI.exe"
SectionEnd
