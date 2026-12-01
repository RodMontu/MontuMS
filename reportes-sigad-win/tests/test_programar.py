import xml.etree.ElementTree as ET
from pathlib import Path

from reportes_sigad import cli, config, tareas

NS = {"t": "http://schemas.microsoft.com/windows/2004/02/mit/task"}
_SCHTASKS_REAL = tareas._schtasks  # la fixture autouse de conftest reemplaza tareas._schtasks en cada prueba


class _R:
    returncode = 0
    stdout = ""
    stderr = ""


def _falso(llamadas, consulta="", xmls=None):
    class Q(_R):
        stdout = consulta

    def f(*a):
        llamadas.append(a)
        if a[0] == "/Create" and xmls is not None:
            xmls[a[a.index("/TN") + 1]] = Path(a[a.index("/XML") + 1]).read_bytes()
        return Q() if a[0] == "/Query" else _R()

    return f


def _raiz(contenido):
    return ET.fromstring(contenido)


def _txt(raiz, ruta):
    return raiz.find(ruta, NS).text


def test_programar_fuera_de_windows_avisa_y_no_hace_nada(home, capsys, monkeypatch):
    llamadas = []
    monkeypatch.setattr(tareas, "_schtasks", _falso(llamadas))
    monkeypatch.setattr(tareas.sys, "platform", "linux")
    assert cli.main(["programar"]) == 2
    assert "Windows" in capsys.readouterr().out
    assert llamadas == []
    assert tareas.cantidad() is None


def test_programar_crea_una_tarea_por_horario_con_xml(home, monkeypatch):
    llamadas, xmls = [], {}
    monkeypatch.setattr(tareas, "_schtasks", _falso(llamadas, xmls=xmls))
    monkeypatch.setattr(tareas.sys, "platform", "win32")
    assert cli.main(["programar"]) == 0
    creadas = [a for a in llamadas if a[0] == "/Create"]
    assert len(creadas) == 2
    assert all("/F" in a for a in creadas)
    assert [a[a.index("/TN") + 1] for a in creadas] == ["Reportes Automaticos SIGAD\\" + h for h in ("06-00", "14-00")]
    r = _raiz(xmls["Reportes Automaticos SIGAD\\06-00"])
    assert _txt(r, "t:Triggers/t:CalendarTrigger/t:StartBoundary").endswith("T06:00:00")
    dias = [e.tag.split("}")[1] for e in r.find("t:Triggers/t:CalendarTrigger/t:ScheduleByWeek/t:DaysOfWeek", NS)]
    assert dias == ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    assert _txt(r, "t:Settings/t:DisallowStartIfOnBatteries") == "false"
    assert _txt(r, "t:Settings/t:StopIfGoingOnBatteries") == "false"
    assert _txt(r, "t:Settings/t:StartWhenAvailable") == "true"
    assert _txt(r, "t:Settings/t:MultipleInstancesPolicy") == "IgnoreNew"
    assert _txt(r, "t:Principals/t:Principal/t:LogonType") == "InteractiveToken"
    assert _txt(r, "t:Actions/t:Exec/t:Arguments") == "-m reportes_sigad run todos --horario 06:00"
    assert "python" in _txt(r, "t:Actions/t:Exec/t:Command").lower()


def test_con_resumen_diario_activo_se_agrega_una_tarea_sin_recuperacion(home, monkeypatch):
    cfg = config.cargar()
    cfg["resumen_diario"]["activo"] = True
    config.guardar(cfg)
    llamadas, xmls = [], {}
    monkeypatch.setattr(tareas, "_schtasks", _falso(llamadas, xmls=xmls))
    monkeypatch.setattr(tareas.sys, "platform", "win32")
    assert cli.main(["programar"]) == 0
    assert len([a for a in llamadas if a[0] == "/Create"]) == 3
    r = _raiz(xmls["Reportes Automaticos SIGAD\\Resumen 18-30"])
    assert _txt(r, "t:Triggers/t:CalendarTrigger/t:StartBoundary").endswith("T18:30:00")
    assert _txt(r, "t:Actions/t:Exec/t:Arguments") == "-m reportes_sigad resumen"
    assert _txt(r, "t:Settings/t:StartWhenAvailable") == "false"
    assert _txt(r, "t:Settings/t:DisallowStartIfOnBatteries") == "false"


def test_el_xml_escapa_rutas_y_lleva_el_usuario(home):
    xml = tareas.xml_tarea("C:\\Mis & Cosas\\pythonw.exe", "-m reportes_sigad run todos --horario 06:05", "06:05", [0, 4], True, "PC\\ana")
    r = _raiz(xml.encode("utf-16"))
    assert _txt(r, "t:Actions/t:Exec/t:Command") == "C:\\Mis & Cosas\\pythonw.exe"
    assert _txt(r, "t:Principals/t:Principal/t:UserId") == "PC\\ana"
    dias = [e.tag.split("}")[1] for e in r.find("t:Triggers/t:CalendarTrigger/t:ScheduleByWeek/t:DaysOfWeek", NS)]
    assert dias == ["Monday", "Friday"]


def test_quitar_borra_solo_las_tareas_del_programa(home, monkeypatch):
    llamadas = []
    consulta = "\"\\Reportes Automaticos SIGAD\\06-05\",N/A,Listo\n\"\\Otra tarea\",N/A,Listo\n"
    monkeypatch.setattr(tareas, "_schtasks", _falso(llamadas, consulta))
    monkeypatch.setattr(tareas.sys, "platform", "win32")
    assert cli.main(["programar", "--quitar"]) == 0
    borradas = [a for a in llamadas if a[0] == "/Delete"]
    assert len(borradas) == 1
    assert borradas[0][borradas[0].index("/TN") + 1] == "\\Reportes Automaticos SIGAD\\06-05"
    assert not [a for a in llamadas if a[0] == "/Create"]


def test_cantidad_cuenta_las_tareas_del_programa(home, monkeypatch):
    consulta = "\"\\Reportes Automaticos SIGAD\\06-05\",N/A,Listo\n\"\\Reportes Automaticos SIGAD\\11-05\",N/A,Listo\n\"\\Otra\",N/A,Listo\n"
    monkeypatch.setattr(tareas, "_schtasks", _falso([], consulta))
    monkeypatch.setattr(tareas.sys, "platform", "win32")
    assert tareas.cantidad() == 2


def test_actualizar_tareas_solo_actua_si_la_ejecucion_automatica_estaba_activa(home, monkeypatch, capsys):
    monkeypatch.setattr(tareas.sys, "platform", "linux")
    assert cli.main(["actualizar-tareas"]) == 0
    assert "No aplica" in capsys.readouterr().out
    monkeypatch.setattr(tareas.sys, "platform", "win32")
    llamadas = []
    monkeypatch.setattr(tareas, "_schtasks", _falso(llamadas))  # sin tareas existentes
    assert cli.main(["actualizar-tareas"]) == 0
    assert "desactivada" in capsys.readouterr().out
    assert not [a for a in llamadas if a[0] == "/Create"]
    llamadas.clear()
    consulta = "\"\\Reportes Automaticos SIGAD\\06-05\",N/A,Listo\n"
    monkeypatch.setattr(tareas, "_schtasks", _falso(llamadas, consulta))
    assert cli.main(["actualizar-tareas"]) == 0
    # actualizacion desde una version con 5 horarios: se borra la tarea antigua y se crean las 2 nuevas
    assert [a[a.index("/TN") + 1] for a in llamadas if a[0] == "/Delete"] == ["\\Reportes Automaticos SIGAD\\06-05"]
    assert [a[a.index("/TN") + 1] for a in llamadas if a[0] == "/Create"] == ["Reportes Automaticos SIGAD\\06-00", "Reportes Automaticos SIGAD\\14-00"]


def test_schtasks_no_abre_ventanas_de_consola_en_windows(monkeypatch):
    capturado = {}

    class _Fin:
        returncode = 0
        stdout = ""
        stderr = ""

    def falso_run(cmd, **kw):
        capturado.update(kw)
        return _Fin()

    monkeypatch.setattr(tareas.subprocess, "run", falso_run)
    monkeypatch.setattr(tareas.sys, "platform", "win32")
    _SCHTASKS_REAL("/Query")
    assert capturado["creationflags"] == 0x08000000
    monkeypatch.setattr(tareas.sys, "platform", "linux")
    _SCHTASKS_REAL("/Query")
    assert capturado["creationflags"] == 0
