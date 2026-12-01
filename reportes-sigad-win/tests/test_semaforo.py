from datetime import datetime

from reportes_sigad import config, semaforo

CFG = config.validar({})
VIERNES = lambda h, m: datetime(2026, 10, 23, h, m)


def _fila(res, ini="2026-10-23T11:05:00", fin="2026-10-23T11:20:00", intentos=1):
    return {"resultado": res, "inicio": ini, "fin": fin, "intentos": intentos}


def test_verde_si_ya_se_envio_hoy():
    r = semaforo.evaluar(CFG, "parafm", VIERNES(15, 0), [_fila("ok")], None)
    assert r["color"] == "verde" and "11:20" in r["titulo"]


def test_amarillo_si_esta_en_curso():
    r = semaforo.evaluar(CFG, "parafm", VIERNES(15, 0), [_fila("en_curso", ini="2026-10-23T14:40:00", fin=None, intentos=4)], None)
    assert r["color"] == "amarillo" and "Intento 4" in r["detalle"]


def test_rojo_si_hoy_no_llego():
    ok_ayer = {"fin": "2026-10-22T17:20:00"}
    r = semaforo.evaluar(CFG, "parafm", VIERNES(15, 0), [_fila("error")], ok_ayer)
    assert r["color"] == "rojo" and "22-10-2026 17:20" in r["detalle"]


def test_rojo_si_un_en_curso_quedo_colgado():
    r = semaforo.evaluar(CFG, "parafm", VIERNES(15, 0), [_fila("en_curso", ini="2026-10-23T06:05:00", fin=None)], None)
    assert r["color"] == "rojo"


def test_rojo_si_nunca_se_ejecuto_hoy():
    r = semaforo.evaluar(CFG, "parafm", VIERNES(15, 0), [], None)
    assert r["color"] == "rojo" and "encendido" in r["detalle"]


def test_gris_antes_del_primer_horario_y_en_fin_de_semana():
    assert semaforo.evaluar(CFG, "parafm", VIERNES(5, 0), [], None)["color"] == "gris"
    assert semaforo.evaluar(CFG, "parafm", datetime(2026, 10, 24, 12, 0), [], None)["color"] == "gris"


def test_global_y_proxima():
    items = [{"nombre": "A", "color": "verde"}, {"nombre": "B", "color": "rojo"}]
    assert semaforo.resumen_global(items)["color"] == "rojo"
    assert "B" in semaforo.resumen_global(items)["mensaje"]
    assert semaforo.resumen_global([{"nombre": "A", "color": "verde"}])["mensaje"] == "Todo funciona con normalidad."
    assert semaforo.proxima_ejecucion(CFG, VIERNES(10, 0)) == datetime(2026, 10, 23, 14, 0)
    assert semaforo.proxima_ejecucion(CFG, VIERNES(15, 0)) == datetime(2026, 10, 26, 6, 0)
