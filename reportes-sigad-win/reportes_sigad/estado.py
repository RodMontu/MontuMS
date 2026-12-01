"""Registro local de ejecuciones (SQLite). Lo lee el panel para el semaforo de estado."""
import json
import sqlite3
from datetime import datetime
from contextlib import contextmanager

from . import paths

ESQUEMA = """
CREATE TABLE IF NOT EXISTS ejecuciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reporte TEXT NOT NULL,
    inicio TEXT NOT NULL,
    fin TEXT,
    resultado TEXT NOT NULL,
    intentos INTEGER NOT NULL,
    detalle TEXT,
    message_id TEXT,
    destinatarios TEXT,
    origen TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_ejec_reporte ON ejecuciones(reporte, inicio);
"""


def _ahora() -> str:
    return datetime.now().isoformat(timespec="seconds")


@contextmanager
def _db():
    con = sqlite3.connect(str(paths.estado_db()), timeout=10)
    con.row_factory = sqlite3.Row
    try:
        con.execute("PRAGMA journal_mode=WAL")
        con.executescript(ESQUEMA)
        yield con
        con.commit()
    finally:
        con.close()


def iniciar(reporte: str, origen: str = "programada") -> int:
    with _db() as con:
        cur = con.execute(
            "INSERT INTO ejecuciones (reporte, inicio, resultado, intentos, origen) VALUES (?, ?, ?, ?, ?)",
            (reporte, _ahora(), "en_curso", 0, origen),
        )
        return cur.lastrowid


def intento(id_: int, n: int, detalle: str = "") -> None:
    with _db() as con:
        con.execute("UPDATE ejecuciones SET intentos = ?, detalle = ? WHERE id = ?", (n, detalle, id_))


def finalizar(id_: int, resultado: str, detalle: str = "", message_id=None, destinatarios=None) -> None:
    with _db() as con:
        con.execute(
            "UPDATE ejecuciones SET fin = ?, resultado = ?, detalle = ?, message_id = ?, destinatarios = ? WHERE id = ?",
            (_ahora(), resultado, detalle, message_id, json.dumps(destinatarios or []), id_),
        )


def _fila(r):
    return dict(r) if r is not None else None


def ultima(reporte: str):
    with _db() as con:
        return _fila(con.execute("SELECT * FROM ejecuciones WHERE reporte = ? ORDER BY id DESC LIMIT 1", (reporte,)).fetchone())


def ultimo_ok(reporte: str):
    with _db() as con:
        return _fila(con.execute(
            "SELECT * FROM ejecuciones WHERE reporte = ? AND resultado = ? ORDER BY id DESC LIMIT 1", (reporte, "ok")
        ).fetchone())


def ultimas(reporte: str, n: int = 10):
    with _db() as con:
        return [dict(r) for r in con.execute(
            "SELECT * FROM ejecuciones WHERE reporte = ? ORDER BY id DESC LIMIT ?", (reporte, n)).fetchall()]


def hoy(reporte: str, fecha=None):
    prefijo = (fecha or datetime.now()).strftime("%Y-%m-%d") + "%"
    with _db() as con:
        return [dict(r) for r in con.execute(
            "SELECT * FROM ejecuciones WHERE reporte = ? AND inicio LIKE ? ORDER BY id", (reporte, prefijo)).fetchall()]


def limpiar(dias: int = 90) -> int:
    from datetime import timedelta
    corte = (datetime.now() - timedelta(days=dias)).isoformat(timespec="seconds")
    with _db() as con:
        return con.execute("DELETE FROM ejecuciones WHERE inicio < ?", (corte,)).rowcount
