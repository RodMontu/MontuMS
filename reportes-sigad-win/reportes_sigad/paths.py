"""Carpetas de datos del usuario. Nada se escribe junto al programa instalado."""
import os
import sys
from pathlib import Path


def home() -> Path:
    override = os.environ.get("REPORTES_SIGAD_HOME")
    if override:
        return Path(override)
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
        return base / "ReportesSIGAD"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "ReportesSIGAD"
    base = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local" / "share")))
    return base / "reportes-sigad"


def _sub(nombre: str) -> Path:
    p = home() / nombre
    p.mkdir(parents=True, exist_ok=True)
    return p


def config_dir() -> Path:
    return _sub("config")


def logs_dir() -> Path:
    return _sub("logs")


def descargas_dir() -> Path:
    return _sub("descargas")


def estado_dir() -> Path:
    return _sub("estado")


def config_file() -> Path:
    return config_dir() / "config.json"


def estado_db() -> Path:
    return estado_dir() / "estado.db"


def lock_file() -> Path:
    return estado_dir() / "sesion_sigad.lock"
