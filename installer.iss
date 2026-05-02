[Setup]
AppName=Ripify
AppVersion=1.0.1
AppPublisher=R14LP
AppPublisherURL=https://github.com/R14LP/ripify
AppSupportURL=https://github.com/R14LP/ripify/issues
DefaultDirName={autopf}\Ripify
DisableDirPage=no
DisableProgramGroupPage=yes
OutputDir=installer_output
OutputBaseFilename=Ripify_Setup_v1.0.1
SetupIconFile=ripify.ico
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
UninstallDisplayIcon={app}\Ripify.exe
UninstallDisplayName=Ripify

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"; Flags: unchecked

[Files]
Source: "dist\Ripify.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\ffmpeg.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\ffprobe.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{commondesktop}\Ripify"; Filename: "{app}\Ripify.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Ripify.exe"; Description: "Launch Ripify"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}"
