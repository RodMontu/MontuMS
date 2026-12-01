"""
Extractor automático del reporte "ParaFM" de SIGAD.

Usa el mismo flujo que sigad_extractor.py (ReporteConfigurable.jsp —
Listado Selectivo), pero con el guardado "ParaFM" y operación AMBAS.

Filtros aplicados:
  - Operación:   AMBAS (incluye DTR y/o DTI) — value="2" en tipo[]
  - Filtrar por: FECHA DE RECEPCION (default, value="0")
  - Rango:       primer día de hace 2 meses → hoy (recalculado en cada corrida)

Descarga:
  El form ReporteConfigurable tiene target="_blank". Se cambia a "_self"
  antes del submit para que Playwright capture la descarga con expect_download().

Formato:
  SIGAD/Jasper exporta CDFV2 (.xls binario) aunque el archivo se llame .xlsx.
  Si el archivo descargado no es un ZIP válido (no es XLSX real), se convierte
  a XLSX real con xlrd+openpyxl sin modificar ningún dato, columna ni fila.
  Si ya es XLSX válido, no se toca.

Advertencia:
  SIGAD permite solo una sesión activa por usuario. Usar sigad_session_lock()
  para evitar colisiones con los otros dos flujos (sigad_extractor.py y
  operaciones_por_estado_extractor.py).
"""
import logging
import os
import time
import zipfile
from datetime import date
from pathlib import Path

import openpyxl
import xlrd
from playwright.sync_api import sync_playwright

from . import paths
from .sigad_lock import sigad_session_lock


logger = logging.getLogger("parafm-extractor")

SIGAD_URL    = "https://gastonpizarro.editrade.cl/SigadGestionAduaneraGastonPizarro/homeSigad"
DOWNLOAD_DIR = None  # portable: se usa paths.descargas_dir()
NOMBRE_GUARDADO = "ParaFM"

MAX_INTENTOS = 5
ESPERA_ENTRE_INTENTOS_S = 600  # 10 minutos


def extraer_parafm(output_dir: Path | None = None) -> Path:
    """
    Entra a SIGAD con Firefox headless, carga el guardado "ParaFM" en el
    Listado Selectivo y exporta el Excel.

    Rango de fechas calculado automáticamente:
      fecha_inicio = primer día de hace 2 meses
      fecha_fin    = hoy

    Si el archivo descargado es CDFV2 (.xls binario), lo convierte a XLSX real
    sin modificar ningún dato, columna ni fila.

    Retorna la ruta del archivo XLSX válido resultante.

    Raises RuntimeError si todos los intentos fallan.
    """
    user = os.getenv("SIGAD_USER")
    pwd  = os.getenv("SIGAD_PASS")
    if not user or not pwd:
        raise RuntimeError("SIGAD_USER y/o SIGAD_PASS no están en el .env")

    if output_dir is None:
        output_dir = paths.descargas_dir()
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    hoy = date.today()
    # Inicio = día 1 de hace 2 meses (cambio 09-10-2026, pedido de Pecas)
    mes_ant = (hoy.month - 3) % 12 + 1
    año_ant = hoy.year if hoy.month > 2 else hoy.year - 1
    fecha_ini = date(año_ant, mes_ant, 1)
    fecha_fin = hoy

    output_path = output_dir / f"parafm_{hoy.isoformat()}.xlsx"
    logger.info(f"[parafm] Iniciando extracción: {fecha_ini} → {fecha_fin}")

    ultimo_error: Exception | None = None
    for intento in range(1, MAX_INTENTOS + 1):
        if intento > 1:
            espera_min = ESPERA_ENTRE_INTENTOS_S // 60
            logger.warning(
                f"[parafm] Reintentando (intento {intento}/{MAX_INTENTOS}) "
                f"después de {espera_min} min..."
            )
            time.sleep(ESPERA_ENTRE_INTENTOS_S)

        try:
            with sigad_session_lock():
                with sync_playwright() as p:
                    browser = p.firefox.launch(headless=True)
                    context = browser.new_context(
                        viewport={"width": 1280, "height": 900},
                        accept_downloads=True,
                    )
                    try:
                        page = context.new_page()
                        _login(page, user, pwd)
                        popup = _abrir_reporte_configurable(page, context)
                        _seleccionar_parafm(popup)
                        _configurar_filtros(popup, fecha_ini, fecha_fin)
                        raw_path = output_dir / f"parafm_{hoy.isoformat()}.raw.xls"
                        _exportar_excel(popup, raw_path)
                    finally:
                        browser.close()

            output_path = _verificar_y_convertir(raw_path, output_path)
            logger.info(f"[parafm] Excel guardado en {output_path}")
            return output_path

        except Exception as exc:
            ultimo_error = exc
            logger.warning(f"[parafm] Intento {intento}/{MAX_INTENTOS} falló: {exc}")

    raise RuntimeError(
        f"SIGAD ParaFM: los {MAX_INTENTOS} intentos fallaron. "
        f"Último error: {ultimo_error}"
    )


# ─── helpers privados ────────────────────────────────────────────────────────

def _login(page, user: str, pwd: str) -> None:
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
    logger.info("[parafm] Login exitoso")

    for i in range(120):
        time.sleep(1)
        frames_activos = [f.name for f in page.frames if f.name]
        if "frmMenuLateral" in frames_activos:
            logger.info(f"[parafm] frmMenuLateral OK en {i + 1}s")
            return
        if i == 59 and len(page.frames) >= 2 and not frames_activos:
            all_frames = [(f.name, f.url[:60]) for f in page.frames]
            logger.warning(
                f"[parafm] Stuck a 60s: {len(page.frames)} frames sin nombre "
                f"— {all_frames}. Abandonando intento."
            )
            raise RuntimeError(
                "frmMenuLateral atascado: 60s con todos los frames sin nombre"
            )
    raise RuntimeError("frmMenuLateral no disponible después de 120s post-login")


def _abrir_reporte_configurable(page, context):
    menu_frame = next((f for f in page.frames if f.name == "frmMenuLateral"), None)
    if not menu_frame:
        raise RuntimeError("No se encontró el frame frmMenuLateral")

    with context.expect_page() as popup_info:
        menu_frame.evaluate(
            "DisplayNew('../../Aduanero/Informes/ReporteConfigurable.jsp','PAGOSUC')"
        )

    popup = popup_info.value
    try:
        popup.wait_for_load_state("load", timeout=30000)
    except Exception:
        pass

    for _ in range(20):
        time.sleep(1)
        t = popup.title()
        if t and "LISTADO" in t.upper() and "Loading" not in t:
            break
    t = popup.title()
    if not t or "LISTADO" not in t.upper() or "Loading" in t:
        raise RuntimeError(f"Popup ReporteConfigurable no cargó (title={t!r})")
    logger.info(f"[parafm] Popup abierto: {t}")
    return popup


def _seleccionar_parafm(popup) -> None:
    """Selecciona el guardado 'ParaFM' del dropdown GUARDADOS."""
    popup.wait_for_selector("select[name='reportes_usuario']", timeout=15000)

    opts = popup.eval_on_selector(
        "select[name='reportes_usuario']",
        "el => Array.from(el.options).map(o => ({v: o.value, t: o.text.trim()}))"
    )
    parafm_opt = next(
        (o for o in opts if o.get("t", "").strip().upper() == NOMBRE_GUARDADO.upper()),
        None
    )

    if parafm_opt is None:
        nombres = [o.get("t", "") for o in opts]
        raise RuntimeError(
            f"El guardado '{NOMBRE_GUARDADO}' no fue encontrado en el dropdown GUARDADOS "
            f"del Listado Selectivo de SIGAD. "
            f"Opciones disponibles: {nombres}. "
            f"Acción requerida: que Pecas configure el guardado con el nombre exacto "
            f"'{NOMBRE_GUARDADO}' en el Listado Selectivo."
        )

    popup.select_option("select[name='reportes_usuario']", value=parafm_opt["v"])
    popup.evaluate("creaCamposGuardados(document.Form1.reportes_usuario)")
    time.sleep(1)

    n_campos = popup.eval_on_selector(
        "select[name='campo_sel']",
        "el => el.options.length"
    )
    if n_campos == 0:
        raise RuntimeError(
            f"creaCamposGuardados() no cargó ningún campo para '{NOMBRE_GUARDADO}'"
        )
    logger.info(f"[parafm] '{NOMBRE_GUARDADO}' cargado: {n_campos} campos")


def _configurar_filtros(popup, desde: date, hasta: date) -> None:
    """Configura OPERACION=AMBAS, Filtrar por=FECHA RECEPCION, y fechas."""
    # OPERACION: tipo[2] = AMBAS (value="2")
    popup.evaluate("document.Form1.tipo[2].checked = true; verFiltro()")

    # FILTRAR POR: tipoImp[0] = FECHA DE RECEPCION (value="0", default)
    popup.evaluate("document.Form1.tipoImp[0].checked = true; verFiltro()")

    popup.fill("input[name='fechaini']", desde.strftime("%d/%m/%Y"))
    popup.fill("input[name='fechafin']", hasta.strftime("%d/%m/%Y"))

    logger.info(
        f"[parafm] Filtros OK: AMBAS / FECHA DE RECEPCION / "
        f"{desde.strftime('%d-%m-%Y')} → {hasta.strftime('%d-%m-%Y')}"
    )


def _exportar_excel(popup, output_path: Path) -> None:
    popup.on("dialog", lambda d: d.accept())
    popup.evaluate("document.Form1.target = '_self'")

    with popup.expect_download(timeout=120000) as dl_info:
        popup.evaluate("enviarCampos()")

    dl = dl_info.value
    dl.save_as(str(output_path))
    logger.info(
        f"[parafm] Descargado '{dl.suggested_filename}' → {output_path.name} "
        f"({output_path.stat().st_size:,} bytes)"
    )


def _verificar_y_convertir(raw_path: Path, output_path: Path) -> Path:
    """
    Verifica si el archivo descargado es XLSX real (ZIP válido).
    Si no lo es (CDFV2 .xls binario), lo convierte a XLSX real con
    xlrd+openpyxl sin modificar ningún dato, columna ni fila.
    Si ya es XLSX válido, simplemente lo renombra/mueve a output_path.
    """
    es_xlsx_real = False
    try:
        with zipfile.ZipFile(str(raw_path)) as zf:
            err = zf.testzip()
            if err is None:
                es_xlsx_real = True
            else:
                logger.warning(f"[parafm] ZIP con error en entrada: {err}")
    except zipfile.BadZipFile:
        pass

    if es_xlsx_real:
        raw_path.rename(output_path)
        logger.info(f"[parafm] Formato: XLSX real — sin conversión necesaria")
        _validar_zip(output_path)
        return output_path

    logger.info(
        f"[parafm] Formato: CDFV2 .xls binario — convirtiendo a XLSX real "
        f"(sin modificar datos)"
    )
    _convertir_cdfv2_a_xlsx(raw_path, output_path)
    raw_path.unlink(missing_ok=True)
    _validar_zip(output_path)
    return output_path


def _convertir_cdfv2_a_xlsx(raw_path: Path, output_path: Path) -> None:
    """
    Lee el archivo CDFV2 con xlrd y escribe un XLSX real con openpyxl.
    No se elimina ni reordena ninguna fila, columna ni celda.
    """
    wb_in = xlrd.open_workbook(str(raw_path))
    ws_in = wb_in.sheet_by_index(0)

    wb_out = openpyxl.Workbook()
    ws_out = wb_out.active

    for row_idx in range(ws_in.nrows):
        row_data = []
        for col_idx in range(ws_in.ncols):
            cell = ws_in.cell(row_idx, col_idx)
            if cell.ctype == xlrd.XL_CELL_DATE:
                from xlrd.xldate import xldate_as_datetime
                val = xldate_as_datetime(cell.value, wb_in.datemode)
            elif cell.ctype == xlrd.XL_CELL_BOOLEAN:
                val = bool(cell.value)
            elif cell.ctype == xlrd.XL_CELL_ERROR:
                val = None
            else:
                val = cell.value
            row_data.append(val)
        ws_out.append(row_data)

    wb_out.save(str(output_path))
    logger.info(
        f"[parafm] Conversión CDFV2→XLSX: {ws_in.nrows} filas × {ws_in.ncols} cols "
        f"→ {output_path.name} ({output_path.stat().st_size:,} bytes)"
    )


def _validar_zip(path: Path) -> None:
    with zipfile.ZipFile(str(path)) as zf:
        err = zf.testzip()
        if err:
            raise RuntimeError(f"XLSX resultante tiene ZIP corrupto en: {err}")
    logger.info(f"[parafm] zipfile.testzip() OK → {path.name}")
