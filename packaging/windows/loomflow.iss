; The Windows installer. build.ps1 runs this with Inno Setup 6 after it has put the program in build\Loomflow.
#ifndef Version
  #error Run build.ps1, which passes the version.
#endif

[Setup]
AppId={{17701C6F-0E14-477A-A071-4D98594B0E31}
AppName=Loomflow
AppVersion={#Version}
AppVerName=Loomflow {#Version}
AppPublisher=Loomflow
AppPublisherURL=https://github.com/cardchase/loomflow
AppSupportURL=https://github.com/cardchase/loomflow/issues
AppUpdatesURL=https://github.com/cardchase/loomflow/releases
VersionInfoVersion={#Version}
; Installed for one person, so no administrator is needed.
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\Loomflow
DisableProgramGroupPage=yes
DisableDirPage=auto
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
WizardStyle=modern
SetupIconFile=loomflow.ico
UninstallDisplayIcon={app}\Loomflow.exe
UninstallDisplayName=Loomflow
Compression=lzma2/max
SolidCompression=yes
LZMANumBlockThreads=4
LZMAUseSeparateProcess=yes
CloseApplications=no
OutputDir=..\..\build\release
OutputBaseFilename=Loomflow-{#Version}-Windows-Setup

[Tasks]
Name: desktopicon; Description: "Add an icon to the desktop"
Name: startup; Description: "Start Loomflow when I sign in, so that schedules run"; Flags: unchecked

[InstallDelete]
; An update replaces these completely, so that files of the old version cannot be left between the new ones.
Type: filesandordirs; Name: "{app}\python"
Type: filesandordirs; Name: "{app}\app\backend\app"
Type: filesandordirs; Name: "{app}\app\frontend"
Type: files; Name: "{userstartup}\Loomflow.lnk"

[Files]
Source: "..\..\build\Loomflow\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\Loomflow"; Filename: "{app}\Loomflow.exe"
Name: "{autodesktop}\Loomflow"; Filename: "{app}\Loomflow.exe"; Tasks: desktopicon
Name: "{userstartup}\Loomflow"; Filename: "{app}\Loomflow.exe"; Parameters: "--background"; Tasks: startup

[Run]
Filename: "{app}\Loomflow.exe"; Description: "Start Loomflow"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{app}\Loomflow.exe"; Parameters: "--quit"; RunOnceId: "Quit"

[UninstallDelete]
; Files Python made while running. Your own files are in %LOCALAPPDATA%\Loomflow and are kept.
Type: filesandordirs; Name: "{app}\python"
Type: filesandordirs; Name: "{app}\app\backend\app"
Type: filesandordirs; Name: "{app}\app\backend\__pycache__"
Type: filesandordirs; Name: "{app}\app\backend\sandbox\__pycache__"

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
  ProgramPath: String;
begin
  Result := '';
  ProgramPath := ExpandConstant('{app}\Loomflow.exe');
  if FileExists(ProgramPath) then
    if not Exec(ProgramPath, '--quit', '', SW_HIDE, ewWaitUntilTerminated, Code) or (Code <> 0) then
      Result := 'Loomflow is still running. Quit it from its icon next to the clock, then try again.';
end;
