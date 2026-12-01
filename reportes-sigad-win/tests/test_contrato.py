from datetime import date

from reportes_sigad import contrato


def test_rangos_como_en_serverx():
    assert contrato.rango_parafm(date(2026, 10, 9)) == (date(2026, 8, 1), date(2026, 10, 9))
    assert contrato.rango_parafm(date(2027, 1, 15))[0] == date(2026, 11, 1)
    assert contrato.rango_parafm(date(2027, 2, 3))[0] == date(2026, 12, 1)
    assert contrato.rango_parafm(date(2027, 3, 3))[0] == date(2027, 1, 1)
    assert contrato.rango_operaciones(date(2026, 9, 11))[0] == date(2026, 8, 1)
    assert contrato.rango_operaciones(date(2027, 1, 5))[0] == date(2026, 12, 1)


def test_reportes_identicos_a_produccion():
    ini, fin = date(2026, 8, 1), date(2026, 10, 23)
    assert contrato.asunto_parafm(ini, fin) == "Reporte ParaFM SIGAD — 01/08/2026 al 23/10/2026"
    assert contrato.asunto_operaciones(ini, fin) == "Reporte Operaciones x Estado — 01/08/2026 al 23/10/2026"
    assert contrato.cuerpo_parafm(ini, fin) == (
        "Hola,\n\nEl reporte ParaFM de SIGAD está adjunto.\n\nPeríodo: 01/08/2026 → 23/10/2026\n\n"
        "— Sistema de Tracking ETA (automático)")
    assert contrato.cuerpo_operaciones(ini, fin) == (
        "Hola,\n\nEl reporte automático de Operaciones por Estado de SIGAD está adjunto.\n\n"
        "Período: 01/08/2026 → 23/10/2026\n\n— Sistema de Tracking ETA (automático)")
    assert contrato.asunto_tracking("sigad_tracking_2026-10-23") == "Tracking automático SIGAD — sigad_tracking_2026-10-23"


def test_avisos_y_resumen_no_activan_el_filtro_de_cartera_sac():
    motivo = "SIGAD ParaFM: los 5 intentos fallaron. Ultimo: Operaciones x Estado no responde. PARAFM"
    for r in ("tracking", "parafm", "operaciones"):
        texto = (contrato.asunto_aviso(r) + contrato.cuerpo_aviso(r, motivo)).lower()
        assert "parafm" not in texto
        assert "operaciones x estado" not in texto
    filas = [
        {"reporte": "parafm", "enviados": [], "fallas": 3, "ultimo_error": motivo},
        {"reporte": "operaciones", "enviados": ["06:17"], "fallas": 1, "ultimo_error": ""},
        {"reporte": "tracking", "enviados": [], "fallas": 0, "ultimo_error": ""},
    ]
    texto = (contrato.asunto_resumen(date(2026, 10, 23)) + contrato.cuerpo_resumen(date(2026, 10, 23), filas)).lower()
    assert "parafm" not in texto
    assert "operaciones x estado" not in texto
    assert "base de datos sigad" in texto


def test_guardia_de_tiempo_de_ejecucion():
    import pytest
    motivo = "SIGAD ParaFM: fallo. Operaciones   x   Estado tambien."
    for r in ("tracking", "parafm", "operaciones"):
        asunto, cuerpo = contrato.armar_aviso(r, motivo)
        assert "parafm" not in (asunto + cuerpo).lower()
    asunto, cuerpo = contrato.armar_resumen(date(2026, 10, 23), [{"reporte": "parafm", "enviados": [], "fallas": 2, "ultimo_error": motivo}])
    assert "parafm" not in (asunto + cuerpo).lower()
    with pytest.raises(ValueError):
        contrato.verificar_aviso("Falló ParaFM", "texto")
    with pytest.raises(ValueError):
        contrato.verificar_aviso("x", "El reporte Operaciones  x  Estado")
