; Installer for Windows. Called by build.sh.
[Setup]
AppId={{6B0E2F3C-5A1D-4E8B-9C47-2F8D1A7E50C3}
AppName=Zero Aeterna
AppVersion={#Version}
AppVerName=Zero Aeterna {#Version}
DefaultDirName={autopf}\Zero Aeterna
DefaultGroupName=Zero Aeterna
DisableProgramGroupPage=yes
; Everybody may install it for themselves without the password of an administrator.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
WizardStyle=modern dynamic
WizardImageFile=wizard.png
WizardSmallImageFile=wizard_small.png
SetupIconFile=..\..\game\art\ui\program.ico
UninstallDisplayIcon={app}\Zero Aeterna.exe
UninstallDisplayName=Zero Aeterna
LicenseFile=licences\Licence GPL 2.0.txt
OutputDir={#Target}
OutputBaseFilename=Zero Aeterna {#Version} Setup
Compression=lzma2/max
SolidCompression=yes
LZMAUseSeparateProcess=yes
LZMANumBlockThreads=4
DiskSpanning=no
CloseApplications=yes

[Languages]
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "{#Source}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Zero Aeterna"; Filename: "{app}\Zero Aeterna.exe"
Name: "{autodesktop}\Zero Aeterna"; Filename: "{app}\Zero Aeterna.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Zero Aeterna.exe"; Description: "{cm:LaunchProgram,Zero Aeterna}"; Flags: nowait postinstall skipifsilent
