# Construye el instalador de Reportes Automáticos SIGAD. Ejecutar en Windows (la VM de pruebas):
#   powershell -ExecutionPolicy Bypass -File .\windows\build_windows.ps1
# Deja un registro completo en build\build.log (pegarlo si algo falla).
param(
    [string]$Version = "",
    [string]$PythonVersion = "3.12.8",
    [string]$Navegadores = "firefox,chromium",
    [switch]$Reutilizar
)
$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$Root = Split-Path -Parent $PSScriptRoot
if (-not $Version) {
    # La version sale del propio codigo: una sola fuente de verdad (reportes_sigad/__init__.py).
    $linea = Select-String -Path (Join-Path $Root "reportes_sigad\__init__.py") -Pattern '__version__\s*=\s*"([^"]+)"' | Select-Object -First 1
    if (-not $linea) { throw "No se pudo leer __version__ de reportes_sigad\__init__.py" }
    $Version = $linea.Matches[0].Groups[1].Value
}
$Work = Join-Path $Root "build"
$Stage = Join-Path $Work "stage"
$Dist = Join-Path $Root "dist"
New-Item -ItemType Directory -Force -Path $Work, $Dist | Out-Null
Start-Transcript -Path (Join-Path $Work "build.log") -Force | Out-Null

function Paso($t) { Write-Host ""; Write-Host "=== $t ===" -ForegroundColor Cyan }
function Verificar($cod, $msg) { if ($cod -ne 0) { throw "$msg (código $cod)" } }
function Descargar($url, $dest) {
    if (-not (Test-Path $dest)) { Write-Host "Descargando $url"; Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $dest }
}
function BuscarIscc {
    @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
}

try {
    $pyDir = Join-Path $Stage "python"
    $py = Join-Path $pyDir "python.exe"
    $reutilizar = $Reutilizar -and (Test-Path $py) -and (Test-Path (Join-Path $Stage "browsers"))
    Paso "1/7 Preparando carpetas"
    if ($reutilizar) {
        Write-Host "Se reutilizan Python, dependencias y navegadores ya instalados (pasos 2, 3 y 5 omitidos)."
    }
    else {
        if (Test-Path $Stage) { Remove-Item -Recurse -Force $Stage }
        New-Item -ItemType Directory -Force -Path $Stage | Out-Null
    }

    if (-not $reutilizar) {
    Paso "2/7 Instalando Python $PythonVersion (solo para empaquetar)"
    $pyInst = Join-Path $Work "python-$PythonVersion-amd64.exe"
    Descargar "https://www.python.org/ftp/python/$PythonVersion/python-$PythonVersion-amd64.exe" $pyInst
    $pyDir = Join-Path $Stage "python"
    $args = @("/quiet", "InstallAllUsers=0", "TargetDir=`"$pyDir`"", "Include_launcher=0", "Include_test=0", "Include_doc=0", "Include_tcltk=0", "Include_pip=1", "Shortcuts=0", "AssociateFiles=0", "PrependPath=0")
    $p = Start-Process -FilePath $pyInst -ArgumentList $args -Wait -PassThru
    Verificar $p.ExitCode "La instalación de Python falló"
    $py = Join-Path $pyDir "python.exe"
    if (-not (Test-Path $py)) { throw "No se encontró Python en $pyDir. Si ya hay un Python $PythonVersion instalado en este equipo, desinstálelo (Configuración > Aplicaciones) y repita." }
    & $py --version

    Paso "3/7 Instalando las dependencias"
    & $py -m pip install --no-warn-script-location --disable-pip-version-check -r (Join-Path $Root "requirements.txt")
    Verificar $LASTEXITCODE "pip no pudo instalar las dependencias"
    }

    Paso "4/7 Copiando el programa"
    $sp = Join-Path $pyDir "Lib\site-packages\reportes_sigad"
    if (Test-Path $sp) { Remove-Item -Recurse -Force $sp }
    Copy-Item -Recurse -Force (Join-Path $Root "reportes_sigad") $sp
    Get-ChildItem $sp -Recurse -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force

    Paso "5/7 Navegadores ($Navegadores)"
    $env:PLAYWRIGHT_BROWSERS_PATH = Join-Path $Stage "browsers"
    foreach ($b in $Navegadores.Split(",")) {
        & $py -m playwright install $b.Trim()
        Verificar $LASTEXITCODE "No se pudo descargar el navegador $b"
    }

    Paso "6/7 Pruebas automáticas y prueba de humo (esto verifica el candado y el almacén de claves de Windows)"
    & $py -m pip install --no-warn-script-location --disable-pip-version-check --target (Join-Path $Work "devlibs") -r (Join-Path $Root "requirements-dev.txt")
    Verificar $LASTEXITCODE "No se pudieron instalar las dependencias de prueba"
    Push-Location $Root
    $env:PYTHONPATH = (Join-Path $Work "devlibs") + ";" + $Root
    & $py -m pytest -q -p no:cacheprovider -W ignore
    $codPytest = $LASTEXITCODE
    $env:PYTHONPATH = ""
    Pop-Location
    Verificar $codPytest "Fallaron pruebas automáticas (revise el detalle arriba)"
    & $py (Join-Path $Root "windows\humo.py")
    Verificar $LASTEXITCODE "Falló la prueba de humo"

    Paso "7/7 Creando el instalador"
    $iscc = BuscarIscc
    if (-not $iscc) {
        Write-Host "Instalando Inno Setup (herramienta para crear instaladores)..."
        # Opcion 1: winget (viene con Windows 11)
        if (Get-Command winget -ErrorAction SilentlyContinue) {
            Write-Host "Intentando con winget..."
            & winget install --id JRSoftware.InnoSetup -e -s winget --silent --accept-package-agreements --accept-source-agreements
            $iscc = BuscarIscc
        }
        # Opcion 2: descarga directa del servidor oficial, validando que sea un ejecutable de verdad
        if (-not $iscc) {
            foreach ($v in @("6.7.3", "6.5.4", "6.4.3")) {
                $isInst = Join-Path $Work "innosetup-$v.exe"
                try {
                    if (Test-Path $isInst) { Remove-Item -Force $isInst }
                    Invoke-WebRequest -UseBasicParsing -Uri "https://files.jrsoftware.org/is/6/innosetup-$v.exe" -OutFile $isInst
                    $bytes = [System.IO.File]::ReadAllBytes($isInst)
                    if ($bytes.Length -gt 1MB -and $bytes[0] -eq 0x4D -and $bytes[1] -eq 0x5A) {
                        Write-Host ("Descargado Inno Setup " + $v + " (" + [math]::Round($bytes.Length / 1MB, 1) + " MB)")
                        $p = Start-Process -FilePath $isInst -ArgumentList @("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/SP-", "/CURRENTUSER") -Wait -PassThru
                        if ($p.ExitCode -eq 0) { $iscc = BuscarIscc; if ($iscc) { break } }
                    }
                    else { Write-Host ("El archivo descargado de la versión " + $v + " no es un instalador válido.") }
                }
                catch { Write-Host ("No se pudo con la versión " + $v + ": " + $_) }
            }
        }
        if (-not $iscc) { throw "No se pudo instalar Inno Setup automáticamente. Instálelo a mano desde https://jrsoftware.org/isdl.php (opciones por defecto) y repita el comando con -Reutilizar." }
    }
    & $iscc "/DAppVersion=$Version" "/DStageDir=$Stage" "/O$Dist" (Join-Path $Root "windows\instalador.iss")
    Verificar $LASTEXITCODE "Inno Setup no pudo crear el instalador"

    $exe = Get-ChildItem $Dist -Filter "ReportesAutomaticosSIGAD-Setup-*.exe" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    Write-Host ""
    Write-Host ("LISTO: " + $exe.FullName + "  (" + [math]::Round($exe.Length / 1MB, 1) + " MB)") -ForegroundColor Green
}
catch {
    Write-Host ""
    Write-Host ("ERROR: " + $_) -ForegroundColor Red
    Write-Host "Registro completo en: $Work\build.log"
    Stop-Transcript | Out-Null
    exit 1
}
Stop-Transcript | Out-Null
