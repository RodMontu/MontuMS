"""Tareas programadas de Windows (Programador de tareas): crear, quitar y consultar.

Las tareas se crean desde una definicion XML porque `schtasks /Create` con banderas no permite dos ajustes
necesarios en notebooks: ejecutar tambien con bateria y recuperar un horario perdido si el equipo estaba apagado."""
import os
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

from . import config as cfgmod

DIAS_XML = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
CARPETA_TAREAS = "Reportes Automaticos SIGAD"

_PLANTILLA = """<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>Reportes Automáticos SIGAD (Montuschi Consultores SpA)</Description>
  </RegistrationInfo>
  <Triggers>
    <CalendarTrigger>
      <StartBoundary>{inicio}T{hora}:00</StartBoundary>
      <Enabled>true</Enabled>
      <ScheduleByWeek>
        <DaysOfWeek>{dias}</DaysOfWeek>
        <WeeksInterval>1</WeeksInterval>
      </ScheduleByWeek>
    </CalendarTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      {usuario}
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>{recuperar}</StartWhenAvailable>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>true</Enabled>
    <Hidden>false</Hidden>
    <RunOnlyIfIdle>false</RunOnlyIfIdle>
    <WakeToRun>false</WakeToRun>
    <ExecutionTimeLimit>PT2H</ExecutionTimeLimit>
    <Priority>7</Priority>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>{comando}</Command>
      <Arguments>{argumentos}</Arguments>
    </Exec>
  </Actions>
</Task>
"""


def _schtasks(*argumentos):
    # CREATE_NO_WINDOW (0x08000000): el panel corre con pythonw (sin consola) y, sin esta bandera, cada consulta
    # abriria y cerraria una ventana de consola visible.
    banderas = 0x08000000 if sys.platform == "win32" else 0
    return subprocess.run(["schtasks"] + list(argumentos), capture_output=True, text=True, creationflags=banderas)


def _existentes():
    consulta = _schtasks("/Query", "/FO", "CSV", "/NH")
    nombres = []
    for linea in consulta.stdout.splitlines():
        nombre = linea.split(",")[0].strip().strip(chr(34))
        if nombre.startswith("\\" + CARPETA_TAREAS + "\\"):
            nombres.append(nombre)
    return nombres


def cantidad():
    """Cantidad de tareas del programa; None si no aplica (no es Windows)."""
    if sys.platform != "win32":
        return None
    return len(_existentes())


def xml_tarea(ejecutable, argumentos, hora, dias, recuperar, usuario=None):
    """Definicion XML de una tarea semanal. `recuperar`: si el equipo estaba apagado a esa hora, ejecutarla al encender."""
    return _PLANTILLA.format(
        inicio=date.today().isoformat(),
        hora=hora,
        dias="".join("<%s/>" % DIAS_XML[d] for d in dias),
        usuario=("<UserId>%s</UserId>" % escape(usuario)) if usuario else "",
        recuperar="true" if recuperar else "false",
        comando=escape(ejecutable),
        argumentos=escape(argumentos),
    )


def _crear(nombre, xml):
    fd, ruta = tempfile.mkstemp(suffix=".xml")
    os.close(fd)
    try:
        Path(ruta).write_text(xml, encoding="utf-16")
        return _schtasks("/Create", "/F", "/TN", CARPETA_TAREAS + "\\" + nombre, "/XML", ruta)
    finally:
        try:
            os.unlink(ruta)
        except OSError:
            pass


def programar(quitar=False):
    """Crea (o elimina) las tareas programadas. Devuelve (codigo, mensaje)."""
    if sys.platform != "win32":
        return 2, "La programación automática de tareas está disponible solo en Windows en esta versión."
    cfg = cfgmod.cargar()
    for nombre in _existentes():
        _schtasks("/Delete", "/TN", nombre, "/F")
    if quitar:
        return 0, "Ejecución automática desactivada: se eliminaron las tareas programadas."
    exe = Path(sys.executable)
    pythonw = exe.with_name("pythonw.exe")
    ejecutable = str(pythonw if pythonw.exists() else exe)
    dominio, usuario_so = os.environ.get("USERDOMAIN"), os.environ.get("USERNAME")
    usuario = (dominio + "\\" + usuario_so) if dominio and usuario_so else None
    tareas = [(h.replace(":", "-"), h, "run todos --horario " + h, True) for h in cfg["horarios"]]
    if cfg["resumen_diario"]["activo"]:
        h = cfg["resumen_diario"]["hora"]
        tareas.append(("Resumen " + h.replace(":", "-"), h, "resumen", False))
    codigo, errores = 0, []
    for nombre, hora, comando, recuperar in tareas:
        xml = xml_tarea(ejecutable, "-m reportes_sigad " + comando, hora, cfg["dias"], recuperar, usuario)
        r = _crear(nombre, xml)
        if r.returncode != 0:
            codigo = 1
            errores.append("No se pudo crear la tarea de las %s: %s" % (hora, (r.stderr or r.stdout).strip()))
    if codigo:
        return codigo, " ".join(errores)
    return 0, "Ejecución automática activada: " + ", ".join(h for _, h, _, _ in tareas) + " (lunes a viernes)."


def actualizar():
    """Si la ejecucion automatica esta activa, vuelve a crear las tareas (por ejemplo tras actualizar el programa)."""
    n = cantidad()
    if n is None:
        return 0, "No aplica: la programación de tareas solo existe en Windows."
    if n == 0:
        return 0, "La ejecución automática está desactivada: no hay tareas que actualizar."
    return programar()
