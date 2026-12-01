"""
Extractor del reporte 'Operaciones x Estado' de SIGAD para ETA-Tracking.

IMPORTANTE: Este módulo NO está conectado al pipeline automático. Se invoca
manualmente cuando Montu lo solicita. No escribe en jobs.db ni dispara correos.

─── Mecanismo de descarga (distinto de sigad_extractor.py) ──────────────────

sigad_extractor.py usa ReporteConfigurable.jsp cuyo form tiene target="_blank"
→ se cambia a "_self" → form.submit() → Playwright captura el XLS con
expect_download().

Este módulo usa ListadoOperacionesPorEstado.jsp, cuya función displayInforme()
NO hace form.submit(). En cambio, construye la URL del reporte Jasper y llama
DisplayNew(url, "INFORME1") para abrirla en una ventana nueva. En headless, esa
ventana no siempre es capturada por Playwright como descarga.

Solución: se intercepta window.DisplayNew con un Promise que resuelve la URL
antes de que se abra nada. Con la URL Jasper capturada y las cookies de sesión
de Playwright, se descarga directamente con requests (fuera del browser).

─── Opciones del formulario ─────────────────────────────────────────────────

AGRUPADO_POR — constante AGRUPACION:
  ADUANA=0, CLIENTE=1, EJECUTIVO=2, PEDIDOR=3, OPERACION=4, AFORO=5, DESPACHO=6

TIPO_OPER — índice del radio rg_dep (tipo de operación):
  0 = OPERACIONES RECEPCIONADAS (default razonable)
  Hay ~30 opciones posibles en el formulario. No se mapean todas ahora.
  Verificar en el JSP si se necesita otro valor.
"""
import logging
import os
import time
import zipfile
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import requests
import xlrd
from playwright.sync_api import sync_playwright

from . import paths
from .sigad_lock import sigad_session_lock


logger = logging.getLogger("operaciones-estado")

SIGAD_URL = "https://gastonpizarro.editrade.cl/SigadGestionAduaneraGastonPizarro/homeSigad"
BASE_URL = "https://gastonpizarro.editrade.cl"
DOWNLOAD_DIR = None  # portable: se usa paths.descargas_dir()

# Columnas a eliminar del reporte Jasper: (índice esperado, substring del nombre real)
# El índice se usa como clave; el substring verifica que no haya cambiado el orden.
_COLS_ELIMINAR = [
    (7,  "Acept. Dus"),
    (8,  "Acep.Dus1"),
    (9,  "Acep.Dus2"),
    (10, "Dus1 - Leg"),   # nombre real: "   Dias  \n(Dus1 - Leg.)"
    (16, "Pais Destino"),
]

# Mapa de opciones para el campo rg_agrup (agrupado_por)
AGRUPACION = {
    "ADUANA":     0,
    "CLIENTE":    1,
    "EJECUTIVO":  2,
    "PEDIDOR":    3,
    "OPERACION":  4,
    "AFORO":      5,
    "DESPACHO":   6,
}


def extraer_operaciones_por_estado(
    fecha_inicio: date,
    fecha_fin: date,
    agrupado_por: int = AGRUPACION["EJECUTIVO"],
    tipo_oper: int = 0,
    output_path: Path | None = None,
) -> Path:
    """
    Descarga el reporte 'Operaciones x Estado' de SIGAD como Excel (.xlsx).

    Args:
        fecha_inicio:  Fecha de inicio del filtro (incluida).
        fecha_fin:     Fecha de fin del filtro (incluida).
        agrupado_por:  Índice del radio rg_agrup. Usar constante AGRUPACION[...].
                       Default = AGRUPACION["EJECUTIVO"] = 2.
        tipo_oper:     Índice del radio tipo_oper en el formulario.
                       0 = OPERACIONES RECEPCIONADAS (default).
                       Hay ~30 opciones; verificar en el JSP si se necesita otro.
        output_path:   Ruta completa de destino. Si es None, se genera automáticamente
                       en sigad_downloads/ con nombre que incluye las fechas.

    Returns:
        Path del archivo Excel descargado.

    Raises:
        RuntimeError si las credenciales no están en .env, si falla el login,
        o si no se pudo capturar la URL del reporte Jasper.
    """
    user = os.getenv("SIGAD_USER")
    pwd = os.getenv("SIGAD_PASS")
    if not user or not pwd:
        raise RuntimeError("SIGAD_USER y/o SIGAD_PASS no están en el .env")

    if output_path is None:
        paths.descargas_dir()
        fname = (
            f"operaciones_x_estado_{fecha_inicio.strftime('%Y%m%d')}"
            f"_{fecha_fin.strftime('%Y%m%d')}.xlsx"
        )
        output_path = paths.descargas_dir() / fname
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    logger.info(
        f"[oper-estado] Iniciando: {fecha_inicio} → {fecha_fin} "
        f"| agrupado_por={agrupado_por} | tipo_oper={tipo_oper}"
    )

    # El lock se mantiene durante browser + requests: si sigad_extractor hace
    # login mientras descargamos con requests, invalidaría nuestra sesión.
    with sigad_session_lock():
        with sync_playwright() as p:
            browser = p.firefox.launch(headless=True)
            context = browser.new_context(
                viewport={"width": 1400, "height": 950},
                accept_downloads=True,
            )
            try:
                page = context.new_page()
                _login(page, user, pwd)
                popup = _abrir_formulario(page, context)
                _configurar_formulario(popup, fecha_inicio, fecha_fin, agrupado_por, tipo_oper)
                report_url = _capturar_url_jasper(popup)
                cookies = {c["name"]: c["value"] for c in context.cookies()}
            finally:
                browser.close()

        raw_path = output_path.with_suffix(".raw.xls")
        _descargar_con_requests(report_url, cookies, raw_path)
        logger.info(f"[oper-estado] Descargado raw: {raw_path} ({raw_path.stat().st_size:,} bytes)")

    conteos = _limpiar_y_convertir_xlsx(raw_path, output_path)
    raw_path.unlink()
    logger.info(
        f"[oper-estado] Guardado limpio: {output_path} ({output_path.stat().st_size:,} bytes) | "
        f"titulo={conteos['titulo_eliminado']} encabezados_rep={conteos['encabezados_repetidos']} "
        f"cortes={conteos['cortes_de_grupo']} vacias={conteos['vacias']} datos={conteos['filas_datos']}"
    )
    return output_path


# ─── helpers privados ────────────────────────────────────────────────────────

def _login(page, user: str, pwd: str) -> None:
    """Login en SIGAD y espera frame frmMenuLateral."""
    page.goto(SIGAD_URL, wait_until="load", timeout=30000)
    time.sleep(2)
    page.fill("#usuario", user)
    page.fill("#clave", pwd)
    page.click("button[name='botonEntrar']")

    for _ in range(40):
        time.sleep(1)
        if "MENU PRINCIPAL" in page.title():
            break
    if "MENU PRINCIPAL" not in page.title():
        raise RuntimeError(f"Login SIGAD fallido (title={page.title()!r})")
    logger.info("[oper-estado] Login OK")

    for i in range(300):
        time.sleep(1)
        frames_activos = [f.name for f in page.frames if f.name]
        if "frmMenuLateral" in frames_activos:
            logger.info(f"[oper-estado] frmMenuLateral OK en {i + 1}s")
            return
        if i % 30 == 29:
            all_frames = [(f.name, f.url[:60]) for f in page.frames]
            logger.info(
                f"[oper-estado] {i + 1}s esperando | url={page.url[:80]} | "
                f"frames={all_frames}"
            )
        # Si a los 60s todos los frames siguen sin nombre → servidor atascado,
        # no tiene sentido esperar 300s; fallar ya para reintentar login.
        if i == 59 and len(page.frames) >= 2 and not frames_activos:
            all_frames = [(f.name, f.url[:60]) for f in page.frames]
            logger.warning(
                f"[oper-estado] Stuck a 60s: {len(page.frames)} frames sin nombre "
                f"— {all_frames}. Abandonando intento."
            )
            raise RuntimeError(
                "frmMenuLateral atascado: 60s con todos los frames sin nombre"
            )
    raise RuntimeError("frmMenuLateral no disponible después de 300s post-login")


def _abrir_formulario(page, context):
    """Abre el popup ListadoOperacionesPorEstado.jsp vía DisplayNew del menú."""
    menu_frame = next((f for f in page.frames if f.name == "frmMenuLateral"), None)
    if not menu_frame:
        raise RuntimeError("No se encontró el frame frmMenuLateral")

    with context.expect_page() as popup_info:
        menu_frame.evaluate(
            "DisplayNew('../../Aduanero/Informes/ListadoOperacionesPorEstado.jsp','PAGOSUC')"
        )
    popup = popup_info.value
    try:
        popup.wait_for_load_state("load", timeout=30000)
    except Exception:
        pass
    time.sleep(3)

    title = popup.title()
    logger.info(f"[oper-estado] Popup formulario: {title!r}")
    # Aceptar automáticamente cualquier dialog/confirm del servidor
    popup.on("dialog", lambda d: d.accept())
    return popup


def _configurar_formulario(
    popup, fecha_inicio: date, fecha_fin: date, agrupado_por: int, tipo_oper: int
) -> None:
    """
    Rellena el formulario ListadoOperacionesPorEstado con los parámetros dados.

    Campos fijos (no parametrizados):
      - rg_dep[0] = IMPORTACIONES (único caso de uso conocido)
      - tipo_xls = True (siempre Excel)
      - rg_CltesTU[1] = Individual → clie=" 0" → todos los clientes
    """
    popup.fill("input[name='fechaini']", fecha_inicio.strftime("%d/%m/%Y"))
    popup.fill("input[name='fechafin']", fecha_fin.strftime("%d/%m/%Y"))
    popup.evaluate("document.Form1.rg_dep[0].checked = true")
    popup.evaluate(f"document.Form1.tipo_oper[{tipo_oper}].checked = true")
    popup.evaluate(f"document.Form1.rg_agrup[{agrupado_por}].checked = true")
    popup.evaluate("document.Form1.tipo_xls.checked = true")
    popup.evaluate("document.Form1.rg_CltesTU[1].checked = true")
    logger.info(
        f"[oper-estado] Formulario configurado: "
        f"{fecha_inicio.strftime('%d/%m/%Y')} → {fecha_fin.strftime('%d/%m/%Y')} "
        f"| agrup={agrupado_por} | tipo_oper={tipo_oper}"
    )


def _capturar_url_jasper(popup) -> str:
    """
    Llama a displayInforme() con window.DisplayNew interceptado para capturar
    la URL del reporte Jasper antes de que abra ninguna ventana.

    displayInforme() construye la URL del reporte y llama DisplayNew(url, 'INFORME1').
    El override resuelve la Promise con esa URL sin abrir nada. Timeout: 15s.
    """
    report_url = popup.evaluate("""
        new Promise((resolve, reject) => {
            var orig = window.DisplayNew;
            window.DisplayNew = function(url, name) {
                resolve(url);
            };
            setTimeout(function() {
                reject(new Error('timeout esperando DisplayNew (15s)'));
            }, 15000);
            displayInforme();
        })
    """)
    if not report_url:
        raise RuntimeError("displayInforme() resolvió vacío — revisar estado del formulario")
    logger.info(f"[oper-estado] URL Jasper capturada: {str(report_url)[:200]}")
    return report_url


def _descargar_con_requests(report_url: str, cookies: dict, output_path: Path) -> None:
    """
    Descarga el Excel usando las cookies de sesión de Playwright.

    Las cookies de SIGAD son de dominio gastonpizarro.editrade.cl. Se pasan
    al Session de requests para que el servidor acepte la sesión existente
    sin requerir re-autenticación.
    """
    full_url = BASE_URL + report_url if report_url.startswith("/") else report_url
    logger.info(f"[oper-estado] Descargando: {full_url[:200]}")

    session = requests.Session()
    for name, value in cookies.items():
        session.cookies.set(name, value, domain="gastonpizarro.editrade.cl")

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0",
        "Accept": "application/vnd.ms-excel,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,*/*",
        "Referer": f"{BASE_URL}/SigadGestionAduaneraGastonPizarro/Aduanero/Informes/ListadoOperacionesPorEstado.jsp",
    }

    resp = session.get(full_url, headers=headers, timeout=120, stream=True)
    logger.info(
        f"[oper-estado] HTTP {resp.status_code} | "
        f"Content-Type: {resp.headers.get('Content-Type', '?')} | "
        f"Content-Length: {resp.headers.get('Content-Length', '?')}"
    )

    if resp.status_code != 200:
        raise RuntimeError(
            f"HTTP {resp.status_code} al descargar reporte Jasper: {resp.text[:400]}"
        )

    with open(output_path, "wb") as f:
        for chunk in resp.iter_content(chunk_size=65536):
            if chunk:
                f.write(chunk)


def _limpiar_y_convertir_xlsx(raw_path: Path, output_path: Path) -> dict:
    """
    Lee el Excel CDFV2 (formato .xls binario) con xlrd, aplica limpieza y
    escribe un .xlsx real con openpyxl/pandas. Retorna conteos para logging.

    Reglas aplicadas:
    - Filas 0-3 (bloque título Jasper): descartadas; fila 4 = encabezados.
    - Columnas según _COLS_ELIMINAR (por índice, verificación cruzada por nombre).
    - Filas de corte de grupo (col A texto no vacío != "Despacho"): descartadas.
    - Filas de encabezado repetido (col A == "Despacho"): descartadas.
    - Filas vacías (col A vacía o tipo EMPTY): descartadas.
    - Resto: filas de datos (col A numérico).
    """
    wb = xlrd.open_workbook(str(raw_path))
    ws = wb.sheet_by_index(0)

    # Encabezados reales en fila 4 (índice 4)
    headers_raw = [ws.cell_value(4, c) for c in range(ws.ncols)]

    # Verificación cruzada: nombre esperado en índice de columna
    cols_eliminar_idx: set[int] = set()
    for esperado_idx, esperado_substr in _COLS_ELIMINAR:
        nombre_real = str(headers_raw[esperado_idx]).strip() if esperado_idx < len(headers_raw) else "?"
        if esperado_substr not in nombre_real:
            logger.warning(
                f"[limpieza] Columna {chr(65 + esperado_idx)} (idx {esperado_idx}): "
                f"esperaba substr '{esperado_substr}' pero encontró '{nombre_real}' — se elimina por índice igual"
            )
        else:
            logger.info(f"[limpieza] Eliminando col {chr(65 + esperado_idx)}: '{nombre_real.strip()}'")
        cols_eliminar_idx.add(esperado_idx)

    keep_cols = [c for c in range(ws.ncols) if c not in cols_eliminar_idx]
    final_headers = [str(headers_raw[c]).strip() for c in keep_cols]

    rows_data: list[list] = []
    c_encabezado = 0
    c_corte = 0
    c_vacias = 0

    for i in range(5, ws.nrows):  # datos desde fila 6 (índice 5)
        cell_a = ws.cell(i, 0)
        val_a = str(ws.cell_value(i, 0)).strip()

        if cell_a.ctype in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK) or val_a == "":
            c_vacias += 1
            continue
        if cell_a.ctype == xlrd.XL_CELL_TEXT:
            if val_a == "Despacho":
                c_encabezado += 1
            else:
                c_corte += 1
            continue
        # Tipo numérico → fila de datos real.
        # IMPORTANTE: xlrd devuelve celdas de fecha como float (serial Excel).
        # Hay que detectar XL_CELL_DATE y convertir explícitamente a datetime.
        row_vals = []
        for c in keep_cols:
            cell = ws.cell(i, c)
            if cell.ctype == xlrd.XL_CELL_DATE:
                row_vals.append(xlrd.xldate.xldate_as_datetime(cell.value, wb.datemode))
            else:
                row_vals.append(cell.value)
        rows_data.append(row_vals)

    df = pd.DataFrame(rows_data, columns=final_headers)

    # Detectar columnas de fecha para aplicar formato correcto en el XLSX.
    # pandas ExcelWriter acepta date_format / datetime_format (pasados a openpyxl).
    _COLS_FECHA = {"Fecha Ingreso", "Acep Din", "ETA", "Fecha Conoc. Embarque"}
    _FMT_FECHA = "DD-MM-YYYY"
    _FMT_DATETIME = "DD-MM-YYYY HH:MM"

    # Convertir columnas de fecha a dtype datetime para que pandas/openpyxl
    # aplique number_format de fecha (no "General").
    for col in df.columns:
        if col in _COLS_FECHA:
            df[col] = pd.to_datetime(df[col], errors="coerce")

    with pd.ExcelWriter(
        str(output_path),
        engine="openpyxl",
        date_format=_FMT_FECHA,
        datetime_format=_FMT_DATETIME,
    ) as writer:
        df.to_excel(writer, index=False)

    with zipfile.ZipFile(str(output_path)) as zf:
        bad = zf.testzip()
    if bad is not None:
        raise RuntimeError(f"XLSX generado corrupto: primer archivo malo = {bad!r}")

    # Verificación estricta de formato de fecha: leer el XLSX real con openpyxl
    # y confirmar que number_format != "General" y el valor es datetime, no número.
    _verificar_fechas_xlsx(output_path, _COLS_FECHA)

    return {
        "titulo_eliminado": 4,
        "encabezados_repetidos": c_encabezado,
        "cortes_de_grupo": c_corte,
        "vacias": c_vacias,
        "filas_datos": len(rows_data),
    }


def _verificar_fechas_xlsx(output_path: Path, date_cols: set[str]) -> None:
    """
    Abre el XLSX con openpyxl y verifica para cada columna de fecha que:
    - number_format no sea "General" (señal de que quedó como número crudo)
    - el valor sea un objeto datetime, no int/float
    Lanza RuntimeError si alguna verificación falla.
    """
    import openpyxl

    wb_v = openpyxl.load_workbook(str(output_path))
    ws_v = wb_v.active

    headers = [ws_v.cell(1, c).value for c in range(1, ws_v.max_column + 1)]
    errores: list[str] = []

    for col_name in date_cols:
        if col_name not in headers:
            logger.warning(f"[verificacion-fecha] Columna '{col_name}' no encontrada — omitida")
            continue
        col_idx = headers.index(col_name) + 1  # openpyxl 1-indexed

        n_checked = 0
        for row in range(2, ws_v.max_row + 1):
            if n_checked >= 5:
                break
            cell = ws_v.cell(row, col_idx)
            if cell.value is None:
                continue
            n_checked += 1

            fmt = cell.number_format
            val = cell.value

            if fmt == "General":
                errores.append(
                    f"  '{col_name}'[fila {row}]: number_format=General → quedó como número crudo (val={val!r})"
                )
            elif not isinstance(val, datetime):
                errores.append(
                    f"  '{col_name}'[fila {row}]: valor es {type(val).__name__} (no datetime): {val!r}"
                )
            else:
                logger.info(f"[verificacion-fecha] OK '{col_name}'[{row}]: fmt={fmt!r} val={val}")

        if n_checked == 0:
            logger.warning(f"[verificacion-fecha] Columna '{col_name}' sin datos — no verificada")

    if errores:
        raise RuntimeError(
            "Verificación de fechas FALLÓ — columnas con formato incorrecto:\n" + "\n".join(errores)
        )
    logger.info(f"[verificacion-fecha] PASS — todas las columnas de fecha tienen formato correcto")


# ─── invocación directa ──────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(message)s",
        datefmt="%H:%M:%S",
    )

    # Ejemplo de uso: python operaciones_por_estado_extractor.py
    # Descarga con los parámetros estándar de Pecas (Jun-Ago 2026, EJECUTIVO)
    resultado = extraer_operaciones_por_estado(
        fecha_inicio=date(2026, 6, 1),
        fecha_fin=date(2026, 8, 31),
        agrupado_por=AGRUPACION["EJECUTIVO"],
        tipo_oper=0,
    )
    print(f"OK: {resultado} ({resultado.stat().st_size:,} bytes)")
    sys.exit(0)
