"""Verificacion (y ajuste opcional, con respaldo) del filtro de remitente de Cartera SAC.

Cartera SAC (automatizacion del PC de la Agencia) identifica los reportes por el remitente del correo. Si el
remitente cambia y su filtro no se actualiza, deja de leer los reportes sin avisar."""
import ast
import re
import shutil
from datetime import datetime
from pathlib import Path

RUTA_DEFECTO = Path(r"C:\Automatizaciones\cartera-sac\config.py")
ANTIGUO = "descargasigad@agenciapizarro.cl"


def _leer(ruta):
    for codificacion in ("utf-8", "cp1252"):
        try:
            return ruta.read_text(encoding=codificacion), codificacion
        except UnicodeDecodeError:
            continue
    raise ValueError("No se pudo leer el archivo")


def verificar(remitente, ruta=None):
    """Devuelve (estado, mensaje); estado: ok, falta o no_encontrado."""
    ruta = Path(ruta) if ruta else RUTA_DEFECTO
    if not ruta.exists():
        return "no_encontrado", "No se encontró Cartera SAC en %s. Si está en otra carpeta, pida a Montuschi Consultores que la verifique." % ruta
    texto, _ = _leer(ruta)
    if remitente.lower() in texto.lower():
        return "ok", "Cartera SAC ya reconoce el correo emisor %s." % remitente
    return "falta", ("Cartera SAC NO reconoce el correo emisor %s: dejará de leer los reportes sin avisar. "
                     "Use «Corregir Cartera SAC» o siga la guía para agregarlo a mano." % remitente)


def ajustar(remitente, ruta=None):
    """Agrega el remitente a los filtros FROM de Cartera SAC. Seguro: respaldo previo, patron exacto y sintaxis validada.
    Devuelve (estado, mensaje); estado: ok, ajustado, manual o no_encontrado."""
    ruta = Path(ruta) if ruta else RUTA_DEFECTO
    estado, mensaje = verificar(remitente, ruta)
    if estado != "falta":
        return estado, mensaje
    texto, codificacion = _leer(ruta)
    patron = re.compile(r'FROM (\\?")' + re.escape(ANTIGUO) + r'(\\?")\)')
    if not patron.search(texto):
        return "manual", ("No reconozco el formato del filtro de Cartera SAC, así que no lo modifiqué para no dañarlo. "
                          "Agregue el correo emisor a mano siguiendo la guía.")
    nuevo = patron.sub(lambda m: "(OR FROM %s%s%s FROM %s%s%s))" % (m.group(1), ANTIGUO, m.group(2), m.group(1), remitente, m.group(2)), texto)
    try:
        ast.parse(nuevo)
    except SyntaxError:
        return "manual", "El cambio habría dejado un archivo inválido, así que no lo apliqué. Agregue el correo emisor a mano siguiendo la guía."
    respaldo = ruta.with_name(ruta.name + ".bak_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
    shutil.copy2(str(ruta), str(respaldo))
    ruta.write_text(nuevo, encoding=codificacion)
    return "ajustado", "Listo: Cartera SAC ahora reconoce %s. Respaldo del archivo original: %s" % (remitente, respaldo.name)
