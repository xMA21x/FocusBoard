; FocusBoard V3 Windows installer
#define MyAppName "FocusBoard"
#define MyAppVersion "3.0.0"
#define MyAppPublisher "FocusBoard"
#define MyAppExeName "FocusBoard.exe"

[Setup]
AppId={{D93F1A62-8B41-4D1C-A7E5-63F2B9C4D810}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\FocusBoard V3
DefaultGroupName=FocusBoard V3
UninstallDisplayIcon={app}\{#MyAppExeName}
SetupIconFile=assets\FocusBoard.ico
OutputDir=installer
OutputBaseFilename=FocusBoard-V3-Setup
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
Name: "{group}\FocusBoard V3"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\FocusBoard V3"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch FocusBoard V3"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Keep %LOCALAPPDATA%\FocusBoard so the existing usage.db is preserved.
