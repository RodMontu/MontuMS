"""Contrato de salida de los correos. NO cambiar sin avisar.

La automatizacion Cartera SAC (PC de Gastón) identifica los reportes por remitente, asunto y
cuerpo (busca las palabras ParaFM y Operaciones x Estado). Por eso:
  - asuntos, cuerpos y nombres de adjunto de los reportes reales replican exactamente a serverX;
  - los avisos de falla y el resumen diario NUNCA deben contener esas palabras (ver neutralizar)."""
import re
from datetime import date

PIE = "— Sistema de Tracking ETA (automático)"
PIE_AVISO = "— Reportes Automáticos SIGAD (Montuschi Consultores SpA)"
NOMBRE_AVISO = {
    "tracking": "Tracking ETA",
    "parafm": "Base de datos SIGAD",
    "operaciones": "Operaciones por Estado",
}


def _d(f: date) -> str:
    return f.strftime("%d/%m/%Y")


def rango_parafm(hoy=None):
    """Primer dia de hace 2 meses hasta hoy."""
    hoy = hoy or date.today()
    mes = (hoy.month - 3) % 12 + 1
    anio = hoy.year if hoy.month > 2 else hoy.year - 1
    return date(anio, mes, 1), hoy


def rango_operaciones(hoy=None):
    """Primer dia del mes anterior hasta hoy."""
    hoy = hoy or date.today()
    mes = hoy.month - 1 or 12
    anio = hoy.year if hoy.month > 1 else hoy.year - 1
    return date(anio, mes, 1), hoy


def asunto_parafm(ini, fin):
    return "Reporte ParaFM SIGAD — %s al %s" % (_d(ini), _d(fin))


def cuerpo_parafm(ini, fin):
    return ("Hola,\n\nEl reporte ParaFM de SIGAD está adjunto.\n\n"
            "Período: %s → %s\n\n%s" % (_d(ini), _d(fin), PIE))


def asunto_operaciones(ini, fin):
    return "Reporte Operaciones x Estado — %s al %s" % (_d(ini), _d(fin))


def cuerpo_operaciones(ini, fin):
    return ("Hola,\n\nEl reporte automático de Operaciones por Estado de SIGAD está adjunto.\n\n"
            "Período: %s → %s\n\n%s" % (_d(ini), _d(fin), PIE))


def asunto_tracking(stem):
    return "Tracking automático SIGAD — %s" % stem


def cuerpo_tracking():
    return ("Hola,\n\nEl tracking automático diario de SIGAD terminó de procesarse.\n"
            "El archivo con los resultados está adjunto a este correo.\n\n" + PIE)


def neutralizar(texto) -> str:
    """Quita las palabras que activan el filtro de Cartera SAC."""
    t = str(texto or "")
    t = re.sub(r"(?i)operaciones\s*x\s*estado", "operaciones por estado", t)
    t = re.sub(r"(?i)parafm", "base de datos", t)
    return t


def asunto_aviso(reporte):
    return "⚠ No se pudo generar el reporte «%s» de SIGAD" % NOMBRE_AVISO[reporte]


def cuerpo_aviso(reporte, motivo):
    return ("Hola,\n\nEl reporte automático «%s» no pudo completarse.\n\n"
            "Motivo: %s\n\n"
            "El sistema lo intentará de nuevo en el próximo horario programado. Si el problema continúa, "
            "abra el panel de Reportes Automáticos SIGAD para ver el estado.\n\n%s"
            % (NOMBRE_AVISO[reporte], neutralizar(motivo), PIE_AVISO))


def asunto_resumen(fecha):
    return "Resumen diario de reportes SIGAD — %s" % _d(fecha)


def cuerpo_resumen(fecha, filas):
    """filas: lista de dicts {reporte, enviados:[HH:MM...], fallas:int, ultimo_error:str}."""
    lineas = ["Hola,", "", "Resumen del día %s:" % _d(fecha), ""]
    for f in filas:
        nombre = NOMBRE_AVISO[f["reporte"]]
        env = f.get("enviados") or []
        if env:
            parte = "%d envío(s) (%s)" % (len(env), ", ".join(env))
        else:
            parte = "sin envíos hoy"
        if f.get("fallas"):
            parte += " | %d ejecución(es) sin éxito" % f["fallas"]
        lineas.append("- %s: %s" % (nombre, parte))
        if not env and f.get("ultimo_error"):
            lineas.append("    Último motivo: %s" % neutralizar(f["ultimo_error"]))
    lineas += ["", PIE_AVISO]
    return "\n".join(lineas)


PALABRAS_RESERVADAS = ("parafm", "operaciones x estado")


def verificar_aviso(asunto, cuerpo):
    # Falla de forma cerrada si un aviso contiene palabras que Cartera SAC usa para identificar reportes.
    texto = re.sub(r"\s+", " ", (str(asunto) + " " + str(cuerpo)).lower())
    malas = [p for p in PALABRAS_RESERVADAS if p in texto]
    if malas:
        raise ValueError("El aviso contiene palabras reservadas de los reportes: " + ", ".join(malas))


def armar_aviso(reporte, motivo):
    asunto, cuerpo = asunto_aviso(reporte), cuerpo_aviso(reporte, motivo)
    verificar_aviso(asunto, cuerpo)
    return asunto, cuerpo


def armar_resumen(fecha, filas):
    asunto, cuerpo = asunto_resumen(fecha), cuerpo_resumen(fecha, filas)
    verificar_aviso(asunto, cuerpo)
    return asunto, cuerpo
