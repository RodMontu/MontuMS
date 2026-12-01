"""Almacen de claves. En Windows usa el Administrador de credenciales (via keyring);
en macOS el Llavero. El modo archivo existe solo para pruebas y desarrollo
(REPORTES_SIGAD_SECRETOS=archivo)."""
import json
import os
from pathlib import Path

from . import SERVICIO_CREDENCIALES, paths

NOMBRES = ("correo_clave_app", "sigad_clave")


class SecretosError(RuntimeError):
    """No se pudo leer o guardar una clave."""


def _modo_archivo() -> bool:
    return os.environ.get("REPORTES_SIGAD_SECRETOS", "").lower() in ("archivo", "file")


def _archivo() -> Path:
    return paths.home() / "secretos_dev.json"


def _leer_archivo() -> dict:
    p = _archivo()
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def _escribir_archivo(d: dict) -> None:
    p = _archivo()
    p.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(p), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(d, f)
    try:
        os.chmod(str(p), 0o600)
    except OSError:
        pass


def guardar(nombre: str, valor: str) -> None:
    if nombre not in NOMBRES:
        raise SecretosError("Nombre de clave desconocido: " + nombre)
    if _modo_archivo():
        d = _leer_archivo()
        d[nombre] = valor
        _escribir_archivo(d)
        return
    try:
        import keyring
        keyring.set_password(SERVICIO_CREDENCIALES, nombre, valor)
    except Exception as exc:
        raise SecretosError("No se pudo guardar la clave en el almacén seguro de este computador: " + str(exc))


def obtener(nombre: str):
    if _modo_archivo():
        return _leer_archivo().get(nombre)
    try:
        import keyring
        return keyring.get_password(SERVICIO_CREDENCIALES, nombre)
    except Exception as exc:
        raise SecretosError("No se pudo leer la clave del almacén seguro de este computador: " + str(exc))


def existe(nombre: str) -> bool:
    v = obtener(nombre)
    return bool(v)


def borrar(nombre: str) -> None:
    if _modo_archivo():
        d = _leer_archivo()
        d.pop(nombre, None)
        _escribir_archivo(d)
        return
    try:
        import keyring
        keyring.delete_password(SERVICIO_CREDENCIALES, nombre)
    except Exception:
        pass
