"""Logica del semaforo de estado del panel (funciones puras, faciles de probar)."""
from datetime import datetime, timedelta


def _hhmm(s):
    h, m = str(s).split(":")
    return int(h), int(m)


def fmt_fecha(iso):
    if not iso:
        return ""
    return datetime.fromisoformat(iso).strftime("%d-%m-%Y %H:%M")


def proxima_ejecucion(cfg, ahora):
    for delta in range(0, 8):
        d = (ahora + timedelta(days=delta)).date()
        if d.weekday() not in cfg["dias"]:
            continue
        for h in sorted(cfg["horarios"]):
            hh, mm = _hhmm(h)
            t = datetime(d.year, d.month, d.day, hh, mm)
            if t > ahora:
                return t
    return None


def evaluar(cfg, reporte, ahora, filas_hoy, ultimo_ok):
    rep = cfg["reportes"][reporte]
    ultimo = ("Último envío: " + fmt_fecha(ultimo_ok["fin"])) if ultimo_ok and ultimo_ok.get("fin") else "Aún no hay envíos registrados."
    if not rep["activo"]:
        return {"color": "gris", "titulo": "Desactivado", "detalle": ultimo}
    if ahora.weekday() not in cfg["dias"]:
        return {"color": "gris", "titulo": "Hoy no corresponde ejecutarlo", "detalle": ultimo}
    oks = [r for r in filas_hoy if r["resultado"] == "ok"]
    if oks:
        hora = datetime.fromisoformat(oks[-1]["fin"]).strftime("%H:%M")
        return {"color": "verde", "titulo": "Enviado hoy a las " + hora, "detalle": ""}
    for r in filas_hoy:
        if r["resultado"] == "en_curso" and ahora - datetime.fromisoformat(r["inicio"]) < timedelta(minutes=90):
            return {"color": "amarillo", "titulo": "En curso: SIGAD está tardando, el sistema reintenta",
                    "detalle": "Intento %d. %s" % (r.get("intentos") or 0, ultimo)}
    primera = min(_hhmm(h) for h in cfg["horarios"]) if cfg["horarios"] else (0, 0)
    inicio_dia = ahora.replace(hour=primera[0], minute=primera[1], second=0, microsecond=0)
    if ahora < inicio_dia:
        return {"color": "gris", "titulo": "Aún no corresponde (primer horario %02d:%02d)" % primera, "detalle": ultimo}
    if any(r["resultado"] in ("error", "en_curso") for r in filas_hoy):
        return {"color": "rojo", "titulo": "Hoy no ha llegado",
                "detalle": ultimo.rstrip(".") + ". El sistema lo vuelve a intentar en el próximo horario."}
    return {"color": "rojo", "titulo": "Hoy no se ha ejecutado",
            "detalle": ultimo.rstrip(".") + ". Revise que el computador esté encendido y con la sesión abierta."}


def resumen_global(items):
    rojos = [i["nombre"] for i in items if i["color"] == "rojo"]
    if rojos:
        return {"color": "rojo", "mensaje": "Atención: hoy no ha llegado " + ", ".join(rojos) + "."}
    if any(i["color"] == "amarillo" for i in items):
        return {"color": "amarillo", "mensaje": "Hay reportes en curso. El sistema está trabajando."}
    if all(i["color"] == "gris" for i in items):
        return {"color": "gris", "mensaje": "No hay ejecuciones esperadas por ahora."}
    return {"color": "verde", "mensaje": "Todo funciona con normalidad."}
