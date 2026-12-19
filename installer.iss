; Centi Wallpapers installer. Build the app first with build_exe.bat.
; Compile with Inno Setup 6 (ISCC.exe) on Windows.
#define MyAppName "Centi Wallpapers"
#define MyAppVersion "1.0.1"
#define MyAppPublisher "Centi"
#define MyAppExeName "CentiWallpapers.exe"

[Setup]
AppId={{B6A12F19-2C0A-4C9D-A8F7-7D7D1A6E2C41}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\Centi Wallpapers
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
UsePreviousAppDir=yes
OutputDir=output
OutputBaseFilename=CentiWallpapers_Setup
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
CloseApplications=yes
RestartApplications=no
Uninstallable=yes

[Dirs]
Name: "{app}"

[Files]
Source: "dist\CentiWallpapers\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Centi Wallpapers"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\Centi Wallpapers"; Filename: "{app}\{#MyAppExeName}"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch Centi Wallpapers"; Flags: nowait postinstall skipifsilent

; Intentionally do not add an UninstallDelete entry for {userappdata}\CentiWallpapers.
; Downloads, thumbnails, settings, and library metadata live there and survive upgrades/uninstall.
