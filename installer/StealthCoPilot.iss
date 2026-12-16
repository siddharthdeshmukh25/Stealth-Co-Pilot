; Stealth Co-Pilot - Windows installer (Inno Setup 6).
;
; Build:  ISCC.exe installer\StealthCoPilot.iss /DAppVersion=1.2.3
; Needs:  dist\StealthInterviewCoPilot.exe (the PyInstaller build from the workflow)
;
; The app installs per-user under %LOCALAPPDATA%\Programs so the in-app updater can
; replace its own EXE without a UAC prompt on every release. User data lives in
; %LOCALAPPDATA%\StealthInterviewCoPilot and is deliberately left in place on
; uninstall (interview history, downloaded speech model, settings).
;
; Running a newer Setup on a PC that already has the app is an UPDATE: the wizard
; checks for the previous install, shows a short "Update available" box and skips
; the licence, folder, Start Menu and task pages. A fresh PC still sees the full
; wizard. The EXE icon is refreshed in the Windows shell so the taskbar picks up
; the new mark instead of the cached old one.

#ifndef AppVersion
  #define AppVersion "1.1.7"
#endif

#define AppName "Stealth Co-Pilot"
#define AppExe "StealthInterviewCoPilot.exe"
#define AppPublisher "Siddharth Deshmukh"
#define AppUrl "https://stealth-co-pilot.vercel.app"

[Setup]
AppId={{8F4C1B62-6D2E-4B4A-9A3E-0C5F5B7D9E21}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppUrl}
AppSupportURL={#AppUrl}
AppUpdatesURL={#AppUrl}
VersionInfoVersion={#AppVersion}
VersionInfoDescription={#AppName} Setup
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
DisableDirPage=auto
DisableProgramGroupPage=auto
LicenseFile=LICENSE.txt
OutputDir=..\dist
OutputBaseFilename=StealthInterviewCoPilot-Setup-v{#AppVersion}
SetupIconFile=..\assets\stealth_copilot.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop icon"; GroupDescription: "Additional icons:"
Name: "quicklaunchicon"; Description: "Create a Quick Launch icon"; GroupDescription: "Additional icons:"; Flags: unchecked

[Files]
Source: "..\dist\{#AppExe}"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\assets\stealth_copilot.ico"; DestDir: "{app}\assets"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
; {userdesktop} follows a OneDrive-redirected desktop; the public {autodesktop}
; folder is invisible to people whose Desktop lives in OneDrive, which is why the
; shortcut looked missing after install.
Name: "{userdesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; IconFilename: "{app}\{#AppExe}"; Tasks: desktopicon; Check: WantDesktopIcon
Name: "{userappdata}\Microsoft\Internet Explorer\Quick Launch\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Tasks: quicklaunchicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Launch {#AppName}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; The wizard's own leftovers only; %LOCALAPPDATA%\StealthInterviewCoPilot stays.
Type: filesandordirs; Name: "{app}\assets"

[Code]
var
  UpdateMode: Boolean;
  PreviousVersion: String;
  PreviousLocation: String;
  UpdatePage: TOutputMsgWizardPage;

// Ask the Windows shell to re-read the icon of the updated EXE. Without this the
// pinned taskbar button kept drawing the icon cached from the previous build.
procedure SHChangeNotify(wEventId: Longint; uFlags: Cardinal; dwItem1: Longint;
  dwItem2: Longint); external 'SHChangeNotify@shell32.dll stdcall';

function ReadPreviousInstall(): Boolean;
var
  Key: String;
  Version: String;
  Location: String;
begin
  Key := 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F4C1B62-6D2E-4B4A-9A3E-0C5F5B7D9E21}_is1';
  Result := RegQueryStringValue(HKCU, Key, 'DisplayVersion', Version) and (Version <> '');
  if Result then
  begin
    if RegQueryStringValue(HKCU, Key, 'InstallLocation', Location) and (Location <> '') then
    begin
      if Location[Length(Location)] <> '\' then
        Location := Location + '\';
      Result := FileExists(Location + '{#AppExe}');
      if Result then
      begin
        PreviousVersion := Version;
        PreviousLocation := Location;
      end;
    end
    else
      Result := False;
  end;
end;

function InitializeSetup(): Boolean;
begin
  UpdateMode := ReadPreviousInstall();
  Result := True;
end;

procedure InitializeWizard();
begin
  if not UpdateMode then
    Exit;
  UpdatePage := CreateOutputMsgPage(wpWelcome,
    'Update available',
    Format('Stealth Co-Pilot %s is already installed on this PC.', [PreviousVersion]),
    Format('Version {#AppVersion} is ready to install.', []) + #13#10 + #13#10 +
    'Installed in: ' + PreviousLocation + #13#10 + #13#10 +
    'The app closes for a moment and opens again on the new version. Your rooms, ' +
    'interview history, settings and update folder stay exactly as they are.' + #13#10 + #13#10 +
    'Click Install to update now.');
end;

function WantDesktopIcon(): Boolean;
begin
  // An update must not add a desktop shortcut the user never asked for.
  Result := (not UpdateMode) or FileExists(ExpandConstant('{userdesktop}\{#AppName}.lnk'));
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := False;
  if UpdateMode then
    Result := (PageID = wpWelcome) or (PageID = wpLicense) or (PageID = wpSelectDir) or
      (PageID = wpSelectComponents) or (PageID = wpSelectTasks) or
      (PageID = wpSelectProgramGroup) or (PageID = wpReady) or
      (PageID = wpUserInfo) or (PageID = wpInfoBefore) or (PageID = wpInfoAfter);
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  ResultCode: Integer;
begin
  if CurStep = ssInstall then
  begin
    if UpdateMode then
    begin
      // Close a running copy first so the EXE can be replaced without a prompt.
      Log('Update mode: closing a running ' + '{#AppExe}');
      Exec(ExpandConstant('{sys}\taskkill.exe'), '/f /im {#AppExe}', '',
           SW_HIDE, ewWaitUntilTerminated, ResultCode);
    end;
  end;
  if CurStep = ssPostInstall then
  begin
    Log('Desktop folder: ' + ExpandConstant('{userdesktop}'));
    SHChangeNotify($08000000, $0000, 0, 0);
    if FileExists(ExpandConstant('{sys}\ie4uinit.exe')) then
      Exec(ExpandConstant('{sys}\ie4uinit.exe'), '-show', '',
           SW_HIDE, ewWaitUntilTerminated, ResultCode);
  end;
end;

[Messages]
WelcomeLabel2=This will install [name/ver] on your computer.%n%nThe app keeps its updates, interview history and speech model in your own user folder, and it updates itself in place.%n%nIt is recommended that you close all other applications before continuing.
