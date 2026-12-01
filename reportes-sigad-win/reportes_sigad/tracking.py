"""Reporte Tracking ETA (portado desde serverX: app.py).

La logica de negocio (cascada de navieras, manifiesto de Aduana, Estado ETA) se extrajo SIN cambios de
app.py. Solo se parcharon los puntos de contacto con el servidor web, la base de datos de trabajos y el
correo: aqui las fallas se propagan como excepciones y el ejecutor (runner.py) decide reintentos y avisos."""
import logging
import re
import threading
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd

from . import aduana_manifiesto, paths
from .normalizar_fecha import normalizar_fecha
from .scrapers import cosco, evergreen, one_line, pil, yang_ming

logger = logging.getLogger("eta-tracking")


class _SinBaseDeDatos:
    """En serverX el avance de cada trabajo se guardaba en SQLite para la pagina web. Aqui no hay pagina:
    cualquier llamada db.* es un no-op."""

    def __getattr__(self, nombre):
        return lambda *args, **kwargs: None


db = _SinBaseDeDatos()
_db_lock = threading.Lock()



NAVIERAS = {
    "PACIFIC INTERNATIONAL LINES": pil,
    "YANG MING": yang_ming,
    "EVERGREEN": evergreen,
    "OCEAN NETWORK EXPRESS": one_line,
    "COSCO SHIPPING LINES": cosco,
}


COL_BULTOS      = "BULTOS DESCRIPCION"


COL_NAVIERA     = "COMPANIA TRANSPORTE"


COL_SIGLAS_CONT = "SIGLAS CONTENEDOR"


COL_VIA_TRANS   = "Nombre Via Trans."


COL_ADUANA      = "ADUANA NOMBRE"


ADUANA_PUERTO_CODES = {
    "SAN ANTONIO": "906",
    "VALPARAISO":  "905",
}


RE_CONTENEDOR = re.compile(r"([A-Z]{4})\s?(\d{6})-?(\d)", re.IGNORECASE)


_NAVE_PATTERNS = [
    ("PACIFIC INTERNATIONAL LINES", ["PIL", "KOTA"]),
    ("YANG MING",                   ["YANG MING", "YM "]),
    ("EVERGREEN",                   ["EVER"]),
    ("OCEAN NETWORK EXPRESS",       ["ONE ", "OCEAN NETWORK"]),
    ("COSCO SHIPPING LINES",        ["COSCO", "CSCL"]),
]


def _detectar_naviera(texto_naviera: str):
    if not texto_naviera:
        return None
    texto = str(texto_naviera).upper()
    for nombre, modulo in NAVIERAS.items():
        if nombre in texto:
            return nombre, modulo
    return None


def _detectar_naviera_por_nave(texto_nave: str):
    """Fallback: detecta la naviera buscando patrones en el nombre de la nave.
    Retorna (nombre_naviera, modulo) o None si no hay match."""
    if not texto_nave:
        return None
    texto = str(texto_nave).strip().upper()
    for nombre_naviera, patrones in _NAVE_PATTERNS:
        if any(p in texto for p in patrones):
            modulo = NAVIERAS.get(nombre_naviera)
            if modulo:
                return nombre_naviera, modulo
    return None


def _es_no_maritima(valor_via_trans) -> bool:
    """True si el valor indica modo claramente NO marítimo (AEREA, CARRET/TER, etc.).
    False si es MARITIMA o si el campo está vacío/blank (beneficio de la duda:
    despachos sin dato aún no se excluyen)."""
    if valor_via_trans is None:
        return False
    s = str(valor_via_trans).strip().upper()
    if not s:
        return False
    return "MARIT" not in s


def _es_maritimo_aduana(aduana_nombre) -> bool:
    """True si la aduana es SAN ANTONIO o VALPARAISO (con .strip() para cubrir espacios sobrantes)."""
    return str(aduana_nombre).strip().upper() in ADUANA_PUERTO_CODES


def _puerto_code_desde_aduana(aduana_nombre) -> str:
    """Retorna el código de puerto para Aduana.cl a partir del campo ADUANA NOMBRE."""
    return ADUANA_PUERTO_CODES.get(str(aduana_nombre).strip().upper(), "906")


def _variantes_contenedor(contenedor: str) -> list:
    """Genera hasta 3 variantes de formato para un contenedor ISO 6346.

    Ejemplo: 'MRSU1103416' (el que produce la regex actual) genera:
      1. 'MRSU110341-6'  — con guión antes del dígito verificador
      2. 'MRSU1103416'   — sin guión (formato actual)
      3. 'MRSU110341'    — sin guión y sin dígito verificador

    Si el contenedor no tiene formato 4L+6D+1D, retorna solo el original.
    Se prueban en ese orden hasta encontrar resultado.
    """
    m = re.match(r'^([A-Z]{4})(\d{6})(\d)$', contenedor.strip().upper())
    if not m:
        return [contenedor]
    letras, seis, digito = m.group(1), m.group(2), m.group(3)
    return [
        f"{letras}{seis}-{digito}",
        f"{letras}{seis}{digito}",
        f"{letras}{seis}",
    ]


def _extraer_contenedores(texto_bultos: str):
    if not texto_bultos:
        return []
    contenedores = []
    for m in RE_CONTENEDOR.finditer(str(texto_bultos)):
        contenedores.append(f"{m.group(1).upper()}{m.group(2)}{m.group(3)}")
    return contenedores


def _construir_tareas(df: pd.DataFrame):
    """Devuelve lista de tareas [(fila_idx, contenedor, nombre_naviera, modulo, fuente), ...]
    solo para filas cuya naviera tiene scraper y que tienen al menos un contenedor.

    Fuente por contenedor:
      'siglas'  → SIGLAS CONTENEDOR tenía valor directo (ya limpio)
      'regex'   → extraído por regex de BULTOS DESCRIPCION

    Lógica de contenedor (nueva desde reporte "Reporte SAC"):
      Si SIGLAS CONTENEDOR tiene valor → usarlo directo (ya viene limpio).
      Si está vacío → aplicar regex sobre BULTOS DESCRIPCION (puede devolver
      más de un contenedor por fila, igual que el comportamiento anterior).
    """
    tareas = []
    tiene_siglas = COL_SIGLAS_CONT in df.columns
    for idx, fila in df.iterrows():
        detectado = _detectar_naviera(fila.get(COL_NAVIERA))
        if detectado is None:
            continue
        nombre_naviera, modulo = detectado

        siglas_val = ""
        if tiene_siglas:
            v = fila.get(COL_SIGLAS_CONT)
            if not pd.isna(v) and str(v).strip():
                siglas_val = str(v).strip().upper()

        if siglas_val:
            tareas.append((idx, siglas_val, nombre_naviera, modulo, "siglas"))
        else:
            for contenedor in _extraer_contenedores(fila.get(COL_BULTOS)):
                tareas.append((idx, contenedor, nombre_naviera, modulo, "regex"))
    return tareas


def _ejecutar_scrapers(df: pd.DataFrame, tareas: list, job_id: str | None = None) -> pd.DataFrame:
    """
    Corre los scrapers sobre `tareas` y devuelve `df` con las columnas de tracking.

    Las tareas se agrupan por naviera y cada grupo se procesa en su propio hilo
    (5 workers, uno por naviera). Dentro de cada hilo el scraping sigue siendo
    secuencial (no se lanzan requests simultáneos contra el mismo sitio).

    Si `job_id` es None los contadores de DB no se actualizan (flujo SIGAD sin
    job HTTP). Si `job_id` no es None, llama a db.incrementar_procesados por
    cada tarea, protegido con _db_lock para evitar escrituras simultáneas a SQLite.

    La columna Tracking_Nave_Coincide compara la nave del scraper contra la
    columna 'Nave' del DataFrame si esta existe (sólo en el flujo SIGAD).
    """
    tiene_col_nave_sigad = "NAVE" in df.columns

    def _procesar_grupo(grupo: list) -> dict:
        """Procesa secuencialmente las tareas de una naviera y devuelve sus resultados.
        Prueba hasta 3 variantes de formato de contenedor antes de darse por vencido."""
        resultados_locales: dict = {}
        for idx, contenedor, nombre_naviera, modulo, *_ in grupo:
            nave_scraper = None
            eta = None
            variante_usada = contenedor
            try:
                for variante in _variantes_contenedor(contenedor):
                    r = modulo.buscar(variante)
                    if r.get("encontrado"):
                        nave_scraper  = r.get("nave")
                        eta           = normalizar_fecha(r.get("eta"))
                        variante_usada = variante
                        break
            except Exception:
                pass  # un scraper individual fallando no aborta el job

            fecha_consulta = datetime.now(timezone.utc).isoformat()
            resultados_locales.setdefault(idx, []).append(
                (variante_usada, nombre_naviera, nave_scraper or "", eta or "", fecha_consulta)
            )
            if job_id:
                with _db_lock:
                    db.incrementar_procesados(job_id)
        return resultados_locales

    # Agrupar tareas por naviera para distribuirlas entre hilos
    tareas_por_naviera: dict = defaultdict(list)
    for tarea in tareas:
        nombre_naviera = tarea[2]
        tareas_por_naviera[nombre_naviera].append(tarea)

    # 5 workers: uno por naviera, corren simultáneamente entre sí
    resultados_por_fila: dict = {}
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {
            executor.submit(_procesar_grupo, grupo): naviera
            for naviera, grupo in tareas_por_naviera.items()
        }
        for future in as_completed(futures):
            naviera = futures[future]
            try:
                resultado_grupo = future.result()
                for idx, items in resultado_grupo.items():
                    resultados_por_fila.setdefault(idx, []).extend(items)
            except Exception as exc:
                logger.warning(f"[scrapers] Hilo naviera '{naviera}' terminó con error: {exc}")

    col_contenedor = [""] * len(df)
    col_naviera    = [""] * len(df)
    col_nave       = [""] * len(df)
    col_eta        = [""] * len(df)
    col_fecha      = [""] * len(df)
    col_coincide   = ["N-D"] * len(df)

    for pos, idx in enumerate(df.index):
        items = resultados_por_fila.get(idx)
        if not items:
            continue
        # Para Tracking_Contenedor y naviera: reportar todos los intentos
        col_contenedor[pos] = " | ".join(i[0] for i in items)
        col_naviera[pos]    = " | ".join(dict.fromkeys(i[1] for i in items))
        # Para ETA, nave y fecha: solo los items que efectivamente encontraron algo.
        # Si todos fallan, col_eta queda "" → el despacho cae al backup de aduana_manifiesto.
        # (Bug anterior: " | ".join(["","","",""]) producía "| | | |" no-vacío, bloqueando el fallback.)
        found = [i for i in items if i[3]]
        if found:
            col_nave[pos]  = " | ".join(i[2] for i in found)
            col_eta[pos]   = " | ".join(i[3] for i in found)
            col_fecha[pos] = " | ".join(i[4] for i in found)

        if tiene_col_nave_sigad and items:
            nave_sigad = str(df.at[idx, "NAVE"] or "").strip().upper()
            naves_scraper = [i[2].strip().upper() for i in items if i[2]]
            if not nave_sigad or not naves_scraper:
                col_coincide[pos] = "N-D"
            elif any(nave_sigad in ns or ns in nave_sigad for ns in naves_scraper):
                col_coincide[pos] = "Sí"
            else:
                col_coincide[pos] = "No"

    df_salida = df.copy()
    df_salida["Tracking_Contenedor_Consultado"] = col_contenedor
    df_salida["Tracking_Naviera_Detectada"]     = col_naviera
    df_salida["Tracking_Nave_Obtenida"]         = col_nave
    df_salida["ETA ACTUALIZADA"]                = col_eta
    df_salida["Tracking_Fecha_Consulta"]        = col_fecha
    df_salida["Tracking_Nave_Coincide"]         = col_coincide

    return df_salida


def _fecha_a_date(valor):
    """Extrae solo la parte date (año/mes/día) ignorando hora completamente.
    Acepta datetime, pd.Timestamp, o string ISO ('YYYY-MM-DD' o 'YYYY-MM-DDTHH:MM:SS').
    Retorna datetime.date o None."""
    from datetime import date as _date
    if valor is None:
        return None
    if isinstance(valor, _date) and not isinstance(valor, datetime):
        return valor
    if isinstance(valor, (datetime, pd.Timestamp)):
        try:
            return valor.date()
        except Exception:
            return None
    s = str(valor).strip()
    if not s or s.lower() in ("nat", "none", "nan", ""):
        return None
    # Tomar primeros 10 chars: YYYY-MM-DD (descarta la hora si la hay)
    s = s[:10]
    try:
        parts = s.split("-")
        return _date(int(parts[0]), int(parts[1]), int(parts[2]))
    except Exception:
        return None


def _formatear_fecha_salida(valor) -> str:
    """Convierte ISO 'YYYY-MM-DD[T...]' al formato de salida 'DD-MM-YYYY' (sin hora).
    Retorna '' si el valor está vacío. No modifica valores que no sean ISO válido."""
    if not valor:
        return ""
    s = str(valor).strip()
    if not s:
        return ""
    try:
        partes = s[:10].split("-")
        if len(partes) == 3 and len(partes[0]) == 4:
            return f"{partes[2]}-{partes[1]}-{partes[0]}"
    except Exception:
        pass
    return s


def _estado_eta(tracking_eta_str, fecha_eta_sigad) -> str:
    """Compara la ETA encontrada vs Fecha Eta de SIGAD (solo día calendario).
    Retorna: 'MANTIENE', 'ADELANTA', 'RETRASA', o 'SIN INFORMACIÓN'."""
    eta_raw = str(tracking_eta_str).split(" | ")[0].strip() if tracking_eta_str else ""
    fecha_scraper = _fecha_a_date(eta_raw) if eta_raw else None
    fecha_sigad   = _fecha_a_date(fecha_eta_sigad)

    if fecha_scraper is None:
        return "SIN INFORMACIÓN"
    if fecha_sigad is None:
        # ETA encontrada por scraper/aduana, pero SIGAD no tiene fecha de referencia
        return "SIN REF ETA SIGAD"
    if fecha_scraper == fecha_sigad:
        return "MANTIENE"
    if fecha_scraper < fecha_sigad:
        return "ADELANTA"
    return "RETRASA"


def procesar_tracking(excel_sigad, salida_dir=None) -> Path:
    """
    Flujo automático SIGAD con lógica de cascada completa:

    Paso A (filtros): pendientes sin Fecha Aceptación + ADUANA = SAN ANTONIO o VALPARAISO
    Paso B (cascada por despacho):
      (a) Sin BULTOS DESCRIPCION → buscar por nave en aduana_manifiesto
      (b) Con BULTOS DESCRIPCION → scrapers de navieras (3 variantes de contenedor)
          Si falla → cae al camino (a)
    Paso C (optimización aduana): agrupa por (puerto, mes) antes de ejecutar,
           el cache de aduana_manifiesto asegura 1 HTTP por combinación.

    Columnas de salida: ETA ACTUALIZADA, Estado ETA (SIN INFORMACIÓN si no hay dato),
    ordenado por ADUANA NOMBRE luego NAVE.
    """
    job_id = "portable"
    logger.info("[tracking] Procesando %s" % excel_sigad)

    try:
        df = pd.read_excel(excel_sigad, dtype=object)
    except Exception as exc:
        logger.error(f"[sigad-flow] No se pudo leer el Excel descargado: {exc}")
        raise

    if "DESPACHO" in df.columns:
        antes = len(df)
        df = df.drop_duplicates(subset=["DESPACHO"]).reset_index(drop=True)
        logger.info(f"[sigad-flow] Deduplicado: {antes} → {len(df)} filas por DESPACHO")

    if COL_NAVIERA not in df.columns or COL_BULTOS not in df.columns:
        msg = f"El Excel de SIGAD no tiene las columnas esperadas (encontradas: {list(df.columns)})"
        logger.error(f"[sigad-flow] {msg}")
        raise RuntimeError(msg)

    COL_FECHA_ACEPT     = "FECHA ACEPTACION"
    COL_FECHA_ETA_SIGAD = "FECHA ETA"

    def _str_limpio(val) -> str:
        return "" if pd.isna(val) else str(val).strip()

    # ── Filtro 1: pendientes (sin Fecha Aceptación) ──────────────────────────
    if COL_FECHA_ACEPT in df.columns:
        mask_pendientes = df[COL_FECHA_ACEPT].isna()
        n_ya_aceptados  = int((~mask_pendientes).sum())
        n_pendientes    = int(mask_pendientes.sum())
        logger.info(f"[sigad-flow] Filtro acept.: {n_ya_aceptados} ya aceptados, {n_pendientes} pendientes")
        df_pendientes = df[mask_pendientes].copy()
    else:
        logger.warning("[sigad-flow] Columna 'FECHA ACEPTACION' no encontrada — se procesan todos")
        df_pendientes = df.copy()
        n_pendientes  = len(df)
        n_ya_aceptados = 0

    # ── Filtro 2: marítimos (ADUANA NOMBRE = SAN ANTONIO o VALPARAISO) ───────
    if COL_ADUANA in df_pendientes.columns:
        mask_maritima    = df_pendientes[COL_ADUANA].apply(_es_maritimo_aduana)
        n_excl_aduana    = int((~mask_maritima).sum())
        df_maritimos     = df_pendientes[mask_maritima].copy()
        logger.info(
            f"[sigad-flow] Filtro ADUANA: {len(df_maritimos)} marítimos (SAN ANTONIO/VALPARAISO), "
            f"{n_excl_aduana} excluidos (otros puertos/aduanas)"
        )
    else:
        logger.warning("[sigad-flow] Columna 'ADUANA NOMBRE' no encontrada — se procesan todos los pendientes")
        df_maritimos  = df_pendientes.copy()
        n_excl_aduana = 0

    # ── Fallback por nombre de nave (rellenar COMPANIA TRANSPORTE vacía) ──────
    n_rescatados_por_nave = 0
    if "NAVE" in df_maritimos.columns:
        for idx in df_maritimos.index:
            cia_val = _str_limpio(df_maritimos.at[idx, COL_NAVIERA])
            if not cia_val:
                nave_val  = _str_limpio(df_maritimos.at[idx, "NAVE"])
                detectado = _detectar_naviera_por_nave(nave_val)
                if detectado:
                    df_maritimos.at[idx, COL_NAVIERA] = detectado[0]
                    n_rescatados_por_nave += 1

    # ── Separar en dos caminos ────────────────────────────────────────────────
    mask_sin_bultos = df_maritimos[COL_BULTOS].apply(
        lambda v: pd.isna(v) or str(v).strip() == ""
    )
    df_camino_a = df_maritimos[mask_sin_bultos].copy()    # sin bultos → aduana directo
    df_camino_b = df_maritimos[~mask_sin_bultos].copy()   # con bultos → scrapers primero

    logger.info(
        f"[sigad-flow] Cascada: camino_a (sin bultos → aduana)={len(df_camino_a)} | "
        f"camino_b (con bultos → scrapers)={len(df_camino_b)} | "
        f"rescatados_por_nave={n_rescatados_por_nave}"
    )

    # ── Registrar job en DB (total = todos los marítimos pendientes) ──────────
    n_total_job = len(df_maritimos)
    db.crear_job(job_id, total=n_total_job, archivo_entrada=str(excel_sigad))
    db.actualizar_job(job_id, estado="procesando")

    # ── Camino (b): scrapers de navieras ─────────────────────────────────────
    tareas_b = _construir_tareas(df_camino_b)
    n_via_siglas = sum(1 for t in tareas_b if len(t) > 4 and t[4] == "siglas")
    n_via_regex  = sum(1 for t in tareas_b if len(t) > 4 and t[4] == "regex")
    n_sin_enrutar_b = int(df_camino_b[COL_NAVIERA].apply(lambda v: not _str_limpio(v)).sum())

    logger.info(
        f"[sigad-flow] Camino (b): {len(tareas_b)} contenedores a scrapear "
        f"(siglas={n_via_siglas} | regex={n_via_regex} | sin_enrutar={n_sin_enrutar_b})"
    )

    try:
        df_b_resultado = _ejecutar_scrapers(df_camino_b, tareas_b, job_id=job_id)
    except Exception as exc:
        logger.error(f"[sigad-flow] Error en scrapers camino (b): {exc}")
        db.actualizar_job(job_id, estado="interrumpido")
        raise

    # Detectar fallidos: "ETA ACTUALIZADA" vacía → redirigir al camino aduana
    mask_b_ok = df_b_resultado["ETA ACTUALIZADA"].apply(lambda v: bool(str(v).strip()))
    n_b_ok     = int(mask_b_ok.sum())
    n_b_fallo  = len(df_camino_b) - n_b_ok
    logger.info(f"[sigad-flow] Camino (b) resultado: {n_b_ok} encontrados por scraper, {n_b_fallo} fallidos → camino aduana")

    # df_camino_b_fallidos: mismos índices que df_camino_b
    idx_b_fallo = df_b_resultado.index[~mask_b_ok]
    df_b_fallidos = df_camino_b.loc[idx_b_fallo].copy()

    # ── Camino (a) + fallidos (b): aduana_manifiesto ─────────────────────────
    # Optimización del Paso 4c: agrupar por (puerto, mes) antes de ejecutar.
    # El cache de obtener_manifiesto() asegura 1 HTTP por (puerto, año, mes).
    df_para_aduana = pd.concat([df_camino_a, df_b_fallidos])
    logger.info(f"[sigad-flow] Total para aduana_manifiesto: {len(df_para_aduana)} despachos")

    eta_aduana: dict = {}          # idx → str (ETA encontrada o "")
    n_aduana_ok       = 0
    n_aduana_sin_nave = 0
    n_aduana_sin_ref  = 0
    n_aduana_nok      = 0

    for idx, fila in df_para_aduana.iterrows():
        nave = _str_limpio(fila.get("NAVE", ""))
        if not nave or nave.upper() == "NAN":
            eta_aduana[idx] = ""
            n_aduana_sin_nave += 1
            with _db_lock:
                db.incrementar_procesados(job_id)
            continue

        fecha_eta = _fecha_a_date(fila.get(COL_FECHA_ETA_SIGAD))
        if fecha_eta is None:
            n_aduana_sin_ref += 1
            # Decisión de diseño: si FECHA ETA viene vacía, usar el mes actual
            # como referencia para la búsqueda en aduana_manifiesto.
            # Se intenta mes_actual ± 1 igual que la regla estándar.

        puerto_cod = _puerto_code_desde_aduana(fila.get(COL_ADUANA, ""))
        resultado  = aduana_manifiesto.buscar_nave_en_manifiesto(nave, fecha_eta, puerto_cod)

        if resultado["encontrado"]:
            eta_aduana[idx] = resultado["fecha_usar"]
            n_aduana_ok += 1
        else:
            eta_aduana[idx] = ""
            n_aduana_nok += 1

        with _db_lock:
            db.incrementar_procesados(job_id)

    logger.info(
        f"[sigad-flow] Aduana manifiesto: ok={n_aduana_ok} | no_encontrado={n_aduana_nok} | "
        f"sin_nave={n_aduana_sin_nave} | sin_fecha_eta_ref={n_aduana_sin_ref}"
    )

    # ── Construir df_salida combinando ambos caminos ──────────────────────────
    # Parte desde df_maritimos (ya filtrado: solo SAN ANTONIO/VALPARAISO y sin FECHA ACEPTACION).
    # Así el Excel final contiene SOLO filas que cumplen ambas condiciones — sin necesidad de
    # filtrar a mano en Excel.
    df_salida = df_maritimos.copy()
    df_salida["ETA ACTUALIZADA"]                = ""
    df_salida["Estado ETA"]                     = "SIN INFORMACIÓN"
    df_salida["Tracking_Nave_Coincide"]         = "N-D"
    df_salida["Tracking_Naviera_Detectada"]     = ""
    df_salida["Tracking_Contenedor_Consultado"] = ""

    # Poblar resultados del camino (b) exitoso
    for idx in df_b_resultado.index[mask_b_ok]:
        df_salida.at[idx, "ETA ACTUALIZADA"]                = df_b_resultado.at[idx, "ETA ACTUALIZADA"]
        df_salida.at[idx, "Tracking_Nave_Coincide"]         = df_b_resultado.at[idx, "Tracking_Nave_Coincide"]
        df_salida.at[idx, "Tracking_Naviera_Detectada"]     = df_b_resultado.at[idx, "Tracking_Naviera_Detectada"]
        df_salida.at[idx, "Tracking_Contenedor_Consultado"] = df_b_resultado.at[idx, "Tracking_Contenedor_Consultado"]

    # Poblar resultados del camino aduana
    for idx, eta_str in eta_aduana.items():
        df_salida.at[idx, "ETA ACTUALIZADA"] = eta_str

    # ── Calcular Estado ETA ───────────────────────────────────────────────────
    if COL_FECHA_ETA_SIGAD in df_salida.columns:
        df_salida["Estado ETA"] = [
            _estado_eta(df_salida.at[idx, "ETA ACTUALIZADA"], df_salida.at[idx, COL_FECHA_ETA_SIGAD])
            for idx in df_salida.index
        ]
        dist = df_salida["Estado ETA"].value_counts().to_dict()
        logger.info(f"[sigad-flow] Estado ETA: {dist}")
    else:
        logger.warning("[sigad-flow] Columna 'FECHA ETA' no encontrada — Estado ETA omitida")

    # ── Formatear ETA ACTUALIZADA para salida (DD-MM-YYYY, sin hora) ─────────
    # El cálculo de Estado ETA usa la comparación interna sobre el valor ISO;
    # este paso convierte solo el texto visible en el Excel final.
    df_salida["ETA ACTUALIZADA"] = df_salida["ETA ACTUALIZADA"].apply(_formatear_fecha_salida)

    # ── Ordenar por ADUANA NOMBRE, luego NAVE ────────────────────────────────
    cols_orden = [c for c in [COL_ADUANA, "NAVE"] if c in df_salida.columns]
    if cols_orden:
        df_salida = df_salida.sort_values(cols_orden).reset_index(drop=True)

    # ── Resumen y log final ───────────────────────────────────────────────────
    logger.info(
        f"[sigad-flow] RESUMEN — "
        f"total_registros={len(df)} | ya_aceptados={n_ya_aceptados} | "
        f"pendientes={n_pendientes} | excl_aduana={n_excl_aduana} | "
        f"maritimos={len(df_maritimos)} | "
        f"camino_a_directo={len(df_camino_a)} | camino_b={len(df_camino_b)} | "
        f"b_ok_scraper={n_b_ok} | b_fallidos_a_aduana={n_b_fallo} | "
        f"aduana_ok={n_aduana_ok} | aduana_nok={n_aduana_nok} | "
        f"sin_nave={n_aduana_sin_nave} | sin_fecha_eta_ref={n_aduana_sin_ref}"
    )

    # ── Seleccionar y reordenar exactamente las 16 columnas pedidas por Pecas ─
    COLS_SALIDA = [
        "DESPACHO",
        "CLIENTE CODIGO",
        "CLIENTE NOMBRE",
        "ADUANA NOMBRE",
        "FECHA ETA",
        "Estado ETA",
        "ETA ACTUALIZADA",
        "NAVE",
        "BULTOS DESCRIPCION",
        "COMPANIA TRANSPORTE",
        "CONOC EMBARQUE EMISOR",
        "CONOC EMBARQUE NUMERO",
        "EJECUTIVO NOMBRE",
        "FECHA ACEPTACION",
        "MERCADERIA DESCRIPCION",
        "OBSERVACIONES",
    ]
    cols_faltantes = [c for c in COLS_SALIDA if c not in df_salida.columns]
    if cols_faltantes:
        logger.warning(f"[sigad-flow] Columnas faltantes en salida: {cols_faltantes}")
    df_salida = df_salida[[c for c in COLS_SALIDA if c in df_salida.columns]]

    salida_dir = Path(salida_dir) if salida_dir else paths.descargas_dir()
    salida_dir.mkdir(parents=True, exist_ok=True)
    output_path = salida_dir / f"sigad_tracking_{date.today().isoformat()}.xlsx"
    df_salida.to_excel(output_path, index=False, engine="openpyxl")
    logger.info(f"[sigad-flow] Output guardado en {output_path}")

    db.actualizar_job(job_id, estado="listo", archivo_salida=str(output_path))
    return output_path
