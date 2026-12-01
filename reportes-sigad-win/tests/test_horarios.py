from datetime import datetime

import pytest

from reportes_sigad import cli, config, runner

LUNES = (2026, 10, 26)
SABADO = (2026, 10, 24)


def _cfg():
    return config.cargar()


def _a(dia, hh, mm):
    return datetime(dia[0], dia[1], dia[2], hh, mm)


@pytest.mark.parametrize("horario,ahora,corre", [
    ("06:00", _a(LUNES, 6, 5), True),       # a tiempo
    ("06:00", _a(LUNES, 6, 20), True),      # justo en la tolerancia (20 min)
    ("06:00", _a(LUNES, 10, 0), True),      # encendio a las 10:00: el vencido mas reciente es el de las 06:00
    ("14:00", _a(LUNES, 10, 0), False),     # aun no llega (disparo de otro dia)
    ("06:00", _a(LUNES, 15, 0), False),     # superado por el de las 14:00
    ("14:00", _a(LUNES, 15, 0), True),      # recuperacion del de las 14:00
    ("14:00", _a(LUNES, 18, 50), True),     # recuperacion tardia dentro de la ventana
    ("14:00", _a(LUNES, 19, 30), False),    # fuera de la ventana (despues de las 19:00)
    ("06:00", _a(SABADO, 6, 0), False),     # sabado: no es dia de ejecucion
    ("14:00", _a(SABADO, 10, 0), False),    # disparo perdido del viernes, ejecutado el sabado
    (None, _a(LUNES, 10, 0), True),         # sin horario (ejecucion manual): siempre
])
def test_decidir_horario(home, horario, ahora, corre):
    assert runner.decidir_horario(horario, ahora, _cfg())[0] is corre


def test_al_encender_con_las_dos_tareas_vencidas_corre_exactamente_una(home):
    ahora = _a(LUNES, 16, 0)
    corren = [h for h in _cfg()["horarios"] if runner.decidir_horario(h, ahora, _cfg())[0]]
    assert corren == ["14:00"]


def test_ejecutar_programado_solo_ejecuta_cuando_corresponde(home, monkeypatch):
    llamadas = []
    monkeypatch.setattr(runner, "ejecutar_todos", lambda origen="programada": llamadas.append(origen) or 0)
    assert runner.ejecutar_programado("06:00", _a(LUNES, 15, 0)) == 0
    assert llamadas == []
    assert runner.ejecutar_programado("14:00", _a(LUNES, 15, 0)) == 0
    assert llamadas == ["programada"]


def test_run_todos_con_horario_pasa_por_la_decision(home, monkeypatch):
    vistos = []
    monkeypatch.setattr(runner, "ejecutar_programado", lambda h, ahora=None: vistos.append(h) or 0)
    assert cli.main(["run", "todos", "--horario", "06:00"]) == 0
    assert vistos == ["06:00"]
