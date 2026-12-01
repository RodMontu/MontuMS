import socket
from email import message_from_bytes, policy

import pytest
from aiosmtpd.controller import Controller
from aiosmtpd.smtp import AuthResult, LoginPassword

from reportes_sigad import config, mailer, secretos


class Recolector:
    def __init__(self):
        self.sobres = []

    async def handle_DATA(self, server, session, envelope):
        self.sobres.append(envelope)
        return "250 OK"


def _autenticador(server, session, envelope, mechanism, auth_data):
    if isinstance(auth_data, LoginPassword) and auth_data.login == b"emisor@example.com" and auth_data.password == b"claveok":
        return AuthResult(success=True)
    return AuthResult(success=False, handled=False)


def _puerto_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def smtp(home, monkeypatch):
    monkeypatch.setenv("REPORTES_SIGAD_SMTP_ESPERAS", "0,0")
    monkeypatch.setenv("REPORTES_SIGAD_SMTP_REINTENTOS", "2")
    rec = Recolector()
    puerto = _puerto_libre()
    ctl = Controller(rec, hostname="127.0.0.1", port=puerto, authenticator=_autenticador,
                     auth_required=True, auth_require_tls=False)
    ctl.start()
    cfg = config.cargar()
    cfg["correo"].update(remitente="emisor@example.com", smtp_host="127.0.0.1", smtp_puerto=puerto, seguridad="none")
    config.guardar(cfg)
    secretos.guardar("correo_clave_app", "clave ok")  # Google la muestra con espacios
    yield rec, puerto
    ctl.stop()


def test_envio_con_adjunto_conserva_el_contrato(smtp, tmp_path):
    rec, _ = smtp
    adj = tmp_path / "parafm_2026-10-23.xlsx"
    adj.write_bytes(b"PK\x03\x04datos-de-prueba" * 50)
    mid = mailer.send_mail(
        to="a@x.cl, b@y.com", cc="c@z.cl",
        subject="Reporte ParaFM SIGAD — 01/08/2026 al 23/10/2026",
        body="Hola,\n\nPeríodo: 01/08/2026 → 23/10/2026\n", attachment=str(adj))
    assert mid.startswith("<") and mid.endswith("@example.com>")
    assert len(rec.sobres) == 1
    sobre = rec.sobres[0]
    assert sobre.mail_from == "emisor@example.com"
    assert sorted(sobre.rcpt_tos) == ["a@x.cl", "b@y.com", "c@z.cl"]
    m = message_from_bytes(sobre.content, policy=policy.default)
    assert m["Subject"] == "Reporte ParaFM SIGAD — 01/08/2026 al 23/10/2026"
    assert "emisor@example.com" in m["From"] and "Reportes Automáticos SIGAD" in m["From"]
    assert m["Cc"] == "c@z.cl"
    adjuntos = list(m.iter_attachments())
    assert len(adjuntos) == 1
    assert adjuntos[0].get_filename() == "parafm_2026-10-23.xlsx"
    assert adjuntos[0].get_content_type() == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert adjuntos[0].get_content() == adj.read_bytes()
    assert "Período: 01/08/2026 → 23/10/2026" in m.get_body().get_content()
    crudo = sobre.original_content
    assert b"\r\n" in crudo and crudo.replace(b"\r\n", b"").count(b"\n") == 0


def test_clave_rechazada_da_mensaje_claro_y_no_reintenta(smtp):
    secretos.guardar("correo_clave_app", "otra-clave")
    with pytest.raises(mailer.MailError) as e:
        mailer.send_mail("a@x.cl", "s", "b")
    assert "contraseña de aplicación" in e.value.mensaje_usuario
    assert not e.value.reintentable


def test_sin_conexion_da_mensaje_claro(smtp):
    cfg = config.cargar()
    cfg["correo"]["smtp_puerto"] = _puerto_libre()
    config.guardar(cfg)
    with pytest.raises(mailer.MailError) as e:
        mailer.send_mail("a@x.cl", "s", "b")
    assert "conexión" in e.value.mensaje_usuario.lower()


def test_sin_configurar(home):
    with pytest.raises(mailer.MailError) as e:
        mailer.send_mail("a@x.cl", "s", "b")
    assert "Falta configurar" in e.value.mensaje_usuario


def test_probar_login_no_envia_correo(smtp):
    rec, _ = smtp
    ok, msg = mailer.probar_login()
    assert ok and rec.sobres == []
    secretos.guardar("correo_clave_app", "mala")
    ok, msg = mailer.probar_login()
    assert not ok and "contraseña de aplicación" in msg


def test_el_detalle_tecnico_queda_disponible_para_soporte(smtp, capsys):
    from reportes_sigad import cli
    secretos.guardar("correo_clave_app", "otra-clave")
    ok, msg, detalle = mailer.probar_login_detallado()
    assert not ok and "contraseña de aplicación" in msg
    assert "SMTPAuthenticationError" in detalle
    assert cli.main(["probar-correo", "--detalle"]) == 1
    salida = capsys.readouterr().out
    assert "Detalle técnico:" in salida and "SMTPAuthenticationError" in salida
    assert cli.main(["probar-correo"]) == 1
    assert "Detalle técnico:" not in capsys.readouterr().out


def test_cierre_de_conexion_al_autenticar_no_se_presenta_como_falta_de_internet(smtp, monkeypatch):
    import smtplib

    def cierra(self, *a, **k):
        raise smtplib.SMTPServerDisconnected("Connection unexpectedly closed")

    monkeypatch.setattr(smtplib.SMTP, "login", cierra)
    ok, msg, det = mailer.probar_login_detallado()
    assert not ok and "Google cerró la conexión" in msg and "conexión a internet" not in msg
    assert "SMTPServerDisconnected" in det
    with pytest.raises(mailer.MailError) as e:
        mailer.send_mail("a@x.cl", "s", "b")
    assert "Google cerró la conexión" in e.value.mensaje_usuario
    assert not e.value.reintentable
