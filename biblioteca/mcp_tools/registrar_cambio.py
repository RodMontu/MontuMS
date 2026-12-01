"""Camino de escritura al catalogo de La Biblioteca.
Aurora (la bibliotecaria) fue descartada como agente el 2026-08-25 -- dejo de
funcionar (invocacion colgada sin salida). Desde esa fecha, Miaude escribe
directo en el catalogo. Ningun otro agente ni la futura UI debe llamar a esta
funcion sin autorizacion explicita de Montu."""

import pysqlite3 as sqlite3
from datetime import datetime, timezone

from ._conexion import conectar


def registrar_cambio(
    archivo: str,
    seccion: str,
    resumen: str,
    tags: str,
    tipo: str = "documento",
) -> dict:
    if seccion is None:
        seccion = ""
    try:
        conn = conectar()
    except sqlite3.Error as e:
        return {"error": f"no se pudo conectar a catalogo.db: {e}"}
    try:
        # Convencion: archivo = ruta relativa a MontuMS/ (p. ej. docs/LOG_CAMBIOS_2026.md).
        # Un nombre suelto crea filas huerfanas que limpiar_huerfanos borra al reindexar:
        # si no existe tal cual y existe bajo docs/, se normaliza (guard 2026-10-22).
        if "/" not in archivo:
            tal_cual = conn.execute("SELECT 1 FROM documentos WHERE archivo = ? LIMIT 1", (archivo,)).fetchone()
            bajo_docs = conn.execute("SELECT 1 FROM documentos WHERE archivo = ? LIMIT 1", ("docs/" + archivo,)).fetchone()
            if not tal_cual and bajo_docs:
                archivo = "docs/" + archivo
        conn.execute(
            """
            INSERT INTO documentos (archivo, seccion, resumen, tags, fecha_actualizacion, tipo)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(archivo, seccion) DO UPDATE SET
                resumen = excluded.resumen,
                tags = excluded.tags,
                fecha_actualizacion = excluded.fecha_actualizacion,
                tipo = excluded.tipo
            """,
            (archivo, seccion, resumen, tags, datetime.now(timezone.utc).isoformat(), tipo),
        )
        conn.commit()
        return {"status": "ok", "archivo": archivo}
    except sqlite3.Error as e:
        return {"error": f"error registrando cambio: {e}"}
    finally:
        conn.close()
