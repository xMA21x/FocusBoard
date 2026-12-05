; FocusBoard Windows installer (Inno Setup 6)
#define MyAppName "FocusBoard"
#define MyAppVersion "2.0.0"
#define MyAppPublisher "FocusBoard"
#define MyAppExeName "FocusBoard.exe"

[Setup]
AppId={{B7C2C5D8-43B4-4F65-A9A4-FOCUSBOARD2026}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\FocusBoard
DefaultGroupName=FocusBoard
UninstallDisplayIcon={app}\{#MyAppExeName}
SetupIconFile=assets\FocusBoard.ico
OutputDir=installer
OutputBaseFilename=FocusBoard-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=lowest
DisableProgramGroupPage=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "dist\FocusBoard.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\FocusBoard"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\FocusBoard"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch FocusBoard"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Keep %LOCALAPPDATA%\FocusBoard so usage history is not deleted on uninstall.
