from datetime import date
from email import message_from_bytes, policy

from reportes_sigad import config, estado, runner, secretos, tracking


def _preparar(smtp_sim):
    rec, puerto = smtp_sim
    cfg = config.cargar()
    cfg["correo"].update(remitente="emisor@example.com", smtp_host="127.0.0.1", smtp_puerto=puerto, seguridad="none")
    cfg["sigad"]["usuario"] = "gpk"
    cfg["reportes"]["parafm"]["para"] = "p@x.cl"
    cfg["reportes"]["tracking"]["para"] = "t@x.cl"
    cfg["avisos_falla"]["para"] = "av@x.cl"
    config.guardar(cfg)
    secretos.guardar("correo_clave_app", "clave ok")
    secretos.guardar("sigad_clave", "x")
    runner._ENTRADA_PARAFM.update(ruta=None, hora=0.0, fallo=False)
    return rec


def _msg(sobre):
    return message_from_bytes(sobre.content, policy=policy.default)


def test_tracking_reutiliza_la_descarga_de_parafm_un_solo_login(smtp_sim, tmp_path, monkeypatch):
    import reportes_sigad.parafm_extractor as pf
    rec = _preparar(smtp_sim)
    base = tmp_path / "parafm_2026-10-23.xlsx"
    base.write_bytes(b"PK")
    salida = tmp_path / "sigad_tracking_2026-10-23.xlsx"
    salida.write_bytes(b"PK")
    descargas, recibidas = [], []
    monkeypatch.setattr(pf, "extraer_parafm", lambda *a, **k: descargas.append(1) or base)
    monkeypatch.setattr(tracking, "procesar_tracking", lambda entrada, salida_dir=None: recibidas.append(entrada) or salida)
    assert runner.ejecutar("parafm") == 0
    assert runner.ejecutar("tracking") == 0
    assert len(descargas) == 1, "Tracking no debe volver a iniciar sesion en SIGAD"
    assert recibidas == [base]
    assert len(rec.sobres) == 2
    m = _msg(rec.sobres[1])
    assert m["Subject"] == "Tracking automático SIGAD — sigad_tracking_2026-10-23"
    assert m["To"] == "t@x.cl"
    assert [a.get_filename() for a in m.iter_attachments()] == ["sigad_tracking_2026-10-23.xlsx"]
    assert estado.ultima("tracking")["resultado"] == "ok"


def test_tracking_sin_la_base_de_parafm_falla_de_inmediato_y_avisa(smtp_sim, monkeypatch):
    import reportes_sigad.parafm_extractor as pf
    rec = _preparar(smtp_sim)
    runner._ENTRADA_PARAFM.update(fallo=True)
    monkeypatch.setattr(pf, "extraer_parafm", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no debia volver a entrar a SIGAD")))
    assert runner.ejecutar("tracking") == 1
    assert estado.ultima("tracking")["intentos"] == 1
    assert len(rec.sobres) == 1
    cuerpo = _msg(rec.sobres[0]).get_body().get_content()
    assert "Tracking ETA" in _msg(rec.sobres[0])["Subject"] and "base de datos de SIGAD" in cuerpo


def test_ejecutar_todos_corre_en_el_orden_que_permite_reutilizar_la_base(home, monkeypatch):
    orden = []
    monkeypatch.setattr(runner, "ejecutar", lambda r, origen="programada": orden.append(r) or 0)
    runner._ENTRADA_PARAFM.update(ruta="/tmp/vieja.xlsx", hora=1.0, fallo=True)
    assert runner.ejecutar_todos() == 0
    assert orden == ["parafm", "tracking", "operaciones"]
    assert runner._ENTRADA_PARAFM == {"ruta": None, "hora": 0.0, "fallo": False}
