import io
import zipfile

import pytest
from fastapi.testclient import TestClient

from reportes_sigad import panel, secretos

H = {"X-Token": "t0k"}


@pytest.fixture
def cli(home):
    return TestClient(panel.crear_app(token="t0k"), base_url="http://127.0.0.1")


def test_exige_token_y_host_local(home):
    c = TestClient(panel.crear_app(token="t0k"), base_url="http://127.0.0.1")
    assert c.get("/api/config").status_code == 401
    assert c.get("/api/config", headers={"X-Token": "otro"}).status_code == 401
    externo = TestClient(panel.crear_app(token="t0k"), base_url="http://192.168.1.50")
    assert externo.get("/", headers=H).status_code == 403
    assert externo.get("/api/config", headers=H).status_code == 403


def test_pagina_trae_el_token_de_sesion(cli):
    r = cli.get("/")
    assert r.status_code == 200 and "Reportes Automáticos SIGAD" in r.text and "t0k" in r.text and "__TOKEN__" not in r.text


def test_destinatarios_ida_y_vuelta_y_error_claro(cli):
    r = cli.post("/api/destinatarios", headers=H, json={
        "reportes": {"parafm": {"para": "a@x.cl, b@y.com", "cc": ""}, "operaciones": {"para": "a@x.cl", "cc": "c@z.cl"}, "tracking": {"para": "t@x.cl", "cc": ""}},
        "avisos": {"para": "g@x.cl", "soporte_activo": True}})
    assert r.status_code == 200
    c = cli.get("/api/config", headers=H).json()
    assert c["reportes"]["parafm"]["para"] == ["a@x.cl", "b@y.com"]
    assert c["reportes"]["operaciones"]["cc"] == ["c@z.cl"]
    assert c["reportes"]["tracking"]["para"] == ["t@x.cl"]
    assert c["avisos"] == {"para": ["g@x.cl"], "soporte_activo": True}
    malo = cli.post("/api/destinatarios", headers=H, json={"reportes": {"parafm": {"para": "esto-no", "cc": ""}}})
    assert malo.status_code == 400 and "esto-no" in malo.json()["error"]
    assert cli.get("/api/config", headers=H).json()["reportes"]["parafm"]["para"] == ["a@x.cl", "b@y.com"]


def test_las_claves_nunca_vuelven_al_navegador(cli):
    assert cli.post("/api/cuenta/correo", headers=H, json={"remitente": "emisor@example.com", "clave_app": "CLAVE-SECRETA-1"}).status_code == 200
    assert cli.post("/api/cuenta/sigad", headers=H, json={"usuario": "gpk", "clave": "CLAVE-SECRETA-2"}).status_code == 200
    r = cli.get("/api/config", headers=H)
    assert "CLAVE-SECRETA" not in r.text
    c = r.json()
    assert c["correo"] == {"remitente": "emisor@example.com", "clave_configurada": True}
    assert c["sigad"] == {"usuario": "gpk", "clave_configurada": True}
    assert secretos.obtener("sigad_clave") == "CLAVE-SECRETA-2"
    cli.post("/api/cuenta/sigad", headers=H, json={"usuario": "gpk", "clave": ""})
    assert secretos.obtener("sigad_clave") == "CLAVE-SECRETA-2"


def test_estado_tiene_la_forma_esperada(cli):
    d = cli.get("/api/estado", headers=H).json()
    assert [r["reporte"] for r in d["reportes"]] == ["parafm", "tracking", "operaciones"]
    assert d["global"]["color"] in ("verde", "amarillo", "rojo", "gris") and d["global"]["mensaje"]


def test_ejecutar_rechaza_reportes_desconocidos(cli):
    assert cli.post("/api/ejecutar", headers=H, json={"reporte": "x"}).status_code == 400


def test_el_paquete_de_soporte_no_lleva_claves(cli):
    secretos.guardar("sigad_clave", "SECRETO-SOPORTE-9")
    r = cli.get("/api/soporte", headers=H)
    assert r.status_code == 200 and r.headers["content-type"] == "application/zip"
    z = zipfile.ZipFile(io.BytesIO(r.content))
    assert {"config.json", "historial.json", "info.txt"} <= set(z.namelist())
    for n in z.namelist():
        assert b"SECRETO-SOPORTE-9" not in z.read(n)


def test_automatica_fuera_de_windows_no_aplica_y_no_altera_el_estado(cli, monkeypatch):
    monkeypatch.setattr("reportes_sigad.tareas.sys.platform", "linux")
    assert cli.get("/api/automatica", headers=H).json() == {"aplica": False, "activada": False}
    r = cli.post("/api/automatica", headers=H, json={"activar": True}).json()
    assert r["ok"] is False and "Windows" in r["mensaje"]
    assert cli.get("/api/estado", headers=H).json()["automatica"] == {"aplica": False, "activada": False}


def test_con_la_ejecucion_automatica_desactivada_el_estado_lo_dice_en_claro(cli, monkeypatch):
    from reportes_sigad import tareas
    monkeypatch.setattr(tareas, "cantidad", lambda: 0)
    d = cli.get("/api/estado", headers=H).json()
    assert d["global"]["color"] == "gris" and "DESACTIVADA" in d["global"]["mensaje"]
    assert all(r["color"] == "gris" and "desactivada" in r["titulo"] for r in d["reportes"])
    assert d["automatica"] == {"aplica": True, "activada": False} and d["proxima"] == ""
    monkeypatch.setattr(tareas, "cantidad", lambda: 6)
    d = cli.get("/api/estado", headers=H).json()
    assert d["automatica"]["activada"] is True and "DESACTIVADA" not in d["global"]["mensaje"]


def test_el_resumen_diario_se_configura_desde_el_panel(cli):
    r = cli.post("/api/destinatarios", headers=H, json={"resumen": {"activo": True, "para": "r@x.cl"}})
    assert r.status_code == 200
    assert cli.get("/api/config", headers=H).json()["resumen"] == {"activo": True, "para": ["r@x.cl"]}


def test_el_panel_ya_no_ofrece_cartera_sac(cli):
    r = cli.get("/")
    assert r.status_code == 200
    assert "cartera" not in r.text.lower()
    assert cli.post("/api/cartera", headers=H, json={}).status_code in (404, 405)
