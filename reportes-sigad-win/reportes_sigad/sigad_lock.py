"""Candado de sesion SIGAD, portable (Windows, macOS y Linux).

SIGAD permite una sola sesion activa por usuario: si dos flujos hacen login a la vez,
el segundo expulsa al primero. Todo el ciclo login + navegacion + descarga debe
ocurrir dentro de este candado. API compatible con la version de serverX."""
import logging
import sys
import time
from contextlib import contextmanager

from . import paths

logger = logging.getLogger("sigad-lock")


class LockOcupado(RuntimeError):
    """Otro flujo esta usando SIGAD y no se libero a tiempo."""


if sys.platform == "win32":
    import msvcrt

    def _tomar(f) -> bool:
        f.seek(0)
        try:
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            return True
        except OSError:
            return False

    def _soltar(f) -> None:
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
else:
    import fcntl

    def _tomar(f) -> bool:
        try:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            return False

    def _soltar(f) -> None:
        fcntl.flock(f.fileno(), fcntl.LOCK_UN)


@contextmanager
def sigad_session_lock(timeout: float = 600, retry_interval: float = 30):
    ruta = paths.lock_file()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    f = open(ruta, "a+b")
    if ruta.stat().st_size == 0:
        f.write(b"0")
        f.flush()
    limite = time.monotonic() + timeout
    tomado = False
    try:
        while True:
            if _tomar(f):
                tomado = True
                logger.info("[sigad-lock] Lock de sesión SIGAD adquirido")
                break
            restante = limite - time.monotonic()
            if restante <= 0:
                raise LockOcupado(
                    "No se pudo adquirir el lock de sesión SIGAD en %ss: otro flujo está usando SIGAD. "
                    "Se reintentará más tarde." % timeout
                )
            espera = min(retry_interval, restante)
            logger.info("[sigad-lock] Lock ocupado, esperando %.0fs (restante %.0fs)" % (espera, restante))
            time.sleep(espera)
        yield
    finally:
        if tomado:
            try:
                _soltar(f)
                logger.info("[sigad-lock] Lock de sesión SIGAD liberado")
            except Exception:
                pass
        try:
            f.close()
        except Exception:
            pass


sesion_sigad = sigad_session_lock
