import json

import pytest

from reportes_sigad import config


def test_defaults_y_roundtrip(home):
    cfg = config.cargar()
    assert cfg["horarios"] == ["06:00", "14:00"]
    cfg["reportes"]["parafm"]["para"] = "a@x.cl; b@y.com, A@X.CL"
    guardado = config.guardar(cfg)
    assert guardado["reportes"]["parafm"]["para"] == ["a@x.cl", "b@y.com"]
    assert config.cargar() == guardado


def test_correo_invalido_muestra_el_dato_malo(home):
    with pytest.raises(config.ConfigError) as e:
        config.normalizar_correos("ok@x.cl, esto-no")
    assert "esto-no" in str(e.value)


def test_migracion_agrega_claves_nuevas(home):
    ruta = config.paths.config_file()
    ruta.write_text(json.dumps({"version": 1, "correo": {"remitente": "a@b.cl"}}), encoding="utf-8")
    cfg = config.cargar()
    assert cfg["correo"]["remitente"] == "a@b.cl"
    assert cfg["correo"]["smtp_host"] == "smtp.gmail.com"
    assert set(cfg["reportes"]) == {"tracking", "parafm", "operaciones"}


def test_archivo_danado(home):
    config.paths.config_file().write_text("{no es json", encoding="utf-8")
    with pytest.raises(config.ConfigError):
        config.cargar()


def test_escritura_atomica_no_deja_temporales(home):
    config.guardar(config.cargar())
    assert [p.name for p in config.paths.config_dir().iterdir()] == ["config.json"]


def test_avisos_de_falla_van_solo_a_quien_configura_gaston(home):
    cfg = config.cargar()
    assert cfg["avisos_falla"]["soporte_activo"] is False
    cfg["avisos_falla"]["para"] = ["gaston@x.cl"]
    assert config.destinatarios_avisos(config.validar(cfg)) == ["gaston@x.cl"]
    cfg["avisos_falla"]["soporte_activo"] = True
    assert config.destinatarios_avisos(config.validar(cfg)) == ["gaston@x.cl", "rodrigo@montuschi.cl"]
    cfg["avisos_falla"]["para"] = ["RODRIGO@montuschi.cl"]
    assert config.destinatarios_avisos(config.validar(cfg)) == ["RODRIGO@montuschi.cl"]


def test_horario_invalido_guardado_no_afecta(home):
    cfg = config.cargar()
    cfg["horarios"] = ["25:00"]
    assert config.validar(cfg)["horarios"] == ["06:00", "14:00"]


def test_horarios_guardados_de_version_anterior_se_reemplazan(home):
    cfg = config.cargar()
    cfg["horarios"] = ["06:05", "11:05", "13:05", "15:05", "17:05"]
    config.guardar(cfg)
    assert config.cargar()["horarios"] == ["06:00", "14:00"]
