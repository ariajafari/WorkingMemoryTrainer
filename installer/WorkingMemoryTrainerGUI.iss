; WorkingMemoryTrainer GUI online installer.
; Place this file in the project's installer directory.
; Compile with /DPythonSHA256=<hash> /DModelSHA256=<hash>.
#ifndef PythonSHA256
  #error Supply PythonSHA256 when compiling
#endif
#ifndef ModelSHA256
  #error Supply ModelSHA256 when compiling
#endif

[Setup]
AppId=WorkingMemoryTrainer.GUI.Online
AppName=Working Memory Trainer
AppVersion=0.1.0
VersionInfoVersion=0.1.0.0
VersionInfoCompany=Aria Jafari
AppPublisher=Aria Jafari
AppPublisherURL=https://github.com/ariajafari/WorkingMemoryTrainer
DefaultDirName={localappdata}\Programs\WorkingMemoryTrainer
DefaultGroupName=Working Memory Trainer
DisableDirPage=no
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
MinVersion=10.0.17763
OutputDir=..\release
OutputBaseFilename=WorkingMemoryTrainer-GUI-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchiveExtraction=full
SetupLogging=yes
UninstallDisplayName=Working Memory Trainer
SetupIconFile=..\assets\img\working_brain.ico
UninstallDisplayIcon={app}\assets\img\working_brain.ico

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
; Only application source, assets, docs, and setup scripts are embedded.
Source: "..\src\*"; DestDir: "{app}\src"; Excludes: "__pycache__,*.pyc,*.pyo"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\assets\*"; DestDir: "{app}\assets"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\audio\*"; DestDir: "{app}\audio"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\PRIVACY.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\DISCLAIMER.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\requirements.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\requirements-lock.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\requirements-lock.txt"; Flags: dontcopy noencryption
Source: "download_model.py"; DestDir: "{app}\installer"; Flags: ignoreversion
Source: "download_model.py"; Flags: dontcopy noencryption
; These files are downloaded and prepared on the target PC, not embedded.
; Scripts contains pip-generated launchers with absolute staging paths; the
; application uses python.exe/pythonw.exe and module invocation instead.
Source: "{tmp}\wmt-stage\python\tools\*"; DestDir: "{app}\python"; Excludes: "\Scripts\*,__pycache__,*.pyc,*.pyo"; ExternalSize: 850000000; Flags: external ignoreversion recursesubdirs createallsubdirs
Source: "{tmp}\wmt-stage\model\*"; DestDir: "{app}\models\Nava-ct2"; Excludes: "\.cache\*"; ExternalSize: 1630000000; Flags: external ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Working Memory Trainer"; Filename: "{app}\python\pythonw.exe"; Parameters: "-E -s -B -m src.gui.main"; WorkingDir: "{app}"; IconFilename: "{app}\assets\img\working_brain.ico"
Name: "{autodesktop}\Working Memory Trainer"; Filename: "{app}\python\pythonw.exe"; Parameters: "-E -s -B -m src.gui.main"; WorkingDir: "{app}"; IconFilename: "{app}\assets\img\working_brain.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: "-E -s -B -m src.gui.main"; WorkingDir: "{app}"; Description: "Launch Working Memory Trainer"; Flags: nowait postinstall skipifsilent

[Code]
const
  PythonURL = 'https://api.nuget.org/v3-flatcontainer/python/3.12.10/python.3.12.10.nupkg';
  VCRedistURL = 'https://aka.ms/vc14/vc_redist.x64.exe';
  VCRuntimeKey = 'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64';

var
  DownloadPage: TDownloadWizardPage;
  ProgressPage: TOutputMarqueeProgressWizardPage;

procedure InitializeWizard;
begin
  DownloadPage := CreateDownloadPage('Downloading prerequisites',
    'Setup obtains required software directly from upstream providers.', nil);
  DownloadPage.ShowBaseNameInsteadOfUrl := True;
  ProgressPage := CreateOutputMarqueeProgressPage('Preparing Working Memory Trainer',
    'Internet access is required for this initial installation.');
end;

function VCInstalledAtRoot(Root: Integer): Boolean;
var
  Installed, Major, Minor, Build: Cardinal;
begin
  Result := False;
  if not RegQueryDWordValue(Root, VCRuntimeKey, 'Installed', Installed) then Exit;
  if Installed <> 1 then Exit;
  if not RegQueryDWordValue(Root, VCRuntimeKey, 'Major', Major) then Exit;
  if not RegQueryDWordValue(Root, VCRuntimeKey, 'Minor', Minor) then Exit;
  if not RegQueryDWordValue(Root, VCRuntimeKey, 'Bld', Build) then Exit;
  Result := (Major > 14) or ((Major = 14) and
    ((Minor > 52) or ((Minor = 52) and (Build >= 37029))));
end;

function VCRuntimeReady: Boolean;
begin
  Result := VCInstalledAtRoot(HKLM64) or VCInstalledAtRoot(HKLM32);
end;

procedure RunChecked(const Exe, Params, WorkDir, LabelText: String);
var
  ExitCode: Integer;
begin
  ProgressPage.SetText(LabelText, 'See Setup log for details.');
  if not ExecAndLogOutput(Exe, Params, WorkDir, SW_SHOWNORMAL,
    ewWaitUntilTerminated, ExitCode, nil) then
    RaiseException(LabelText + ': could not start process (' + IntToStr(ExitCode) + ').');
  if ExitCode <> 0 then
    RaiseException(LabelText + ': process returned ' + IntToStr(ExitCode) + '.');
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  TempDir, StageDir, PyExe, ModelDir, PowerShell, Redist: String;
  ExitCode: Integer;
  NeedVC: Boolean;
begin
  Result := '';
  NeedsRestart := False;
  TempDir := ExpandConstant('{tmp}');
  StageDir := TempDir + '\wmt-stage';
  ModelDir := StageDir + '\model';
  Redist := TempDir + '\vc_redist.x64.exe';
  NeedVC := not VCRuntimeReady;
  try
    if DirExists(StageDir) then
      if not DelTree(StageDir, True, True, True) then
        RaiseException('Could not reset the temporary installation directory.');
    if not ForceDirectories(StageDir + '\python') then
      RaiseException('Could not create the temporary Python directory.');
    if not ForceDirectories(ModelDir) then
      RaiseException('Could not create the temporary model directory.');

    DownloadPage.Clear;
    DownloadPage.Add(PythonURL, 'python.zip', '{#PythonSHA256}');
    if NeedVC then
      DownloadPage.Add(VCRedistURL, 'vc_redist.x64.exe', '');
    DownloadPage.Show;
    try
      DownloadPage.Download;
    finally
      DownloadPage.Hide;
    end;

    ProgressPage.Show;
    try
      if NeedVC then begin
        PowerShell := ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe');
        RunChecked(PowerShell,
          '-NoProfile -NonInteractive -Command "$s = Get-AuthenticodeSignature -LiteralPath ''.\vc_redist.x64.exe''; if ($s.Status -ne ''Valid'' -or $s.SignerCertificate.Subject -notmatch ''(^|, )O=Microsoft Corporation(,|$)'') { exit 1 }; exit 0"',
          TempDir, 'Verifying Microsoft runtime signature');
        ProgressPage.SetText('Installing Microsoft Visual C++ runtime',
          'Windows may ask for administrator permission. Follow the Microsoft installer.');
        if not ShellExec('runas', Redist, '/install /norestart', TempDir,
          SW_SHOWNORMAL, ewWaitUntilTerminated, ExitCode) then
          RaiseException('Microsoft runtime installation could not start (' + IntToStr(ExitCode) + ').');
        if (ExitCode = 3010) or (ExitCode = 1641) then begin
          NeedsRestart := True;
          RaiseException('Restart Windows, then run this setup again.');
        end;
        if (ExitCode <> 0) and (ExitCode <> 1638) then
          RaiseException('Microsoft runtime installation returned ' + IntToStr(ExitCode) + '.');
        if not VCRuntimeReady then
          RaiseException('Required Microsoft x64 runtime version was not detected.');
      end;

      ProgressPage.SetText('Extracting private Python', 'Python 3.12.10');
      ExtractArchive(TempDir + '\python.zip', StageDir + '\python', '', True, nil);
      PyExe := StageDir + '\python\tools\python.exe';
      if not FileExists(PyExe) or not FileExists(StageDir + '\python\tools\pythonw.exe') then
        RaiseException('Expected Python executables are missing from the downloaded package.');
      ExtractTemporaryFile('requirements-lock.txt');
      ExtractTemporaryFile('download_model.py');
      RunChecked(PyExe,
        '-I -B -m pip --isolated install --index-url https://pypi.org/simple --only-binary=:all: --no-user --no-cache-dir --no-compile --disable-pip-version-check --no-warn-script-location --progress-bar off -r "' + TempDir + '\requirements-lock.txt"',
        TempDir, 'Downloading and installing Python libraries');
      RunChecked(PyExe, '-I -B -m pip check', TempDir, 'Checking Python dependencies');
      RunChecked(PyExe, '-I -B -c "from PySide6 import QtCore, QtGui, QtWidgets; import pygame, sounddevice, faster_whisper, reportlab"', TempDir, 'Checking application imports');
      RunChecked(PyExe, '-I -B "' + TempDir + '\download_model.py" --destination "' + ModelDir + '"',
        TempDir, 'Downloading Nava model (approximately 1.6 GB)');
      ProgressPage.SetText('Verifying downloaded model', 'Checking model.bin SHA-256');
      if not FileExists(ModelDir + '\model.bin') then
        RaiseException('Nava model.bin is missing.');
      if CompareText(GetSHA256OfFile(ModelDir + '\model.bin'), '{#ModelSHA256}') <> 0 then
        RaiseException('Nava model SHA-256 mismatch.');
      if not FileExists(ModelDir + '\config.json') or not FileExists(ModelDir + '\tokenizer.json') then
        RaiseException('Required Nava configuration files are missing.');
    finally
      ProgressPage.Hide;
    end;
  except
    Result := GetExceptionMessage;
    Log('Preparation failed: ' + Result);
  end;
end;
