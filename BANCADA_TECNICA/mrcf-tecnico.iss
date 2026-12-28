; MRCF Técnico: instalador local, estatística civil, sem motor Mega ou dados.
#ifndef BuildVersion
#define BuildVersion "1.2.2"
#endif
#ifndef Suffix
#define Suffix "Candidato"
#endif
#ifndef SetupOut
#define SetupOut "..\_build_mrcf\setup"
#endif
#ifndef PayloadDir
#define PayloadDir "..\_build_mrcf\dist\MRCF-Tecnico"
#endif
#define ChannelId "douglas.mrcf.tecnico.blocos." + Suffix
[Setup]
AppId={#ChannelId}
AppName=MRCF Tecnico Blocos {#Suffix}
AppVersion={#BuildVersion}
VersionInfoVersion={#BuildVersion}
AppPublisher=Douglas Correa Cavasso
DefaultDirName={localappdata}\Programs\MRCF Tecnico Blocos {#Suffix}
DefaultGroupName=MRCF Tecnico Blocos {#Suffix}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UsePreviousAppDir=yes
CloseApplications=no
RestartApplications=no
WizardStyle=modern
Compression=lzma2/fast
SolidCompression=yes
SetupLogging=yes
UninstallDisplayIcon={app}\MRCF-Tecnico.exe
OutputDir={#SetupOut}
OutputBaseFilename=MRCF-Tecnico-Blocos-{#Suffix}-{#BuildVersion}-Windows-x64
SetupIconFile=mrcf.ico
AppUpdatesURL=https://github.com/douglascorreacavasso/MCRF---padr-es-de-dados-menores
[Files]
Source: "{#PayloadDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{autoprograms}\MRCF Tecnico Blocos {#Suffix}"; Filename: "{app}\MRCF-Tecnico-Shell.exe"; WorkingDir: "{app}"
[Run]
Filename: "{app}\MRCF-Tecnico-Shell.exe"; Description: "Abrir MRCF Tecnico"; Flags: nowait postinstall skipifsilent
[Code]
const DeployKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{#ChannelId}_is1';
function NextNumber(var S: String): Integer;
var P: Integer; Part: String;
begin
  P := Pos('.', S);
  if P = 0 then begin Part := S; S := ''; end
  else begin Part := Copy(S, 1, P-1); Delete(S, 1, P); end;
  Result := StrToIntDef(Part, -1);
end;
function InitializeSetup(): Boolean;
var Old, Current: String; I, A, B: Integer;
begin
  Result := True;
  if not RegQueryStringValue(HKCU, DeployKey, 'DisplayVersion', Old) then Exit;
  Current := '{#BuildVersion}';
  for I := 1 to 3 do begin
    A := NextNumber(Old); B := NextNumber(Current);
    if (A < 0) or (B < 0) or (A > B) then begin
      Log('Downgrade ou versão desconhecida: nada foi instalado.');
      Result := False; Exit;
    end;
    if A < B then Exit;
  end;
end;

