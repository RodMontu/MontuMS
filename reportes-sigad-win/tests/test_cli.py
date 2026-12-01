import json

from reportes_sigad import cli, config, secretos


def test_configurar_carga_todo_y_borra_el_archivo(home, tmp_path):
    f = tmp_path / "ingreso.json"
    f.write_text(json.dumps({
        "remitente": "emisor@example.com", "clave_app": "abcd efgh ijkl mnop",
        "sigad_usuario": "gpk", "sigad_clave": "S3cr3t0",
        "destinatarios": {"parafm": "a@x.cl, b@y.com", "operaciones": "a@x.cl"},
        "avisos": "g@x.cl", "soporte_activo": False}), encoding="utf-8")
    assert cli.main(["configurar", "--archivo", str(f)]) == 0
    assert not f.exists()
    cfg = config.cargar()
    assert cfg["correo"]["remitente"] == "emisor@example.com" and cfg["sigad"]["usuario"] == "gpk"
    assert cfg["reportes"]["parafm"]["para"] == ["a@x.cl", "b@y.com"]
    assert cfg["avisos_falla"] == {"para": ["g@x.cl"], "soporte_activo": False, "soporte_direccion": "rodrigo@montuschi.cl"}
    assert secretos.obtener("correo_clave_app") == "abcd efgh ijkl mnop"
    assert secretos.obtener("sigad_clave") == "S3cr3t0"


def test_configurar_con_dato_malo_igual_borra_el_archivo(home, tmp_path):
    f = tmp_path / "ingreso.json"
    f.write_text(json.dumps({"remitente": "esto-no"}), encoding="utf-8")
    try:
        cli.main(["configurar", "--archivo", str(f)])
    except Exception:
        pass
    assert not f.exists()


def _correo_listo(smtp_sim, clave="clave ok"):
    rec, puerto = smtp_sim
    cfg = config.cargar()
    cfg["correo"].update(remitente="emisor@example.com", smtp_host="127.0.0.1", smtp_puerto=puerto, seguridad="none")
    config.guardar(cfg)
    secretos.guardar("correo_clave_app", clave)
    return rec


def test_probar_correo_deja_el_resultado_para_el_instalador(smtp_sim):
    from reportes_sigad import paths
    _correo_listo(smtp_sim)
    assert cli.main(["probar-correo"]) == 0
    assert "funciona" in (paths.estado_dir() / "ultima_prueba.txt").read_text(encoding="cp1252")
    secretos.guardar("correo_clave_app", "mala")
    assert cli.main(["probar-correo"]) == 1
    assert "contraseña de aplicación" in (paths.estado_dir() / "ultima_prueba.txt").read_text(encoding="cp1252")


def test_probar_correo_enviar_manda_un_correo_al_emisor(smtp_sim):
    rec = _correo_listo(smtp_sim)
    assert cli.main(["probar-correo", "--enviar"]) == 0
    assert len(rec.sobres) == 1 and rec.sobres[0].rcpt_tos == ["emisor@example.com"]


def test_olvidar_borra_claves_y_datos(home):
    secretos.guardar("sigad_clave", "x")
    config.guardar(config.cargar())
    assert cli.main(["olvidar"]) == 0
    assert secretos.obtener("sigad_clave") is None
    assert not home.exists()


def test_configurar_con_correo_malo_sale_con_codigo_3(home, tmp_path):
    f = tmp_path / "ingreso.json"
    f.write_text(json.dumps({"remitente": "esto-no"}), encoding="utf-8")
    assert cli.main(["configurar", "--archivo", str(f)]) == 3
    assert not f.exists()


def test_olvidar_en_windows_tambien_limpia_el_administrador_de_credenciales(home, monkeypatch):
    llamadas = []
    monkeypatch.setattr(cli.subprocess, "run", lambda *a, **k: llamadas.append(a[0]))
    monkeypatch.setattr(cli.sys, "platform", "win32")
    assert cli.main(["olvidar"]) == 0
    destinos = sorted(c[1] for c in llamadas if c[0] == "cmdkey")
    assert destinos == [
        "/delete:ReportesAutomaticosSIGAD",
        "/delete:correo_clave_app@ReportesAutomaticosSIGAD",
        "/delete:sigad_clave@ReportesAutomaticosSIGAD",
    ]


def test_tracking_ejemplo_genera_la_base_y_corre_el_flujo(home, monkeypatch, capsys):
    import pandas as pd
    from reportes_sigad import paths, tracking

    def falso(entrada, salida_dir=None):
        df = pd.read_excel(entrada, dtype=object)
        assert list(df["DESPACHO"]) == ["9001", "9002", "9003"]
        salida = paths.descargas_dir() / "sigad_tracking_ejemplo.xlsx"
        pd.DataFrame({"DESPACHO": df["DESPACHO"], "NAVE": df["NAVE"], "Estado ETA": "SIN INFORMACIÓN", "ETA ACTUALIZADA": ""}).to_excel(salida, index=False)
        return salida

    monkeypatch.setattr(tracking, "procesar_tracking", falso)
    assert cli.main(["tracking-ejemplo"]) == 0
    assert "Tracking de ejemplo OK" in capsys.readouterr().out
