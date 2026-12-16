; Windows installer for the desktop app. Built by desktop\build.ps1:
;   ISCC.exe /DAppVersion=0.1.0 /DSourceDir=<pyinstaller dist\daedalus> /O<out> daedalus.iss
; Per-user, no admin: installs to %LOCALAPPDATA%\Programs\Daedalus, like VS Code's
; user installer. User data lives in %LOCALAPPDATA%\Daedalus and survives an uninstall.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
; Never change AppId: it is how an upgrade finds the installed copy.
AppId={{8C1E5B52-4D3A-4F0B-9A61-6D2E7C9B1A44}
AppName=Daedalus
AppVersion={#AppVersion}
AppPublisher=Daedalus
DefaultDirName={localappdata}\Programs\Daedalus
DefaultGroupName=Daedalus
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputBaseFilename=Daedalus-Setup-{#AppVersion}
SetupIconFile=daedalus.ico
UninstallDisplayIcon={app}\daedalus.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
; Upgrading while the app runs would leave half-replaced files.
CloseApplications=yes

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; Flags: unchecked
Name: "ollama"; Description: "Install &Ollama (recommended: Daedalus needs it to answer)"; Check: not OllamaInstalled

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Daedalus"; Filename: "{app}\daedalus.exe"
Name: "{autodesktop}\Daedalus"; Filename: "{app}\daedalus.exe"; Tasks: desktopicon

[Run]
; Ollama's own installer, fetched from ollama.com during setup (never bundled).
Filename: "{tmp}\OllamaSetup.exe"; Parameters: "/VERYSILENT /NORESTART /SUPPRESSMSGBOXES"; \
  StatusMsg: "Installing Ollama..."; Tasks: ollama; Flags: waituntilterminated
Filename: "{app}\daedalus.exe"; Description: "Launch Daedalus"; Flags: nowait postinstall skipifsilent
; An in-app update runs this installer silently with /RELAUNCH=1: reopen the app after.
Filename: "{app}\daedalus.exe"; Flags: nowait; Check: Relaunch

[Code]
var
  DownloadPage: TDownloadWizardPage;
  DeleteData, RemoveOllama: Boolean;
  OllamaChecked, OllamaFound: Boolean;   // OllamaInstalled's cached answer

function Relaunch: Boolean;
begin
  Result := ExpandConstant('{param:RELAUNCH|0}') = '1';
end;

// An Ollama server already answering where Daedalus looks for it. Catches Ollama
// running in WSL, Docker or anywhere else with no ollama.exe on this side.
function OllamaServerRunning: Boolean;
var
  Http: Variant;
begin
  Result := False;
  try
    Http := CreateOleObject('WinHttp.WinHttpRequest.5.1');
    Http.SetTimeouts(1000, 1000, 1000, 1000);
    Http.Open('GET', 'http://127.0.0.1:11434/api/version', False);
    Http.Send('');
    Result := Http.Status = 200;
  except
    // nothing listening: not installed as far as this check can tell
  end;
end;

// A Windows copy of Ollama: its installer's default places, or anywhere on PATH.
function OllamaOnWindows: Boolean;
begin
  Result := FileExists(ExpandConstant('{localappdata}\Programs\Ollama\ollama.exe'))
    or FileExists(ExpandConstant('{commonpf64}\Ollama\ollama.exe'))
    or (FileSearch('ollama.exe', GetEnv('PATH')) <> '');
end;

// Called several times by the wizard, so the answer is worked out once.
function OllamaInstalled: Boolean;
begin
  if not OllamaChecked then begin
    OllamaFound := OllamaOnWindows or OllamaServerRunning;
    OllamaChecked := True;
  end;
  Result := OllamaFound;
end;

procedure InitializeWizard;
begin
  DownloadPage := CreateDownloadPage(SetupMessage(msgWizardPreparing), 'Downloading Ollama...', nil);
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if (CurPageID = wpReady) and WizardIsTaskSelected('ollama') then begin
    DownloadPage.Clear;
    DownloadPage.Add('https://ollama.com/download/OllamaSetup.exe', 'OllamaSetup.exe', '');
    DownloadPage.Show;
    try
      try
        DownloadPage.Download;
      except
        // No internet is not a reason to stop: Daedalus installs, and the app
        // itself points at ollama.com when Ollama is missing.
        MsgBox('Could not download Ollama (' + GetExceptionMessage + ').' + #13#10 +
               'Daedalus will still be installed; get Ollama later from ollama.com.', mbInformation, MB_OK);
        WizardSelectTasks('!ollama');
      end;
    finally
      DownloadPage.Hide;
    end;
  end;
end;

// ── Uninstall: two opt-in questions, both "No" by default ──────────────────
// Asked before anything is removed; a silent uninstall (/VERYSILENT, as the
// updater and CI use) asks nothing and keeps everything.
function InitializeUninstall: Boolean;
begin
  Result := True;
  if UninstallSilent then exit;
  DeleteData := MsgBox('Also delete your Daedalus data?' + #13#10 + #13#10 +
    'Chats, sensor readings, documents and rig tokens in' + #13#10 +
    ExpandConstant('{localappdata}\Daedalus') + #13#10 + #13#10 +
    'This cannot be undone. Choose No to keep it for a later install.',
    mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES;
  if OllamaOnWindows then
    RemoveOllama := MsgBox('Also uninstall Ollama and delete every model it downloaded?' + #13#10 + #13#10 +
      'Other apps that use Ollama will stop working.',
      mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Code: Integer;
  Unins: String;
begin
  if CurUninstallStep <> usPostUninstall then exit;
  if DeleteData then
    DelTree(ExpandConstant('{localappdata}\Daedalus'), True, True, True);
  if RemoveOllama then begin
    // The tray app and server hold their files open; stop them first.
    Exec('taskkill.exe', '/F /IM "ollama app.exe"', '', SW_HIDE, ewWaitUntilTerminated, Code);
    Exec('taskkill.exe', '/F /IM ollama.exe', '', SW_HIDE, ewWaitUntilTerminated, Code);
    Unins := ExpandConstant('{localappdata}\Programs\Ollama\unins000.exe');
    if FileExists(Unins) then
      Exec(Unins, '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART', '', SW_HIDE, ewWaitUntilTerminated, Code);
    DelTree(ExpandConstant('{%USERPROFILE}\.ollama'), True, True, True);
    DelTree(ExpandConstant('{localappdata}\Ollama'), True, True, True);
  end;
end;
