"""
Módulo aduana_manifiesto.py — Manifestación Marítima de Aduana Chile
URL: http://comext.aduana.cl:7001/ManifestacionMaritima/

Acceso público sin login. Sin anti-bot. Playwright headless funciona directamente.

Funciones públicas:
  obtener_manifiesto(puerto_code, anho, mes) -> list[dict]
  buscar_nave_en_manifiesto(nave, fecha_eta_referencia, puerto_code) -> dict

Cache en memoria por (puerto_code, anho, mes) — una sola consulta HTTP por
combinación durante toda la corrida. Llamar obtener_manifiesto varias veces
con los mismos parámetros es seguro y no genera tráfico adicional.
"""
import logging
import time
from datetime import date
from difflib import SequenceMatcher

from dateutil import parser as dateutil_parser
from playwright.sync_api import sync_playwright

logger = logging.getLogger("aduana-manifiesto")

BASE_URL = "http://comext.aduana.cl:7001/ManifestacionMaritima/"

# Códigos de puerto para el select#puerto
PUERTO_CODES = {
    "SAN ANTONIO": "906",
    "VALPARAISO":  "905",
}

# Cache en memoria: (puerto_code, anho, mes) -> list[dict]
# Persiste durante toda la ejecución del proceso — no es thread-safe pero
# en la práctica run_sigad_flow() lo llama secuencialmente.
_cache: dict = {}


def obtener_manifiesto(puerto_code: str, anho: int, mes: int) -> list[dict]:
    """Devuelve todas las filas del manifiesto de ingreso para (puerto, año, mes).

    Cada fila es un dict con:
      nave          — nombre de la nave
      fecha_estimado — fecha arribo estimado (string DD/MM/YYYY o vacío)
      fecha_efectivo — fecha arribo efectivo (string DD/MM/YYYY HH:MM o vacío)
      estado        — MODIFICADO | INGRESADO | ANULADO

    Cachea en memoria — una sola petición HTTP por combinación por corrida.
    """
    key = (puerto_code, anho, mes)
    if key in _cache:
        logger.info(f"[aduana] Cache hit: puerto={puerto_code} {anho}/{mes:02d} ({len(_cache[key])} filas)")
        return _cache[key]

    logger.info(f"[aduana] Consultando manifiesto: puerto={puerto_code} {anho}/{mes:02d}")
    try:
        filas = _scrape_manifiesto(puerto_code, anho, mes)
    except Exception as exc:
        logger.error(f"[aduana] Error al consultar manifiesto puerto={puerto_code} {anho}/{mes:02d}: {exc}")
        filas = []

    _cache[key] = filas
    logger.info(f"[aduana] Resultado: {len(filas)} filas para puerto={puerto_code} {anho}/{mes:02d}")
    return filas


def _scrape_manifiesto(puerto_code: str, anho: int, mes: int) -> list[dict]:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1400, "height": 900})
        try:
            page.goto(BASE_URL, timeout=30000, wait_until="networkidle")
            time.sleep(1.5)

            page.select_option("#puerto", value=puerto_code)
            time.sleep(0.3)

            anho_el = page.query_selector("#anho")
            if anho_el:
                anho_el.click(click_count=3)
                anho_el.type(str(anho))
            time.sleep(0.3)

            page.select_option("#mes", value=str(mes))
            time.sleep(0.3)
            page.select_option("#tipo", value="I")
            time.sleep(0.3)

            # El botón correcto es "Filtrar" (no "Buscar", que es para N° Programación)
            for b in page.query_selector_all("input[type=submit], button"):
                val = (b.get_attribute("value") or b.inner_text() or "").strip()
                if "FILTRAR" in val.upper():
                    b.click()
                    break

            page.wait_for_load_state("networkidle", timeout=30000)
            time.sleep(2)

            return _parsear_tabla(page)
        finally:
            browser.close()


def _parsear_tabla(page) -> list[dict]:
    """Lee la tabla de resultados por índice de columna (robusto ante header multinivel con colspan).

    Índices confirmados (0-based):
      [2]  Nombre Nave
      [5]  Fecha Arribo/Zarpe Estimado
      [7]  Arribo/Zarpe Efectivo — Fecha
      [10] Estado (MODIFICADO / INGRESADO / ANULADO)
    """
    filas = []
    tables = page.query_selector_all("table")
    for tbl in tables:
        ths = tbl.query_selector_all("th")
        if not ths:
            continue
        # tr:has(td) excluye las filas de cabecera (que solo tienen <th>)
        data_rows = tbl.query_selector_all("tr:has(td)")
        for row in data_rows:
            tds = row.query_selector_all("td")
            if len(tds) < 11:
                continue
            vals = [td.inner_text().strip() for td in tds]
            if not any(vals):
                continue
            filas.append({
                "nave":            vals[2],
                "fecha_estimado":  vals[5],
                "fecha_efectivo":  vals[7],
                "estado":          vals[10],
            })
        break  # solo la primera tabla con encabezados
    return filas


def buscar_nave_en_manifiesto(
    nave: str,
    fecha_eta_referencia,   # datetime.date | None
    puerto_code: str,
) -> dict:
    """Busca una nave en el manifiesto de Aduana por nombre (búsqueda parcial case-insensitive).

    Estrategia de mes (regla de respaldo):
      1. Busca en el mes de fecha_eta_referencia.
      2. Si no encuentra: reintenta en mes-1 y mes+1.
      3. Si fecha_eta_referencia es None: usa el mes actual como referencia.
         (caso sin FECHA ETA en SIGAD — decisión de diseño: mejor intento razonable
         que dejar sin resultado; se loguea para trazabilidad.)

    Regla efectivo/estimado/ANULADO:
      - Estado MODIFICADO o INGRESADO: usa fecha_efectivo (prioridad).
      - Estado ANULADO: fecha_efectivo vacía (la nave no llegó). Usa fecha_estimado
        como referencia; el campo 'fuente' indica 'estimado_anulado' — no es un error.

    Retorna dict:
      encontrado    bool
      nave          str  — nombre tal cual aparece en Aduana
      fecha_estimado str
      fecha_efectivo str
      estado        str
      fecha_usar    str  — el valor recomendado a guardar como ETA
      fuente        str | None  — 'efectivo', 'estimado', 'estimado_anulado', None
    """
    today = date.today()

    if fecha_eta_referencia is None:
        anho_ref = today.year
        mes_ref  = today.month
        logger.info(f"[aduana] FECHA ETA vacía para nave={nave!r} — usando mes actual {anho_ref}/{mes_ref:02d}")
    else:
        anho_ref = fecha_eta_referencia.year
        mes_ref  = fecha_eta_referencia.month

    nave_upper = str(nave).strip().upper()
    if not nave_upper or nave_upper == "NAN":
        return _no_encontrado(nave)

    # Generar (anho, mes) a intentar: mes_ref primero, luego ±1, luego ±2
    # El rango ±2 captura casos donde la ETA en SIGAD difiere bastante de la
    # fecha real de arribo registrada en aduana.
    meses = []
    for delta in [0, -1, 1, -2, 2]:
        m = mes_ref + delta
        y = anho_ref
        while m < 1:
            m += 12
            y -= 1
        while m > 12:
            m -= 12
            y += 1
        meses.append((y, m))

    for anho, mes in meses:
        filas = obtener_manifiesto(puerto_code, anho, mes)
        for fila in filas:
            nombre_fila = str(fila.get("nave", "")).strip().upper()
            if not nombre_fila:
                continue
            # Coincidencia: substring exacto O similitud fuzzy ≥82%
            # (cubre errores de transcripción: ej. SIGAD "MSC SAMOA" vs aduana "MSC SAMIA")
            fuzzy_ok = SequenceMatcher(None, nave_upper, nombre_fila).ratio() >= 0.82
            if nave_upper in nombre_fila or nombre_fila in nave_upper or fuzzy_ok:
                estado         = str(fila.get("estado", "")).strip().upper()
                fecha_efectivo = _iso(str(fila.get("fecha_efectivo", "")))
                fecha_estimado = _iso(str(fila.get("fecha_estimado", "")))

                if estado == "ANULADO":
                    # Sin fecha efectiva — la nave fue anulada. Usamos estimado como referencia.
                    fecha_usar = fecha_estimado
                    fuente     = "estimado_anulado"
                elif fecha_efectivo:
                    fecha_usar = fecha_efectivo
                    fuente     = "efectivo"
                else:
                    fecha_usar = fecha_estimado
                    fuente     = "estimado"

                logger.info(
                    f"[aduana] Encontrada: nave={fila['nave']!r} estado={estado} "
                    f"efectivo={fecha_efectivo!r} estimado={fecha_estimado!r} → {fecha_usar!r} ({fuente})"
                )
                return {
                    "encontrado":    True,
                    "nave":          fila["nave"],
                    "fecha_estimado": fecha_estimado,
                    "fecha_efectivo": fecha_efectivo,
                    "estado":        estado,
                    "fecha_usar":    fecha_usar,
                    "fuente":        fuente,
                }

    logger.info(f"[aduana] No encontrada: nave={nave!r}")
    return _no_encontrado(nave)


def _iso(texto: str) -> str:
    """Convierte fecha del formato Aduana (DD/MM/YYYY o DD/MM/YYYY HH:MM) a ISO 8601.
    Usa dayfirst=True porque Aduana.cl entrega fechas en formato chileno DD/MM/YYYY.
    Retorna el texto original si no se puede parsear."""
    if not texto or not texto.strip():
        return ""
    try:
        dt = dateutil_parser.parse(texto.strip(), dayfirst=True)
        if ":" in texto:
            return dt.strftime("%Y-%m-%dT%H:%M:%S")
        return dt.strftime("%Y-%m-%d")
    except Exception:
        return texto


def _no_encontrado(nave: str) -> dict:
    return {
        "encontrado":    False,
        "nave":          nave,
        "fecha_estimado": "",
        "fecha_efectivo": "",
        "estado":        "",
        "fecha_usar":    "",
        "fuente":        None,
    }


if __name__ == "__main__":
    import json
    from datetime import date as _date
    logging.basicConfig(level=logging.INFO)
    r = buscar_nave_en_manifiesto("MSC BRANKA", _date(2026, 6, 15), "906")
    print(json.dumps(r, indent=2, ensure_ascii=False))
