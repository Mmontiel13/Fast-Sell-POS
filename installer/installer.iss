; ============================================================================
; Fast Sale POS — Inno Setup Script
; Compilar: File > Open este archivo en Inno Setup, luego Build > Compile
; Genera: installer\Output\FastSalePOS-Setup.exe
; ============================================================================

#define MyAppName      "Fast Sale POS"
#define MyAppVersion   "1.0.0"
#define MyAppPublisher "XHelio"
#define MyAppURL       "https://fastsell-web.vercel.app/"
#define MyAppExeName   "FastSalePOS.exe"

[Setup]
; GUID fijo — NO cambiar entre versiones, es lo que detecta instalaciones previas
AppId={{8C633EE3-F43E-4D05-BD03-B7F3945CC9C8}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}

; Instala en Program Files\FastSalePOS
DefaultDirName={autopf}\FastSalePOS
DefaultGroupName=Fast Sale POS
DisableProgramGroupPage=yes

; Nombre de salida consistente (la landing siempre apunta a este nombre)
OutputDir=Output
OutputBaseFilename=FastSalePOS-Setup

; Icono del instalador (debe existir en assets/)
SetupIconFile=..\assets\app_icon.ico

Compression=lzma2
SolidCompression=yes
WizardStyle=modern

; Requiere admin para instalar en Program Files
PrivilegesRequired=admin

UninstallDisplayIcon={app}\{#MyAppExeName}
ArchitecturesInstallIn64BitMode=x64

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear acceso directo en el Escritorio"; \
  GroupDescription: "Iconos adicionales:"

[Files]
; Copia todo lo que generó PyInstaller en dist\FastSalePOS\
; Los datos del usuario (BD + fotos) viven en %LOCALAPPDATA%\FastSalePOS\
; y NUNCA se tocan aquí — actualizar el instalador no borra datos del usuario.
Source: "..\dist\FastSalePOS\*"; \
  DestDir: "{app}"; \
  Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}";           Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Desinstalar {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}";     Filename: "{app}\{#MyAppExeName}"; \
  Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; \
  Description: "Iniciar {#MyAppName}"; \
  Flags: nowait postinstall skipifsilent

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    MsgBox(
      'Instalacion completada.' + #13#10 + #13#10 +
      'Credenciales de acceso por defecto:' + #13#10 +
      '   Usuario:     admin' + #13#10 +
      '   Contrasena:  admin123' + #13#10 + #13#10 +
      'Cambia esta contrasena desde Configuracion > Gestion de Usuarios.',
      mbInformation, MB_OK
    );
  end;
end;
