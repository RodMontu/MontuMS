import sys
import threading
import time
import urllib.request

from reportes_sigad import cli, panel


def test_las_salidas_quedan_validas_sin_consola(home, monkeypatch):
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(sys, "stderr", None)
    cli._asegurar_salidas()
    assert sys.stdout is not None and sys.stderr is not None
    sys.stdout.write("no falla")


def test_el_panel_arranca_y_responde_aunque_no_haya_consola(home, monkeypatch):
    """Reproduce pythonw.exe: sin consola, uvicorn fallaba con 'Unable to configure formatter default'."""
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(sys, "stderr", None)
    cli._asegurar_salidas()
    puerto = cli._puerto_libre(18765)
    servidor = cli._crear_servidor(panel.crear_app(token="t0k"), puerto)
    hilo = threading.Thread(target=servidor.run, daemon=True)
    hilo.start()
    try:
        for _ in range(100):
            if servidor.started:
                break
            time.sleep(0.1)
        assert servidor.started
        r = urllib.request.urlopen("http://127.0.0.1:%d/" % puerto, timeout=5)
        cuerpo = r.read().decode("utf-8")
        assert r.status == 200 and "Reportes Automáticos SIGAD" in cuerpo and "t0k" in cuerpo
    finally:
        servidor.should_exit = True
        hilo.join(timeout=10)


def test_el_panel_se_reutiliza_si_ya_esta_abierto(home):
    puerto = cli._puerto_libre(18800)
    servidor = cli._crear_servidor(panel.crear_app(token="t0k"), puerto)
    hilo = threading.Thread(target=servidor.run, daemon=True)
    hilo.start()
    try:
        for _ in range(100):
            if servidor.started:
                break
            time.sleep(0.1)
        assert servidor.started
        assert cli._panel_existente(puerto) == puerto
        assert cli._panel_existente(puerto + 1) is None
    finally:
        servidor.should_exit = True
        hilo.join(timeout=10)
