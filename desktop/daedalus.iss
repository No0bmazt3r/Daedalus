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

[Code]
var
  DownloadPage: TDownloadWizardPage;

function OllamaInstalled: Boolean;
begin
  Result := FileExists(ExpandConstant('{localappdata}\Programs\Ollama\ollama.exe'))
    or FileExists(ExpandConstant('{commonpf64}\Ollama\ollama.exe'));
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
