"""Linea de comandos: python -m reportes_sigad <comando>."""
import argparse
import json
import logging
import logging.handlers
import os
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

from . import __version__, paths
from . import config as cfgmod
from . import mailer, secretos

DIAS = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
CARPETA_TAREAS = "Reportes Automaticos SIGAD"


def _asegurar_salidas():
    # pythonw.exe (sin consola) deja sys.stdout y sys.stderr en None; librerias como uvicorn fallan con eso.
    for nombre in ("stdout", "stderr"):
        if getattr(sys, nombre) is None:
            setattr(sys, nombre, open(os.devnull, "w", encoding="utf-8"))


def _logging():
    if getattr(_logging, "listo", False):
        return
    _logging.listo = True
    fmt = logging.Formatter("%(asctime)s %(levelname)s:%(name)s:%(message)s")
    raiz = logging.getLogger()
    raiz.setLevel(logging.INFO)
    fh = logging.handlers.RotatingFileHandler(str(paths.logs_dir() / "reportes.log"), maxBytes=1000000, backupCount=5, encoding="utf-8")
    fh.setFormatter(fmt)
    raiz.addHandler(fh)
    if sys.stdout is not None:
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
        sh = logging.StreamHandler(sys.stdout)
        sh.setFormatter(fmt)
        raiz.addHandler(sh)


def _navegadores():
    """Si el programa trae sus propios navegadores (carpeta browsers junto a python), se usan."""
    if "PLAYWRIGHT_BROWSERS_PATH" not in os.environ:
        cand = Path(sys.executable).resolve().parent.parent / "browsers"
        if cand.exists():
            os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(cand)


def _cmd_run(args):
    from . import runner
    if args.reporte == "todos":
        if args.horario:
            return runner.ejecutar_programado(args.horario)
        return runner.ejecutar_todos(args.origen)
    return runner.ejecutar(args.reporte, args.origen)


def _cmd_configurar(args):
    ruta = Path(args.archivo)
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8-sig"))
        cfg = cfgmod.cargar()
        if "remitente" in datos:
            cfg["correo"]["remitente"] = datos["remitente"]
        if "sigad_usuario" in datos:
            cfg["sigad"]["usuario"] = datos["sigad_usuario"]
        for r, txt in (datos.get("destinatarios") or {}).items():
            cfg["reportes"][r]["para"] = txt
        if "avisos" in datos:
            cfg["avisos_falla"]["para"] = datos["avisos"]
        if "soporte_activo" in datos:
            cfg["avisos_falla"]["soporte_activo"] = bool(datos["soporte_activo"])
        cfgmod.guardar(cfg)
        if datos.get("clave_app"):
            secretos.guardar("correo_clave_app", datos["clave_app"])
        if datos.get("sigad_clave"):
            secretos.guardar("sigad_clave", datos["sigad_clave"])
    except (cfgmod.ConfigError, secretos.SecretosError, ValueError, KeyError) as e:
        print("ERROR: " + str(e))
        return 3
    finally:
        try:
            tam = ruta.stat().st_size
            ruta.write_bytes(b"0" * tam)
            ruta.unlink()
        except OSError:
            pass
    print("Configuración guardada.")
    return 0


def _cmd_programar(args):
    from . import tareas
    codigo, mensaje = tareas.programar(args.quitar)
    print(mensaje)
    return codigo


def _cmd_actualizar_tareas(args):
    from . import tareas
    codigo, mensaje = tareas.actualizar()
    print(mensaje)
    return codigo


def _cmd_resumen(args):
    from . import runner
    return runner.enviar_resumen()


def _cmd_cartera(args):
    from . import cartera_sac
    remitente = cfgmod.cargar()["correo"]["remitente"]
    if not remitente:
        print("Primero configure el correo emisor.")
        return 1
    funcion = cartera_sac.ajustar if args.ajustar else cartera_sac.verificar
    estado_, mensaje = funcion(remitente, args.ruta)
    print(mensaje)
    return 0 if estado_ in ("ok", "ajustado") else 1


def _guardar_prueba(texto):
    # El instalador (Inno Setup) lee este archivo con la pagina de codigos ANSI de Windows.
    try:
        (paths.estado_dir() / "ultima_prueba.txt").write_text(texto, encoding="cp1252", errors="replace")
    except OSError:
        pass


def _cmd_probar_correo(args):
    detalle = ""
    if args.enviar:
        try:
            mailer.enviar_prueba()
            texto = "Correo de prueba enviado a " + cfgmod.cargar()["correo"]["remitente"] + ". Revise la bandeja."
            codigo = 0
        except mailer.MailError as e:
            texto, codigo, detalle = e.mensaje_usuario, 1, e.detalle
    else:
        ok, texto, detalle = mailer.probar_login_detallado()
        codigo = 0 if ok else 1
    _guardar_prueba(texto)
    print(texto)
    if args.detalle and detalle:
        print("Detalle técnico: " + detalle)
    return codigo


def _puerto_libre(inicio):
    import socket
    for p in range(inicio, inicio + 20):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", p))
                return p
            except OSError:
                continue
    raise RuntimeError("No hay un puerto libre para el panel.")


def _crear_servidor(app, puerto):
    import uvicorn
    return uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=puerto, log_config=None, log_level="warning", access_log=False))


def _panel_existente(inicio):
    """Devuelve el puerto de un panel ya abierto (para no lanzar uno nuevo cada vez), o None."""
    import urllib.request
    abridor = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for p in range(inicio, inicio + 20):
        try:
            cuerpo = abridor.open("http://127.0.0.1:%d/" % p, timeout=1).read().decode("utf-8", errors="replace")
        except Exception:
            continue
        if "Reportes Automáticos SIGAD" in cuerpo:
            return p
    return None


def _cmd_panel(args):
    from . import panel
    existente = _panel_existente(args.puerto)
    if existente:
        if not args.no_abrir:
            webbrowser.open("http://127.0.0.1:%d/" % existente)
        return 0
    puerto = _puerto_libre(args.puerto)
    app = panel.crear_app()
    if not args.no_abrir:
        threading.Timer(1.5, lambda: webbrowser.open("http://127.0.0.1:%d/" % puerto)).start()
    _crear_servidor(app, puerto).run()
    return 0


def _cmd_olvidar(args):
    import shutil
    for n in secretos.NOMBRES:
        secretos.borrar(n)
    if sys.platform == "win32":
        # keyring de Windows deja entradas con estos nombres en el Administrador de credenciales.
        for destino in ("ReportesAutomaticosSIGAD", "correo_clave_app@ReportesAutomaticosSIGAD", "sigad_clave@ReportesAutomaticosSIGAD"):
            try:
                subprocess.run(["cmdkey", "/delete:" + destino], capture_output=True)
            except OSError:
                pass
    # En Windows un archivo abierto no se puede borrar: se cierra el propio registro de log primero.
    logging.shutdown()
    for h in list(logging.getLogger().handlers):
        logging.getLogger().removeHandler(h)
    shutil.rmtree(str(paths.home()), ignore_errors=True)
    print("Configuración y claves eliminadas.")
    return 0


def _cmd_tracking_ejemplo(args):
    """Prueba el reporte Tracking sin entrar a SIGAD: base ficticia, scrapers y Aduana reales."""
    import pandas as pd
    from . import tracking
    columnas = ["DESPACHO", "CLIENTE CODIGO", "CLIENTE NOMBRE", "ADUANA NOMBRE", "FECHA ETA", "NAVE", "BULTOS DESCRIPCION",
                "COMPANIA TRANSPORTE", "CONOC EMBARQUE EMISOR", "CONOC EMBARQUE NUMERO", "EJECUTIVO NOMBRE",
                "FECHA ACEPTACION", "MERCADERIA DESCRIPCION", "OBSERVACIONES", "SIGLAS CONTENEDOR"]

    def fila(**datos):
        base = {c: None for c in columnas}
        base.update(datos)
        return base

    filas = [
        fila(DESPACHO="9001", **{"ADUANA NOMBRE": "SAN ANTONIO", "FECHA ETA": "2026-11-10", "NAVE": "KOTA TEST", "COMPANIA TRANSPORTE": "PACIFIC INTERNATIONAL LINES", "BULTOS DESCRIPCION": "1 CONTENEDOR ABCD1234567", "EJECUTIVO NOMBRE": "EJEMPLO"}),
        fila(DESPACHO="9002", **{"ADUANA NOMBRE": "VALPARAISO", "FECHA ETA": "2026-11-10", "NAVE": "EVER TEST", "COMPANIA TRANSPORTE": "EVERGREEN", "BULTOS DESCRIPCION": "1 CONTENEDOR EFGH7654321", "EJECUTIVO NOMBRE": "EJEMPLO"}),
        fila(DESPACHO="9003", **{"ADUANA NOMBRE": "SAN ANTONIO", "FECHA ETA": "2026-11-10", "NAVE": "NAVE INEXISTENTE", "EJECUTIVO NOMBRE": "EJEMPLO"}),
    ]
    ruta = paths.descargas_dir() / "parafm_ejemplo.xlsx"
    pd.DataFrame(filas).to_excel(ruta, index=False)
    salida = tracking.procesar_tracking(ruta)
    df = pd.read_excel(salida, dtype=object)
    print("Tracking de ejemplo OK: %s (%d filas)" % (salida, len(df)))
    print(df[["DESPACHO", "NAVE", "Estado ETA", "ETA ACTUALIZADA"]].to_string(index=False))
    print("(Con datos ficticios lo normal es SIN INFORMACIÓN: lo que se prueba es que el flujo corre completo.)")
    return 0


def _cmd_autodiagnostico(args):
    print("Versión: " + __version__)
    print("Python: " + sys.version.split()[0] + " (" + sys.platform + ")")
    print("Datos del usuario: " + str(paths.home()))
    try:
        import keyring
        print("Almacén de claves: " + type(keyring.get_keyring()).__name__)
    except Exception as exc:
        print("Almacén de claves: NO DISPONIBLE (" + str(exc) + ")")
    print("Navegadores: " + os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "(ruta por defecto de Playwright)"))
    cfg = cfgmod.cargar()
    print("Correo emisor configurado: " + ("sí" if cfg["correo"]["remitente"] and secretos.existe("correo_clave_app") else "NO"))
    print("SIGAD configurado: " + ("sí" if cfg["sigad"]["usuario"] and secretos.existe("sigad_clave") else "NO"))
    return 0


def main(argv=None):
    _asegurar_salidas()
    _logging()
    _navegadores()
    p = argparse.ArgumentParser(prog="reportes_sigad", description="Reportes Automáticos SIGAD")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="Ejecuta un reporte")
    r.add_argument("reporte", choices=["parafm", "tracking", "operaciones", "todos"])
    r.add_argument("--origen", default="programada")
    r.add_argument("--horario", default=None, help="Horario HH:MM de la tarea programada que lo invoca")
    r.set_defaults(f=_cmd_run)
    c = sub.add_parser("configurar", help="Carga la configuración desde un archivo JSON (lo usa el instalador)")
    c.add_argument("--archivo", required=True)
    c.set_defaults(f=_cmd_configurar)
    g = sub.add_parser("programar", help="Crea o elimina las tareas programadas de Windows")
    g.add_argument("--quitar", action="store_true")
    g.set_defaults(f=_cmd_programar)
    t = sub.add_parser("probar-correo", help="Prueba el correo emisor")
    t.add_argument("--enviar", action="store_true", help="Envía un correo de prueba al propio emisor")
    t.add_argument("--detalle", action="store_true", help="Muestra el detalle técnico del error (para soporte)")
    t.set_defaults(f=_cmd_probar_correo)
    n = sub.add_parser("panel", help="Abre el panel de estado y configuración")
    n.add_argument("--puerto", type=int, default=8765)
    n.add_argument("--no-abrir", action="store_true")
    n.set_defaults(f=_cmd_panel)
    d = sub.add_parser("autodiagnostico", help="Muestra el estado de la instalación")
    d.set_defaults(f=_cmd_autodiagnostico)
    at = sub.add_parser("actualizar-tareas", help="Vuelve a crear las tareas programadas si la ejecución automática está activa")
    at.set_defaults(f=_cmd_actualizar_tareas)
    rs = sub.add_parser("resumen", help="Envía el resumen diario por correo")
    rs.set_defaults(f=_cmd_resumen)
    cs = sub.add_parser("cartera-sac", help="Verifica (o con --ajustar, corrige) el filtro de remitente de Cartera SAC")
    cs.add_argument("--ajustar", action="store_true")
    cs.add_argument("--ruta", default=None)
    cs.set_defaults(f=_cmd_cartera)
    e = sub.add_parser("tracking-ejemplo", help="Prueba el reporte Tracking con datos ficticios (no entra a SIGAD)")
    e.set_defaults(f=_cmd_tracking_ejemplo)
    o = sub.add_parser("olvidar", help="Elimina la configuración y las claves guardadas")
    o.set_defaults(f=_cmd_olvidar)
    v = sub.add_parser("version")
    v.set_defaults(f=lambda a: print(__version__) or 0)
    args = p.parse_args(argv)
    return args.f(args)
