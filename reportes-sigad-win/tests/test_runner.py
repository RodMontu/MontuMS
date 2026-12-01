from datetime import date
from email import message_from_bytes, policy

import pytest

from reportes_sigad import config, estado, runner, secretos


def _preparar(smtp_sim, para="g@x.cl", avisos="av@x.cl", con_sigad=True):
    rec, puerto = smtp_sim
    cfg = config.cargar()
    cfg["correo"].update(remitente="emisor@example.com", smtp_host="127.0.0.1", smtp_puerto=puerto, seguridad="none")
    cfg["sigad"]["usuario"] = "gpk" if con_sigad else ""
    cfg["reportes"]["parafm"]["para"] = para
    cfg["reportes"]["parafm"]["cc"] = "c@x.cl"
    cfg["avisos_falla"]["para"] = avisos
    config.guardar(cfg)
    secretos.guardar("correo_clave_app", "clave ok")
    if con_sigad:
        secretos.guardar("sigad_clave", "x")
    return rec


def _msg(sobre):
    return message_from_bytes(sobre.content, policy=policy.default)


def test_exito_envia_segun_el_contrato(smtp_sim, tmp_path, monkeypatch):
    rec = _preparar(smtp_sim)
    adj = tmp_path / "parafm_2026-10-23.xlsx"
    adj.write_bytes(b"PK\x03\x04datos" * 100)
    monkeypatch.setattr(runner, "_extraer", lambda r: (adj, date(2026, 8, 1), date(2026, 10, 23)))
    assert runner.ejecutar("parafm") == 0
    assert len(rec.sobres) == 1
    m = _msg(rec.sobres[0])
    assert m["Subject"] == "Reporte ParaFM SIGAD — 01/08/2026 al 23/10/2026"
    assert m["To"] == "g@x.cl" and m["Cc"] == "c@x.cl"
    assert sorted(rec.sobres[0].rcpt_tos) == ["c@x.cl", "g@x.cl"]
    assert [a.get_filename() for a in m.iter_attachments()] == ["parafm_2026-10-23.xlsx"]
    u = estado.ultima("parafm")
    assert u["resultado"] == "ok" and u["message_id"]


def test_reintenta_hasta_lograrlo(smtp_sim, tmp_path, monkeypatch):
    rec = _preparar(smtp_sim)
    monkeypatch.setenv("REPORTES_SIGAD_ESPERA", "0")
    adj = tmp_path / "parafm_x.xlsx"
    adj.write_bytes(b"PK")
    llamadas = []

    def extraer(r):
        llamadas.append(1)
        if len(llamadas) < 3:
            raise RuntimeError("frmMenuLateral atascado: 60s")
        return adj, date(2026, 8, 1), date(2026, 10, 23)

    monkeypatch.setattr(runner, "_extraer", extraer)
    assert runner.ejecutar("parafm") == 0
    assert len(llamadas) == 3 and len(rec.sobres) == 1
    assert estado.ultima("parafm")["intentos"] == 3


def test_falla_envia_aviso_sin_palabras_reservadas(smtp_sim, monkeypatch):
    rec = _preparar(smtp_sim)
    monkeypatch.setenv("REPORTES_SIGAD_INTENTOS", "2")
    monkeypatch.setenv("REPORTES_SIGAD_ESPERA", "0")

    def extraer(r):
        raise RuntimeError("SIGAD ParaFM: frmMenuLateral atascado. Operaciones x Estado tampoco")

    monkeypatch.setattr(runner, "_extraer", extraer)
    assert runner.ejecutar("parafm") == 1
    assert len(rec.sobres) == 1
    m = _msg(rec.sobres[0])
    assert rec.sobres[0].rcpt_tos == ["av@x.cl"]
    assert "⚠" in m["Subject"]
    texto = (m["Subject"] + m.get_body().get_content()).lower()
    assert "parafm" not in texto and "operaciones x estado" not in texto
    assert "plataforma SIGAD" in m.get_body().get_content()
    u = estado.ultima("parafm")
    assert u["resultado"] == "error" and u["intentos"] == 2


def test_sin_destinatarios_de_avisos_no_envia_nada(smtp_sim, monkeypatch):
    rec = _preparar(smtp_sim, avisos="")
    monkeypatch.setenv("REPORTES_SIGAD_INTENTOS", "1")
    monkeypatch.setattr(runner, "_extraer", lambda r: (_ for _ in ()).throw(RuntimeError("boom")))
    assert runner.ejecutar("parafm") == 1
    assert rec.sobres == []


def test_sin_destinatarios_no_ejecuta(smtp_sim, monkeypatch):
    rec = _preparar(smtp_sim, para="")

    def no_debe_llamarse(r):
        raise AssertionError("no debia extraer")

    monkeypatch.setattr(runner, "_extraer", no_debe_llamarse)
    assert runner.ejecutar("parafm") == 1
    assert rec.sobres == []


def test_reporte_desactivado_no_ejecuta(smtp_sim, monkeypatch):
    _preparar(smtp_sim)
    cfg = config.cargar()
    cfg["reportes"]["parafm"]["activo"] = False
    config.guardar(cfg)
    monkeypatch.setattr(runner, "_extraer", lambda r: (_ for _ in ()).throw(AssertionError("no debia extraer")))
    assert runner.ejecutar("parafm") == 0


def test_falta_configurar_sigad_avisa(smtp_sim):
    rec = _preparar(smtp_sim, con_sigad=False)
    assert runner.ejecutar("parafm") == 1
    assert len(rec.sobres) == 1
    assert "SIGAD" in _msg(rec.sobres[0]).get_body().get_content()
    assert estado.ultima("parafm")["resultado"] == "error"


def test_reporte_no_implementado():
    with pytest.raises(ValueError):
        runner.ejecutar("inexistente")
