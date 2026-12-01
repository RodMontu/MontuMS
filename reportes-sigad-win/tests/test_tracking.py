import pandas as pd
import pytest

from reportes_sigad import tracking

COLUMNAS = ["DESPACHO", "CLIENTE CODIGO", "CLIENTE NOMBRE", "ADUANA NOMBRE", "FECHA ETA", "NAVE", "BULTOS DESCRIPCION",
            "COMPANIA TRANSPORTE", "CONOC EMBARQUE EMISOR", "CONOC EMBARQUE NUMERO", "EJECUTIVO NOMBRE",
            "FECHA ACEPTACION", "MERCADERIA DESCRIPCION", "OBSERVACIONES", "SIGLAS CONTENEDOR"]
SALIDA = ["DESPACHO", "CLIENTE CODIGO", "CLIENTE NOMBRE", "ADUANA NOMBRE", "FECHA ETA", "Estado ETA", "ETA ACTUALIZADA", "NAVE",
          "BULTOS DESCRIPCION", "COMPANIA TRANSPORTE", "CONOC EMBARQUE EMISOR", "CONOC EMBARQUE NUMERO", "EJECUTIVO NOMBRE",
          "FECHA ACEPTACION", "MERCADERIA DESCRIPCION", "OBSERVACIONES"]


def _fila(**kw):
    base = {c: None for c in COLUMNAS}
    base.update(kw)
    return base


@pytest.fixture
def entrada(tmp_path, monkeypatch):
    filas = [
        _fila(DESPACHO="1001", **{"ADUANA NOMBRE": "SAN ANTONIO", "FECHA ETA": "2026-10-30", "NAVE": "KOTA ABC", "COMPANIA TRANSPORTE": "PACIFIC INTERNATIONAL LINES", "BULTOS DESCRIPCION": "1 CONTENEDOR MRSU1103416 CARGA", "EJECUTIVO NOMBRE": "ANA"}),
        _fila(DESPACHO="1001", **{"ADUANA NOMBRE": "SAN ANTONIO", "FECHA ETA": "2026-10-30", "NAVE": "KOTA ABC", "COMPANIA TRANSPORTE": "PACIFIC INTERNATIONAL LINES", "BULTOS DESCRIPCION": "1 CONTENEDOR MRSU1103416 CARGA", "EJECUTIVO NOMBRE": "ANA"}),
        _fila(DESPACHO="1002", **{"ADUANA NOMBRE": "VALPARAISO", "FECHA ETA": "2026-10-30", "NAVE": "EVER GIVEN", "EJECUTIVO NOMBRE": "BETO"}),
        _fila(DESPACHO="1003", **{"ADUANA NOMBRE": "SAN ANTONIO", "FECHA ETA": "2026-10-30", "NAVE": "OTRA NAVE", "EJECUTIVO NOMBRE": "CARLA"}),
        _fila(DESPACHO="1004", **{"ADUANA NOMBRE": "SAN ANTONIO", "FECHA ACEPTACION": "2026-10-01", "NAVE": "YA ACEPTADO"}),
        _fila(DESPACHO="1005", **{"ADUANA NOMBRE": "LOS ANDES", "NAVE": "OTRA ADUANA"}),
    ]
    ruta = tmp_path / "parafm_prueba.xlsx"
    pd.DataFrame(filas).to_excel(ruta, index=False)
    monkeypatch.setattr(tracking.pil, "buscar", lambda v: {"encontrado": True, "nave": "KOTA ABC", "eta": "2026-11-02"})
    monkeypatch.setattr(tracking.aduana_manifiesto, "buscar_nave_en_manifiesto",
                        lambda nave, fecha_eta, puerto: {"encontrado": nave == "EVER GIVEN", "fecha_usar": "2026-10-28"})
    return ruta


def test_el_flujo_completo_filtra_cruza_y_ordena(entrada, tmp_path):
    salida = tracking.procesar_tracking(entrada, salida_dir=tmp_path / "out")
    assert salida.name.startswith("sigad_tracking_") and salida.suffix == ".xlsx"
    df = pd.read_excel(salida, dtype=object)
    assert list(df.columns) == SALIDA
    # 1004 ya aceptado y 1005 de otra aduana quedan fuera; 1001 duplicado se deduplica
    assert list(df["DESPACHO"]) == ["1001", "1003", "1002"]
    estado = dict(zip(df["DESPACHO"], df["Estado ETA"]))
    assert estado == {"1001": "RETRASA", "1002": "ADELANTA", "1003": "SIN INFORMACIÓN"}
    eta = dict(zip(df["DESPACHO"], df["ETA ACTUALIZADA"]))
    assert eta["1002"] == "28-10-2026"
    assert eta["1001"] == tracking._formatear_fecha_salida(tracking.normalizar_fecha("2026-11-02"))
    assert eta["1003"] in ("", None) or pd.isna(eta["1003"])


def test_sin_las_columnas_esperadas_falla_con_un_mensaje(tmp_path):
    ruta = tmp_path / "mala.xlsx"
    pd.DataFrame([{"DESPACHO": "1"}]).to_excel(ruta, index=False)
    with pytest.raises(RuntimeError) as e:
        tracking.procesar_tracking(ruta, salida_dir=tmp_path)
    assert "columnas esperadas" in str(e.value)


def test_un_scraper_que_falla_no_aborta_y_cae_a_la_aduana(entrada, tmp_path, monkeypatch):
    def roto(v):
        raise RuntimeError("el sitio de la naviera no responde")

    monkeypatch.setattr(tracking.pil, "buscar", roto)
    monkeypatch.setattr(tracking.aduana_manifiesto, "buscar_nave_en_manifiesto",
                        lambda nave, fecha_eta, puerto: {"encontrado": True, "fecha_usar": "2026-10-31"})
    df = pd.read_excel(tracking.procesar_tracking(entrada, salida_dir=tmp_path / "out2"), dtype=object)
    assert dict(zip(df["DESPACHO"], df["ETA ACTUALIZADA"]))["1001"] == "31-10-2026"
