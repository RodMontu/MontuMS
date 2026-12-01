# Construye un instalador PRECONFIGURADO para un cliente: las credenciales viajan CIFRADAS dentro del .exe y el
# usuario final solo escribe un codigo de instalacion. Los datos se piden por pantalla: las claves no se muestran,
# no quedan en el historial de PowerShell ni en el log de construccion.
#
# Uso (PowerShell, dentro de la carpeta del proyecto):
#   powershell -ExecutionPolicy Bypass -File .\windows\build_cliente.ps1
# Variante sin escribir credenciales: toma los datos de una instalacion existente en ESTE usuario de Windows
# (por ejemplo, la version preconfigurada anterior instalada con su codigo):
#   powershell -ExecutionPolicy Bypass -File .\windows\build_cliente.ps1 -DesdeInstalacion
param([switch]$DesdeInstalacion)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Dist = Join-Path $Root "dist"
if (-not (Test-Path (Join-Path $PSScriptRoot "build_windows.ps1"))) { throw "No encuentro build_windows.ps1 junto a este script." }

function PedirTexto([string]$etiqueta, [string]$porDefecto = "") {
    $t = Read-Host $etiqueta
    if ([string]::IsNullOrWhiteSpace($t)) { return $porDefecto }
    return $t.Trim()
}
function PedirSecreto([string]$etiqueta) {
    $s = Read-Host $etiqueta -AsSecureString
    $b = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($s)
    try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($b) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b) }
}
function ListaCorreosValida([string]$lista) {
    $items = @($lista -split "[,;]" | ForEach-Object { $_.Trim() } | Where-Object { $_ })
    if ($items.Count -eq 0) { return $false }
    foreach ($i in $items) { if ($i -notmatch '^[^@\s]+@[^@\s]+\.[^@\s]+$') { return $false } }
    return $true
}
function ContieneTexto([string]$ruta, [string]$texto) {
    # Busca el texto (como UTF-8 y como UTF-16) dentro de un archivo grande, por bloques.
    $latin = [Text.Encoding]::GetEncoding(28591)
    $agujas = @($latin.GetString([Text.Encoding]::UTF8.GetBytes($texto)), $latin.GetString([Text.Encoding]::Unicode.GetBytes($texto)))
    $largo = ($agujas | Measure-Object -Property Length -Maximum).Maximum
    $tam = 8MB
    $buf = New-Object byte[] $tam
    $fs = [IO.File]::OpenRead($ruta)
    try {
        $cola = ""
        while (($n = $fs.Read($buf, 0, $tam)) -gt 0) {
            $bloque = $cola + $latin.GetString($buf, 0, $n)
            foreach ($a in $agujas) {
                if ($bloque.IndexOf($a, [StringComparison]::Ordinal) -ge 0) { return $true }
            }
            if ($bloque.Length -gt $largo) { $cola = $bloque.Substring($bloque.Length - $largo) } else { $cola = $bloque }
        }
        return $false
    }
    finally { $fs.Close() }
}

function PedirCodigo {
    $c1 = PedirSecreto "Codigo de instalacion (8 a 16 letras o numeros; lo escribira el usuario final)"
    $c2 = PedirSecreto "Repita el codigo de instalacion"
    if ($c1 -ne $c2) { throw "Los dos codigos de instalacion no coinciden. Vuelva a ejecutar el script." }
    if ($c1 -notmatch '^[A-Za-z0-9]{8,16}$') { throw "El codigo de instalacion debe tener entre 8 y 16 letras o numeros (sin simbolos ni espacios)." }
    return $c1
}

if ($DesdeInstalacion) {
    Write-Host ""
    Write-Host "=== Instalador preconfigurado: datos tomados de la instalacion existente ===" -ForegroundColor Cyan
    Write-Host "No se muestra ninguna clave. Solo se le pedira el codigo de instalacion."
    $py = Join-Path $env:LOCALAPPDATA "Programs\Reportes Automaticos SIGAD\python\python.exe"
    if (-not (Test-Path $py)) { throw "No hay una instalacion de Reportes Automaticos SIGAD en este usuario de Windows. Instale primero la version preconfigurada anterior." }
    $tmpPerfil = Join-Path ([IO.Path]::GetTempPath()) ("perfil_origen_" + [guid]::NewGuid().ToString("N") + ".json")
    $tmpPy = Join-Path ([IO.Path]::GetTempPath()) ("leer_" + [guid]::NewGuid().ToString("N") + ".py")
    $codigoPy = @'
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.executable).resolve().parent.parent))
from reportes_sigad import config, secretos
cfg = config.cargar()
perfil = {
    "remitente": cfg["correo"]["remitente"],
    "clave_app": secretos.obtener("correo_clave_app") or "",
    "sigad_usuario": cfg["sigad"]["usuario"],
    "sigad_clave": secretos.obtener("sigad_clave") or "",
    "destinatarios": {r: cfg["reportes"][r]["para"] for r in cfg["reportes"]},
    "avisos": cfg["avisos_falla"]["para"],
    "soporte_activo": bool(cfg["avisos_falla"]["soporte_activo"]),
}
with open(sys.argv[1], "w", encoding="utf-8") as f:
    json.dump(perfil, f, ensure_ascii=False)
'@
    try {
        [IO.File]::WriteAllText($tmpPy, $codigoPy, (New-Object Text.UTF8Encoding($false)))
        & $py $tmpPy $tmpPerfil
        if ($LASTEXITCODE -ne 0 -or -not (Test-Path $tmpPerfil)) { throw "No se pudieron leer los datos de la instalacion existente." }
        $origen = Get-Content $tmpPerfil -Raw -Encoding UTF8 | ConvertFrom-Json
    }
    finally {
        Remove-Item $tmpPy -Force -ErrorAction SilentlyContinue
        if (Test-Path $tmpPerfil) {
            $n = (Get-Item $tmpPerfil).Length
            [IO.File]::WriteAllBytes($tmpPerfil, (New-Object byte[] $n))
            Remove-Item $tmpPerfil -Force
        }
    }
    $remitente = [string]$origen.remitente
    $claveApp = ([string]$origen.clave_app) -replace "\s", ""
    $sigadUsuario = [string]$origen.sigad_usuario
    $sigadClave = [string]$origen.sigad_clave
    $errores = @()
    if (-not $remitente) { $errores += "La instalacion no tiene correo emisor configurado." }
    if ($claveApp.Length -ne 16) { $errores += "La instalacion no tiene una contrasena de aplicacion valida." }
    if (-not $sigadUsuario) { $errores += "La instalacion no tiene usuario de SIGAD." }
    if (-not $sigadClave) { $errores += "La instalacion no tiene clave de SIGAD." }
    if ($errores.Count -gt 0) {
        foreach ($e in $errores) { Write-Host ("- " + $e) -ForegroundColor Red }
        throw "La instalacion existente esta incompleta: no se puede construir desde ella."
    }
    Write-Host ""
    Write-Host ("Correo emisor:            " + $remitente)
    Write-Host ("Destinatarios ParaFM:     " + (@($origen.destinatarios.parafm) -join ", "))
    Write-Host ("Destinatarios Operaciones:" + " " + (@($origen.destinatarios.operaciones) -join ", "))
    Write-Host ("Destinatarios Tracking:   " + (@($origen.destinatarios.tracking) -join ", "))
    Write-Host ("Avisos de falla:          " + (@($origen.avisos) -join ", "))
    Write-Host  "Usuario y claves:         leidos (no se muestran)"
    Write-Host ""
    $codigo = PedirCodigo
    $perfil = [ordered]@{
        remitente      = $remitente
        clave_app      = $claveApp
        sigad_usuario  = $sigadUsuario
        sigad_clave    = $sigadClave
        destinatarios  = $origen.destinatarios
        avisos         = @($origen.avisos)
        soporte_activo = [bool]$origen.soporte_activo
    }
}
else {
Write-Host ""
Write-Host "=== Instalador preconfigurado: datos del cliente ===" -ForegroundColor Cyan
Write-Host "Las claves no se muestran al escribirlas. Nada de esto se guarda en el historial."
Write-Host ""
$remitente = PedirTexto "Correo emisor (ej. gpizarro@agenciapizarro.com)"
$claveApp = (PedirSecreto "Contrasena de aplicacion de Google (16 letras)") -replace "\s", ""
$sigadUsuario = PedirTexto "Usuario de SIGAD"
$sigadClave = PedirSecreto "Clave de SIGAD"
$para = PedirTexto "Destinatario(s) de los 3 reportes (Enter = el mismo correo emisor)" $remitente
$avisos = PedirTexto "Destinatario(s) de avisos de falla (Enter = el mismo correo emisor)" $remitente
$codigo = PedirSecreto "Codigo de instalacion (8 a 16 letras o numeros; lo escribira el usuario final)"
$codigo2 = PedirSecreto "Repita el codigo de instalacion"

$errores = @()
if (-not (ListaCorreosValida $remitente)) { $errores += "El correo emisor no parece valido." }
if ($claveApp.Length -ne 16) { $errores += ("La contrasena de aplicacion debe tener 16 letras (tiene " + $claveApp.Length + ").") }
if (-not $sigadUsuario) { $errores += "Falta el usuario de SIGAD." }
if (-not $sigadClave) { $errores += "Falta la clave de SIGAD." }
if (-not (ListaCorreosValida $para)) { $errores += "El destinatario de los reportes no parece valido." }
if (-not (ListaCorreosValida $avisos)) { $errores += "El destinatario de avisos no parece valido." }
if ($codigo -ne $codigo2) { $errores += "Los dos codigos de instalacion no coinciden." }
if ($codigo -notmatch '^[A-Za-z0-9]{8,16}$') { $errores += "El codigo de instalacion debe tener entre 8 y 16 letras o numeros (sin simbolos ni espacios)." }
if ($errores.Count -gt 0) {
    foreach ($e in $errores) { Write-Host ("- " + $e) -ForegroundColor Red }
    throw "Corrija los datos y vuelva a ejecutar el script."
}

$perfil = [ordered]@{
    remitente      = $remitente
    clave_app      = $claveApp
    sigad_usuario  = $sigadUsuario
    sigad_clave    = $sigadClave
    destinatarios  = [ordered]@{ parafm = $para; operaciones = $para; tracking = $para }
    avisos         = $avisos
    soporte_activo = $false
}
}

$ruta = Join-Path ([IO.Path]::GetTempPath()) ("perfil_" + [guid]::NewGuid().ToString("N") + ".json")
$inicio = Get-Date
try {
    [IO.File]::WriteAllText($ruta, ($perfil | ConvertTo-Json -Depth 5), (New-Object Text.UTF8Encoding($false)))
    $env:PERFIL_CLIENTE = $ruta
    $env:CLAVE_INSTALADOR = $codigo
    Write-Host ""
    Write-Host "Construyendo (tarda entre 15 y 25 minutos)..." -ForegroundColor Cyan
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "build_windows.ps1") -Reutilizar
    if ($LASTEXITCODE -ne 0) { throw ("La construccion fallo (codigo " + $LASTEXITCODE + "). Revise build\build.log.") }
}
finally {
    Remove-Item Env:PERFIL_CLIENTE -ErrorAction SilentlyContinue
    Remove-Item Env:CLAVE_INSTALADOR -ErrorAction SilentlyContinue
    if (Test-Path $ruta) {
        $n = (Get-Item $ruta).Length
        [IO.File]::WriteAllBytes($ruta, (New-Object byte[] $n))
        Remove-Item $ruta -Force
    }
}

$exe = Get-ChildItem $Dist -Filter "ReportesAutomaticosSIGAD-Setup-*-preconfigurado.exe" -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $exe) { throw "No se genero el instalador preconfigurado en dist (revise build\build.log)." }
if ($exe.LastWriteTime -lt $inicio) { throw "El instalador preconfigurado de dist es anterior a esta ejecucion: la construccion no lo regenero." }

Write-Host "Verificando que las credenciales NO esten en claro dentro del instalador..." -ForegroundColor Cyan
$aVerificar = @($claveApp, $sigadClave, $sigadUsuario) | Where-Object { $_.Length -ge 6 }
foreach ($s in $aVerificar) {
    if (ContieneTexto $exe.FullName $s) {
        Remove-Item $exe.FullName -Force
        throw "ALERTA: el instalador contenia una credencial en claro. Se borro. No lo use y avise a Mi TI."
    }
}
Write-Host ""
Write-Host ("LISTO: " + $exe.FullName + "  (" + [math]::Round($exe.Length / 1MB, 1) + " MB)") -ForegroundColor Green
Write-Host "Las credenciales van cifradas. Entregue el codigo de instalacion por telefono o WhatsApp, NUNCA junto al archivo."
