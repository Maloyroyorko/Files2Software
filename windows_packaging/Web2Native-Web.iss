#include "generated\payload.iss"
[Setup]
AppId=Web2NativeStudioWebBootstrap
AppName=Web2Native Studio Web Installer
AppVersion={#AppVersion}
AppPublisher=Maloy Roy Orko | Web Security Insights
AppPublisherURL=https://github.com/Maloyroyorko/Files2Software
CreateAppDir=no
Uninstallable=no
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableWelcomePage=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
SetupIconFile=generated\Web2Native.ico
OutputDir=..\dist\release
OutputBaseFilename=Web2Native-Studio-{#AppVersion}-WebSetup-x64
WizardStyle=modern
Compression=lzma2

[Code]
var
  DownloadPage: TDownloadWizardPage;

procedure InitializeWizard;
begin
  WizardForm.WelcomeLabel2.Caption :=
    'This installer downloads the exact Web2Native Studio release from GitHub, verifies its SHA-256 checksum, and opens the installation wizard. You can then choose the drive, folder and shortcuts.';
  DownloadPage := CreateDownloadPage('Downloading Web2Native Studio',
    'Downloading and checking the official installation package. Please wait.', nil);
  DownloadPage.ShowBaseNameInsteadOfUrl := True;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  PayloadPath: String;
  ExitCode: Integer;
begin
  Result := '';
  if WizardSilent then begin
    Result := 'The web installer requires interactive setup. Use the offline installer for unattended installation.';
    exit;
  end;
  DownloadPage.Clear;
  DownloadPage.Add('{#PayloadURL}', '{#PayloadName}', '{#PayloadSHA256}');
  DownloadPage.Show;
  try
    try
      DownloadPage.Download;
      PayloadPath := ExpandConstant('{tmp}\{#PayloadName}');
      if CompareText(GetSHA256OfFile(PayloadPath), '{#PayloadSHA256}') <> 0 then
        RaiseException('The downloaded installer checksum does not match.');
    except
      Result := 'Download or verification failed. The release may not yet be public. No downloaded program was started. ' + GetExceptionMessage;
    end;
  finally
    DownloadPage.Hide;
  end;
  if Result <> '' then exit;
  if not Exec(PayloadPath, '', ExpandConstant('{tmp}'), SW_SHOW,
      ewWaitUntilTerminated, ExitCode) then
    Result := 'Unable to start the verified installation wizard.'
  else if ExitCode <> 0 then
    Result := 'Installation was cancelled or failed (exit code ' + IntToStr(ExitCode) + ').';
end;
