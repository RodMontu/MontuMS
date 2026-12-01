; Instalador de Reportes Automáticos SIGAD - Montuschi Consultores SpA
#ifndef AppVersion
  #define AppVersion "0.3.0"
#endif
#ifndef StageDir
  #define StageDir "..\build\stage"
#endif
#define Perfil GetEnv("PERFIL_CLIENTE")
#define ClaveInst GetEnv("CLAVE_INSTALADOR")
#if Perfil != "" && ClaveInst == ""
  #error "Falta la variable CLAVE_INSTALADOR para cifrar el instalador preconfigurado."
#endif

[Setup]
AppId={{6F0D2C54-9B1E-4E6A-8F3D-5A7C1B2E9D40}
AppName=Reportes Automáticos SIGAD
AppVersion={#AppVersion}
AppPublisher=Montuschi Consultores SpA
DefaultDirName={autopf}\Reportes Automaticos SIGAD
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
#if Perfil != ""
OutputBaseFilename=ReportesAutomaticosSIGAD-Setup-{#AppVersion}-preconfigurado
Password={#ClaveInst}
Encryption=yes
#else
OutputBaseFilename=ReportesAutomaticosSIGAD-Setup-{#AppVersion}
#endif
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName=Reportes Automáticos SIGAD

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[Messages]
es.WelcomeLabel1=Bienvenido al asistente de instalación de [name]
#if Perfil != ""
es.WelcomeLabel2=Esta instalación ya viene preconfigurada: el correo emisor, el acceso a SIGAD y los destinatarios están incluidos.%n%nSolo necesitará escribir el código de instalación que le entregó Montuschi Consultores. Al terminar, los reportes (ParaFM, Operaciones x Estado y Tracking ETA) quedarán activados y se descargarán y enviarán automáticamente de lunes a viernes a las 06:00 y 14:00.%n%nSe recomienda cerrar los demás programas antes de continuar.
es.FinishedLabel=La instalación terminó y los reportes quedaron activados: se enviarán automáticamente de lunes a viernes en los horarios indicados. Para ver el estado o cambiar los destinatarios, abra el panel.
es.PasswordLabel1=Esta instalación está protegida.
es.PasswordLabel3=Escriba el código de instalación que le entregó Montuschi Consultores y luego pulse Siguiente.
es.IncorrectPassword=El código no es correcto. Revíselo e inténtelo de nuevo.
#else
es.WelcomeLabel2=Este programa descargará automáticamente los reportes de SIGAD y los enviará por correo en los horarios definidos.%n%nEn los siguientes pasos se le pedirá el correo desde el cual se enviarán los reportes, el acceso a SIGAD y los destinatarios. Todo podrá modificarse después desde el panel.%n%nPresione "Siguiente" para continuar.
es.FinishedLabel=La instalación terminó. Los reportes todavía NO se enviarán solos: cuando Montuschi Consultores le confirme el traspaso, abra el panel y active la ejecución automática en la pestaña Herramientas.
#endif

[Files]
Source: "{#StageDir}\python\*"; DestDir: "{app}\python"; Flags: recursesubdirs createallsubdirs ignoreversion; Excludes: "__pycache__"
Source: "{#StageDir}\browsers\*"; DestDir: "{app}\browsers"; Flags: recursesubdirs createallsubdirs ignoreversion
#if Perfil != ""
Source: "{#Perfil}"; DestDir: "{tmp}"; DestName: "perfil_cliente.json"; Flags: deleteafterinstall
#endif

[Icons]
Name: "{autoprograms}\Reportes Automáticos SIGAD\Panel de Reportes SIGAD"; Filename: "{app}\python\pythonw.exe"; Parameters: "-m reportes_sigad panel"; WorkingDir: "{app}"; Comment: "Ver el estado y cambiar la configuración"
Name: "{autoprograms}\Reportes Automáticos SIGAD\Desinstalar"; Filename: "{uninstallexe}"
Name: "{userdesktop}\Reportes SIGAD"; Filename: "{app}\python\pythonw.exe"; Parameters: "-m reportes_sigad panel"; WorkingDir: "{app}"; Comment: "Panel de Reportes Automáticos SIGAD"

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: "-m reportes_sigad panel"; WorkingDir: "{app}"; Description: "Abrir el panel de Reportes Automáticos SIGAD"; Flags: postinstall nowait skipifsilent
#if Perfil != ""
Filename: "{app}\python\pythonw.exe"; Parameters: "-m reportes_sigad run todos"; WorkingDir: "{app}"; Description: "Descargar y enviar los reportes ahora (tarda unos 10 minutos)"; Flags: nowait postinstall skipifsilent
#endif

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

[Code]
var
  PaginaCorreo: TInputQueryWizardPage;
  PaginaSigad: TInputQueryWizardPage;
  PaginaDest: TInputQueryWizardPage;
  ChkSoporte: TNewCheckBox;

function ModoCliente: Boolean;
begin
#if Perfil != ""
  Result := True;
#else
  Result := False;
#endif
end;

function JsonEsc(S: String): String;
begin
  StringChangeEx(S, '\', '\\', True);
  StringChangeEx(S, '"', '\"', True);
  Result := S;
end;

function CorreoValido(S: String): Boolean;
var
  P: Integer;
begin
  S := Trim(S);
  P := Pos('@', S);
  Result := (P > 1) and (Pos('.', Copy(S, P, Length(S))) > 0) and (Pos(' ', S) = 0);
end;

function TieneCorreo(S: String): Boolean;
begin
  Result := Pos('@', S) > 1;
end;

procedure InitializeWizard;
begin
  PaginaCorreo := CreateInputQueryPage(wpWelcome,
    'Correo emisor',
    'Cuenta desde la cual se enviarán los reportes',
    'Escriba la dirección de correo (una cuenta de Google Workspace) y su "contraseña de aplicación".' + #13#10 + #13#10 +
    'Importante: no es la clave normal del correo. Se crea así:' + #13#10 +
    '1. Entre a myaccount.google.com con esa cuenta.' + #13#10 +
    '2. En Seguridad, active la "Verificación en 2 pasos".' + #13#10 +
    '3. Abra myaccount.google.com/apppasswords, cree una clave llamada "Reportes SIGAD" y cópiela aquí.' + #13#10 + #13#10 +
    'La clave queda guardada solo en este computador, protegida por Windows. No se envía a nadie.');
  PaginaCorreo.Add('Dirección de correo:', False);
  PaginaCorreo.Add('Contraseña de aplicación (16 letras):', True);

  PaginaSigad := CreateInputQueryPage(PaginaCorreo.ID,
    'Acceso a SIGAD',
    'Usuario que usará el sistema para descargar los reportes',
    'Escriba el usuario y la clave de SIGAD que usará el sistema.' + #13#10 + #13#10 +
    'Tenga presente que SIGAD permite una sola sesión por usuario: si usted usa este mismo usuario mientras el sistema descarga los reportes, SIGAD cerrará su sesión. Lo ideal es un usuario exclusivo para este sistema.' + #13#10 + #13#10 +
    'La clave queda guardada solo en este computador, protegida por Windows.');
  PaginaSigad.Add('Usuario de SIGAD:', False);
  PaginaSigad.Add('Clave de SIGAD:', True);

  PaginaDest := CreateInputQueryPage(PaginaSigad.ID,
    'Destinatarios',
    '¿A quién se envía cada reporte?',
    'Escriba una o varias direcciones separadas por coma. Podrá cambiarlas después desde el panel.');
  PaginaDest.Add('Reporte ParaFM - Para:', False);
  PaginaDest.Add('Reporte Operaciones x Estado - Para:', False);
  PaginaDest.Add('Reporte Tracking ETA - Para:', False);
  PaginaDest.Add('Avisos cuando un reporte falla - Para:', False);

  ChkSoporte := TNewCheckBox.Create(PaginaDest);
  ChkSoporte.Parent := PaginaDest.Surface;
  ChkSoporte.Left := 0;
  ChkSoporte.Top := PaginaDest.Edits[3].Top + PaginaDest.Edits[3].Height + ScaleY(14);
  ChkSoporte.Width := PaginaDest.SurfaceWidth;
  ChkSoporte.Caption := 'Enviar también los avisos de falla a Montuschi Consultores (soporte técnico)';
  ChkSoporte.Checked := False;
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := False;
  if ModoCliente then
    Result := (PageID = PaginaCorreo.ID) or (PageID = PaginaSigad.ID) or (PageID = PaginaDest.ID);
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID = PaginaCorreo.ID then
  begin
    if not CorreoValido(PaginaCorreo.Values[0]) then
    begin
      MsgBox('Escriba una dirección de correo válida, por ejemplo reportes@suempresa.cl.', mbError, MB_OK);
      Result := False;
      Exit;
    end;
    if Length(Trim(PaginaCorreo.Values[1])) < 12 then
    begin
      MsgBox('Falta la contraseña de aplicación. Tiene 16 letras y se crea en myaccount.google.com/apppasswords (siga los pasos que aparecen en esta ventana).', mbError, MB_OK);
      Result := False;
      Exit;
    end;
  end;
  if CurPageID = PaginaSigad.ID then
  begin
    if (Length(Trim(PaginaSigad.Values[0])) = 0) or (Length(PaginaSigad.Values[1]) = 0) then
    begin
      MsgBox('Escriba el usuario y la clave de SIGAD.', mbError, MB_OK);
      Result := False;
      Exit;
    end;
  end;
  if CurPageID = PaginaDest.ID then
  begin
    if (not TieneCorreo(PaginaDest.Values[0])) or (not TieneCorreo(PaginaDest.Values[1])) or (not TieneCorreo(PaginaDest.Values[2])) or (not TieneCorreo(PaginaDest.Values[3])) then
    begin
      MsgBox('Escriba al menos una dirección de correo para cada reporte y para los avisos de falla (puede repetir la misma dirección).', mbError, MB_OK);
      Result := False;
      Exit;
    end;
  end;
end;

function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo, MemoTypeInfo, MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
begin
  if ModoCliente then
  begin
    Result := 'Instalación preconfigurada: el correo emisor, el acceso a SIGAD y los destinatarios ya vienen incluidos.' + NewLine + NewLine +
              'Al terminar, los reportes quedarán activados (lunes a viernes a las 06:00 y 14:00).';
    Exit;
  end;
  Result := 'Correo emisor: ' + Trim(PaginaCorreo.Values[0]) + NewLine +
            'Usuario de SIGAD: ' + Trim(PaginaSigad.Values[0]) + NewLine + NewLine +
            'Destinatarios:' + NewLine +
            Space + 'ParaFM: ' + Trim(PaginaDest.Values[0]) + NewLine +
            Space + 'Operaciones x Estado: ' + Trim(PaginaDest.Values[1]) + NewLine +
            Space + 'Tracking ETA: ' + Trim(PaginaDest.Values[2]) + NewLine +
            Space + 'Avisos de falla: ' + Trim(PaginaDest.Values[3]) + NewLine + NewLine +
            'Importante: al terminar, los reportes NO se enviarán solos. Cuando Montuschi Consultores le confirme el traspaso, active la ejecución automática en el panel (pestaña Herramientas).' + NewLine + NewLine +
            'Horarios: lunes a viernes a las 06:00 y 14:00.';
end;

function ArchivoIngreso: String;
begin
  Result := ExpandConstant('{tmp}\ingreso.json');
end;

procedure EscribirIngreso;
var
  J, Soporte: String;
  Lineas: TArrayOfString;
begin
  if ChkSoporte.Checked then
    Soporte := 'true'
  else
    Soporte := 'false';
  J := '{' +
    '"remitente": "' + JsonEsc(Trim(PaginaCorreo.Values[0])) + '", ' +
    '"clave_app": "' + JsonEsc(Trim(PaginaCorreo.Values[1])) + '", ' +
    '"sigad_usuario": "' + JsonEsc(Trim(PaginaSigad.Values[0])) + '", ' +
    '"sigad_clave": "' + JsonEsc(PaginaSigad.Values[1]) + '", ' +
    '"destinatarios": {"parafm": "' + JsonEsc(Trim(PaginaDest.Values[0])) + '", "operaciones": "' + JsonEsc(Trim(PaginaDest.Values[1])) + '", "tracking": "' + JsonEsc(Trim(PaginaDest.Values[2])) + '"}, ' +
    '"avisos": "' + JsonEsc(Trim(PaginaDest.Values[3])) + '", ' +
    '"soporte_activo": ' + Soporte + '}';
  SetArrayLength(Lineas, 1);
  Lineas[0] := J;
  SaveStringsToUTF8File(ArchivoIngreso, Lineas, False);
end;

function EjecutarPython(Parametros: String): Integer;
var
  Codigo: Integer;
begin
  Codigo := -1;
  Exec(ExpandConstant('{app}\python\python.exe'), Parametros, ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, Codigo);
  Result := Codigo;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Codigo: Integer;
  Cmd: String;
begin
  // Al actualizar sobre una instalacion en uso, el panel (pythonw) o una ejecucion en curso mantienen bloqueados
  // python3.dll y otros archivos: Windows no deja reemplazarlos. Se cierran solo los procesos de esta carpeta.
  Cmd := '-NoProfile -ExecutionPolicy Bypass -Command "Get-Process | Where-Object { $_.Path -like ''' + ExpandConstant('{app}') + '\*'' } | Stop-Process -Force"';
  Exec('powershell.exe', Cmd, '', SW_HIDE, ewWaitUntilTerminated, Codigo);
  Sleep(1500);
  Result := '';
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Mensaje: AnsiString;
  ConfigOk: Boolean;
begin
  if CurStep = ssPostInstall then
  begin
    WizardForm.StatusLabel.Caption := 'Guardando la configuración...';
    if ModoCliente then
      FileCopy(ExpandConstant('{tmp}\perfil_cliente.json'), ArchivoIngreso, False)
    else
      EscribirIngreso;
    ConfigOk := EjecutarPython('-m reportes_sigad configurar --archivo "' + ArchivoIngreso + '"') = 0;
    if not ConfigOk then
      MsgBox('No se pudo guardar la configuración. Revise que las direcciones de correo estén bien escritas. Puede completarla después desde el panel (pestañas Cuentas y Destinatarios).', mbError, MB_OK);
    DeleteFile(ArchivoIngreso);
    if ModoCliente then
      DeleteFile(ExpandConstant('{tmp}\perfil_cliente.json'));
    WizardForm.StatusLabel.Caption := 'Probando el correo...';
    if ModoCliente and ConfigOk then
      EjecutarPython('-m reportes_sigad programar')
    else
      EjecutarPython('-m reportes_sigad actualizar-tareas');
    EjecutarPython('-m reportes_sigad probar-correo');
    if LoadStringFromFile(ExpandConstant('{localappdata}\ReportesSIGAD\estado\ultima_prueba.txt'), Mensaje) then
      MsgBox('Prueba del correo: ' + Mensaje, mbInformation, MB_OK);
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Codigo: Integer;
  Cmd: String;
begin
  if CurUninstallStep = usUninstall then
  begin
    // 1) Cerrar el panel o cualquier ejecucion en curso: en Windows un archivo abierto no se puede borrar.
    Cmd := '-NoProfile -ExecutionPolicy Bypass -Command "Get-Process | Where-Object { $_.Path -like ''' + ExpandConstant('{app}') + '\python\*'' } | Stop-Process -Force"';
    Exec('powershell.exe', Cmd, '', SW_HIDE, ewWaitUntilTerminated, Codigo);
    Sleep(1500);
    // 2) Quitar las tareas programadas.
    Exec(ExpandConstant('{app}\python\python.exe'), '-m reportes_sigad programar --quitar', ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, Codigo);
    // 3) Preguntar (una sola vez) si tambien se eliminan la configuracion y las claves.
    if not UninstallSilent then
    begin
      if MsgBox('¿Desea eliminar también la configuración y las claves guardadas en este computador?' + #13#10 + '(Elija "No" si piensa volver a instalar el programa.)', mbConfirmation, MB_YESNO) = IDYES then
        Exec(ExpandConstant('{app}\python\python.exe'), '-m reportes_sigad olvidar', ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, Codigo);
    end;
  end;
end;
