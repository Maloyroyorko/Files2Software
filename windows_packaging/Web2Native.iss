#define AppName "Web2Native Studio"
#define AppVersion "1.0.0-rc.7"
[Setup]
AppId={{89A3F45C-55E1-4BF7-BCE0-0CF5638153A7}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Maloy Roy Orko | Web Security Insights
AppPublisherURL=https://www.websecurityinsights.my.id/
DefaultDirName={localappdata}\Programs\Web2Native Studio
DefaultGroupName=Web2Native Studio
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\Web2Native.exe
OutputDir=..\dist\release
OutputBaseFilename=Web2Native-Studio-1.0.0-rc.7-Setup-x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
[Files]
Source: "..\dist\Web2Native\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\Web2Native Studio"; Filename: "{app}\Web2Native.exe"
Name: "{group}\Uninstall Web2Native Studio"; Filename: "{uninstallexe}"
[Run]
Filename: "{app}\Web2Native.exe"; Description: "Launch Web2Native Studio"; Flags: nowait postinstall skipifsilent
