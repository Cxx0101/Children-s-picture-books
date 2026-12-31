[Setup]
AppId=MoonPondBooks.Studio
AppName=月亮池绘本工作室
AppVersion=1.0.0
DefaultDirName={localappdata}\Programs\MoonPond
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\out
OutputBaseFilename=MoonPond-Windows-x64-Setup
Compression=lzma2/fast
SolidCompression=yes
DisableProgramGroupPage=yes
WizardStyle=modern
UninstallDisplayIcon={app}\MoonPond.exe
CloseApplications=yes

[Files]
Source: "..\dist\MoonPond\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{userprograms}\月亮池绘本工作室"; Filename: "{app}\MoonPond.exe"
Name: "{userdesktop}\月亮池绘本工作室"; Filename: "{app}\MoonPond.exe"

[Run]
Filename: "{app}\MoonPond.exe"; Description: "启动月亮池绘本工作室"; Flags: nowait postinstall skipifsilent
