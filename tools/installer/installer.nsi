; Installer di Pixakeet, compilato da build.py (NSIS 3.11 o successivo: i precedenti hanno falle note).
; Solo per l'utente attuale, senza permessi di amministratore: l'app non ne ha bisogno.
Unicode true
!if ${NSIS_PACKEDVERSION} < 0x0300B000
  !error "Serve NSIS 3.11 o successivo"
!endif
SetCompressor /SOLID lzma
!include MUI2.nsh
!include LogicLib.nsh
!include x64.nsh
!include WinVer.nsh

!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\Pixakeet"

Name "Pixakeet"
OutFile "${OUT}"
RequestExecutionLevel user
ManifestDPIAware true
BrandingText "Pixakeet ${VERSION}"
VIProductVersion "${VERSION}.0"
VIAddVersionKey /LANG=1033 "ProductName" "Pixakeet"
VIAddVersionKey /LANG=1033 "FileDescription" "Pixakeet installer"
VIAddVersionKey /LANG=1033 "FileVersion" "${VERSION}"
VIAddVersionKey /LANG=1033 "ProductVersion" "${VERSION}"
VIAddVersionKey /LANG=1033 "LegalCopyright" "MIT license"

!define MUI_ICON "${ICON}"
!define MUI_UNICON "${ICON}"
!define MUI_WELCOMEFINISHPAGE_BITMAP "${SIDE}"
!define MUI_UNWELCOMEFINISHPAGE_BITMAP "${SIDE}"
!define MUI_WELCOMEPAGE_TEXT "$(WELCOME)"
!define MUI_FINISHPAGE_RUN "$INSTDIR\Pixakeet.exe"
!define MUI_FINISHPAGE_SHOWREADME
!define MUI_FINISHPAGE_SHOWREADME_TEXT "$(DESKTOPLINK)"
!define MUI_FINISHPAGE_SHOWREADME_FUNCTION AddDesktopLink
!define MUI_FINISHPAGE_SHOWREADME_NOTCHECKED
!define MUI_UNCONFIRMPAGE_TEXT_TOP "$(UNTEXT)"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "Italian"

LangString WELCOME ${LANG_ENGLISH} "Prepare, combine, rename and clean photos in bulk.$\r$\n$\r$\nPixakeet will be installed for your user only, in:$\r$\n$INSTDIR$\r$\n$\r$\nAdministrator rights are not needed. Your settings survive updates."
LangString WELCOME ${LANG_ITALIAN} "Prepara, componi, rinomina e pulisci tante foto insieme.$\r$\n$\r$\nPixakeet verrà installato solo per il tuo utente, in:$\r$\n$INSTDIR$\r$\n$\r$\nNon servono permessi di amministratore. Le impostazioni restano anche dopo gli aggiornamenti."
LangString UNTEXT ${LANG_ENGLISH} "Your photos are not touched. Settings, key and saved readings stay in %APPDATA%\Pixakeet: delete that folder if you no longer need them."
LangString UNTEXT ${LANG_ITALIAN} "Le tue foto non vengono toccate. Impostazioni, chiave e dati letti restano in %APPDATA%\Pixakeet: elimina quella cartella se non ti servono più."
LangString RUNNING ${LANG_ENGLISH} "Pixakeet is running. Close it, then try again."
LangString RUNNING ${LANG_ITALIAN} "Pixakeet è aperto. Chiudilo, poi riprova."
LangString INCOMPLETE ${LANG_ENGLISH} "Some files are in use by another program. Restart Windows, then uninstall again."
LangString INCOMPLETE ${LANG_ITALIAN} "Alcuni file sono usati da un altro programma. Riavvia Windows, poi disinstalla di nuovo."
LangString UNSUPPORTED ${LANG_ENGLISH} "Pixakeet needs 64-bit Windows 10 or 11."
LangString UNSUPPORTED ${LANG_ITALIAN} "Pixakeet richiede Windows 10 o 11 a 64 bit."
LangString DESKTOPLINK ${LANG_ENGLISH} "Add a shortcut to the Desktop"
LangString DESKTOPLINK ${LANG_ITALIAN} "Aggiungi un collegamento sul Desktop"

; Mai chiuso a forza: potrebbe essere a metà di una conversione
!macro WAIT_CLOSED UN
Function ${UN}WaitClosed
  again:
  ${If} ${FileExists} "$INSTDIR\Pixakeet.exe"
    ClearErrors
    FileOpen $0 "$INSTDIR\Pixakeet.exe" a
    ${If} ${Errors}
      MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "$(RUNNING)" /SD IDCANCEL IDRETRY again
      SetErrorLevel 3
      Quit
    ${EndIf}
    FileClose $0
  ${EndIf}
FunctionEnd
!macroend
!insertmacro WAIT_CLOSED ""
!insertmacro WAIT_CLOSED "un."

!macro COMMON
  SetShellVarContext current
  StrCpy $INSTDIR "$LOCALAPPDATA\Programs\Pixakeet" ; annulla anche /D= e _?=: aggiornare e disinstallare svuotano _internal
!macroend

Function .onInit
  !insertmacro COMMON
  ${IfNot} ${RunningX64}
  ${OrIfNot} ${AtLeastWin10}
    MessageBox MB_ICONSTOP "$(UNSUPPORTED)" /SD IDOK
    SetErrorLevel 2
    Quit
  ${EndIf}
FunctionEnd

Function un.onInit
  !insertmacro COMMON
FunctionEnd

Function AddDesktopLink
  CreateShortcut "$DESKTOP\Pixakeet.lnk" "$INSTDIR\Pixakeet.exe"
FunctionEnd

Section
  Call WaitClosed
  ; Prima si copia tutto a parte: se il disco è pieno la versione già installata resta intera
  RMDir /r "$INSTDIR\_new"
  SetOutPath "$INSTDIR\_new"
  ClearErrors
  File /r "${SOURCE}\*"
  SetOutPath "$INSTDIR"
  ${If} ${Errors}
    RMDir /r "$INSTDIR\_new"
    SetErrorLevel 4
    Abort
  ${EndIf}
  RMDir /r "$INSTDIR\_internal"
  Delete "$INSTDIR\Pixakeet.exe"
  ClearErrors
  Rename "$INSTDIR\_new\_internal" "$INSTDIR\_internal"
  Rename "$INSTDIR\_new\Pixakeet.exe" "$INSTDIR\Pixakeet.exe"
  ${If} ${Errors}
    SetErrorLevel 4
    Abort
  ${EndIf}
  RMDir "$INSTDIR\_new"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$SMPROGRAMS\Pixakeet.lnk" "$INSTDIR\Pixakeet.exe"

  WriteRegStr HKCU "${KEY}" "DisplayName" "Pixakeet"
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\Pixakeet.exe"
  WriteRegStr HKCU "${KEY}" "Publisher" "Kei333x"
  WriteRegStr HKCU "${KEY}" "URLInfoAbout" "https://github.com/Kei333x/pixakeet"
  WriteRegStr HKCU "${KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "${KEY}" "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
  WriteRegDWORD HKCU "${KEY}" "EstimatedSize" ${SIZE_KB}
  WriteRegDWORD HKCU "${KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${KEY}" "NoRepair" 1
SectionEnd

Section Uninstall
  Call un.WaitClosed
  SetOutPath "$TEMP"
  RMDir /r "$INSTDIR\_new"
  RMDir /r "$INSTDIR\_internal"
  Delete "$INSTDIR\Pixakeet.exe"
  ${If} ${FileExists} "$INSTDIR\_internal\*.*"
  ${OrIf} ${FileExists} "$INSTDIR\Pixakeet.exe"
    MessageBox MB_ICONEXCLAMATION "$(INCOMPLETE)" /SD IDOK ; la voce in Windows resta, per poter riprovare
    SetErrorLevel 5
    Quit
  ${EndIf}
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  Delete "$SMPROGRAMS\Pixakeet.lnk"
  Delete "$DESKTOP\Pixakeet.lnk"
  DeleteRegKey HKCU "${KEY}"
SectionEnd
