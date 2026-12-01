"""
Normaliza fechas ETA de distintos formatos de sitios de navieras a un
formato unico ISO 8601: YYYY-MM-DD si no trae hora, YYYY-MM-DDTHH:MM:SS
si la trae.
"""
from dateutil import parser as dateutil_parser


def normalizar_fecha(texto):
    """Devuelve la fecha en ISO 8601 (str) o None si no se pudo parsear."""
    if not texto or not str(texto).strip():
        return None
    texto = str(texto).strip()
    try:
        dt = dateutil_parser.parse(texto)
    except (ValueError, OverflowError):
        return None

    trae_hora = any(sep in texto for sep in (":",)) or dt.hour or dt.minute or dt.second
    if trae_hora:
        return dt.strftime("%Y-%m-%dT%H:%M:%S")
    return dt.strftime("%Y-%m-%d")


if __name__ == "__main__":
    ejemplos = [
        "13-Aug-2026 10:00:00",
        "2026/08/27 13:00",
        "AUG-18-2026",
        "2026-08-10 06:23:38",
        "2026-08-14 05:45",
    ]
    for ej in ejemplos:
        print(f"{ej!r:30s} -> {normalizar_fecha(ej)}")
