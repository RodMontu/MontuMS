"""Configuración no secreta (destinatarios, horarios, remitente).
Los secretos viven en secretos.py. Todo mensaje de ConfigError esta pensado para
mostrarse tal cual a una persona no tecnica."""
import copy
import json
import os
import re
import tempfile

from . import paths

REPORTES = ("tracking", "parafm", "operaciones")
NOMBRES_REPORTE = {
    "tracking": "Tracking ETA",
    "parafm": "ParaFM",
    "operaciones": "Operaciones x Estado",
}
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}$")
HORA_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")

DEFAULTS = {
    "version": 1,
    "correo": {
        "remitente": "",
        "nombre_visible": "Reportes Automáticos SIGAD",
        "smtp_host": "smtp.gmail.com",
        "smtp_puerto": 587,
        "seguridad": "starttls",
    },
    "sigad": {"usuario": ""},
    "reportes": {r: {"activo": True, "para": [], "cc": []} for r in REPORTES},
    "avisos_falla": {
        "para": [],
        "soporte_activo": False,
        "soporte_direccion": "rodrigo@montuschi.cl",
    },
    "resumen_diario": {"activo": False, "hora": "18:30", "para": []},
    "horarios": ["06:00", "14:00"],
    "dias": [0, 1, 2, 3, 4],
}


class ConfigError(ValueError):
    """Dato de configuracion invalido."""


def normalizar_correos(valor):
    """Acepta lista o texto separado por comas, punto y coma o saltos de linea."""
    if valor is None:
        return []
    partes = re.split(r"[,;\n]+", valor) if isinstance(valor, str) else list(valor)
    salida, malos, vistos = [], [], set()
    for p in partes:
        p = str(p).strip()
        if not p:
            continue
        if not EMAIL_RE.match(p):
            malos.append(p)
            continue
        if p.lower() in vistos:
            continue
        vistos.add(p.lower())
        salida.append(p)
    if malos:
        raise ConfigError("Estas direcciones no parecen correos válidos: " + ", ".join(malos))
    return salida


def _fusionar(base, extra):
    for k, v in extra.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            base[k] = _fusionar(base[k], v)
        else:
            base[k] = v
    return base


def validar(cfg):
    """Devuelve una copia normalizada y completa (agrega claves nuevas con sus valores por defecto)."""
    out = _fusionar(copy.deepcopy(DEFAULTS), copy.deepcopy(cfg))
    c = out["correo"]
    c["remitente"] = str(c.get("remitente") or "").strip()
    if c["remitente"] and not EMAIL_RE.match(c["remitente"]):
        raise ConfigError("El correo emisor no parece una dirección válida: " + c["remitente"])
    try:
        c["smtp_puerto"] = int(c["smtp_puerto"])
    except (TypeError, ValueError):
        raise ConfigError("El puerto del servidor de correo debe ser un número.")
    if not 1 <= c["smtp_puerto"] <= 65535:
        raise ConfigError("El puerto del servidor de correo no es válido.")
    if c["seguridad"] not in ("starttls", "ssl", "none"):
        raise ConfigError("El tipo de seguridad del correo no es válido.")
    out["sigad"]["usuario"] = str(out["sigad"].get("usuario") or "").strip()
    for r in REPORTES:
        rep = out["reportes"][r]
        rep["activo"] = bool(rep.get("activo", True))
        rep["para"] = normalizar_correos(rep.get("para"))
        rep["cc"] = normalizar_correos(rep.get("cc"))
    av = out["avisos_falla"]
    av["para"] = normalizar_correos(av.get("para"))
    av["soporte_activo"] = bool(av.get("soporte_activo", False))
    av["soporte_direccion"] = str(av.get("soporte_direccion") or "").strip()
    if av["soporte_activo"] and not EMAIL_RE.match(av["soporte_direccion"]):
        raise ConfigError("La dirección de soporte no es válida.")
    rd = out["resumen_diario"]
    rd["activo"] = bool(rd.get("activo", False))
    rd["para"] = normalizar_correos(rd.get("para"))
    if not HORA_RE.match(str(rd.get("hora", ""))):
        raise ConfigError("La hora del resumen diario debe tener el formato HH:MM, por ejemplo 18:30.")
    # Los horarios los fija la version del programa (el panel los muestra solo como lectura).
    # Se ignora lo guardado para que una actualizacion reemplace los horarios de versiones anteriores.
    out["horarios"] = list(DEFAULTS["horarios"])
    dias = out["dias"]
    if not all(isinstance(d, int) and 0 <= d <= 6 for d in dias):
        raise ConfigError("Los días de ejecución deben ser números del 0 (lunes) al 6 (domingo).")
    out["dias"] = sorted(set(dias))
    return out


def cargar():
    ruta = paths.config_file()
    if not ruta.exists():
        return validar({})
    try:
        with open(ruta, encoding="utf-8") as f:
            crudo = json.load(f)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ConfigError("El archivo de configuración está dañado. Restaure la copia o vuelva a configurar desde el panel.")
    return validar(crudo)


def guardar(cfg):
    valido = validar(cfg)
    ruta = paths.config_file()
    fd, tmp = tempfile.mkstemp(dir=str(ruta.parent), prefix="config-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(valido, f, ensure_ascii=False, indent=2)
        os.replace(tmp, ruta)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return valido


def destinatarios(cfg, reporte):
    rep = cfg["reportes"][reporte]
    return list(rep["para"]), list(rep["cc"])


def destinatarios_avisos(cfg):
    lista = list(cfg["avisos_falla"]["para"])
    av = cfg["avisos_falla"]
    if av["soporte_activo"] and av["soporte_direccion"]:
        if av["soporte_direccion"].lower() not in [x.lower() for x in lista]:
            lista.append(av["soporte_direccion"])
    return lista
