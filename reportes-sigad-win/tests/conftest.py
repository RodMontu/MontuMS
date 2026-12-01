import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("REPORTES_SIGAD_HOME", str(tmp_path / "datos"))
    monkeypatch.setenv("REPORTES_SIGAD_SECRETOS", "archivo")
    return tmp_path / "datos"


import socket

from aiosmtpd.controller import Controller
from aiosmtpd.smtp import AuthResult, LoginPassword


class _Recolector:
    def __init__(self):
        self.sobres = []

    async def handle_DATA(self, server, session, envelope):
        self.sobres.append(envelope)
        return "250 OK"


def _autenticador(server, session, envelope, mechanism, auth_data):
    if isinstance(auth_data, LoginPassword) and auth_data.login == b"emisor@example.com" and auth_data.password == b"claveok":
        return AuthResult(success=True)
    return AuthResult(success=False, handled=False)


@pytest.fixture
def smtp_sim(home, monkeypatch):
    monkeypatch.setenv("REPORTES_SIGAD_SMTP_ESPERAS", "0,0")
    monkeypatch.setenv("REPORTES_SIGAD_SMTP_REINTENTOS", "1")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerto = s.getsockname()[1]
    rec = _Recolector()
    ctl = Controller(rec, hostname="127.0.0.1", port=puerto, authenticator=_autenticador, auth_required=True, auth_require_tls=False)
    ctl.start()
    yield rec, puerto
    ctl.stop()


@pytest.fixture(autouse=True)
def _sin_tareas_reales(monkeypatch):
    """Las pruebas nunca deben tocar el Programador de tareas real (en Windows consultaria y reprogramaria de verdad)."""
    from reportes_sigad import tareas

    class _Vacio:
        returncode = 0
        stdout = ""
        stderr = ""

    monkeypatch.setattr(tareas, "_schtasks", lambda *a: _Vacio())
