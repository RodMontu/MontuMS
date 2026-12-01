"""Ejecutor de reportes: corre el extractor, envia el correo segun el contrato y registra el estado."""
import logging
import os
import time
from datetime import date, datetime, timedelta
from pathlib import Path

from . import config as cfgmod
from . import contrato, estado, mailer, secretos

logger = logging.getLogger("reportes-sigad")

IMPLEMENTADOS = ("parafm", "tracking", "operaciones")
POLITICA_DEFECTO = {"parafm": (8, 60), "tracking": (3, 60), "operaciones": (8, 60)}  # (intentos, espera en segundos)
ORDEN_TODOS = ("parafm", "tracking", "operaciones")  # Tracking reutiliza la descarga de ParaFM: un solo login por horario


class SinReintento(RuntimeError):
    """Falla que no se arregla reintentando (por ejemplo, falta la base que debia descargar ParaFM)."""


# Estado compartido dentro de un mismo proceso (ejecutar todos): la base de SIGAD ya descargada por ParaFM.
_ENTRADA_PARAFM = {"ruta": None, "hora": 0.0, "fallo": False}


def _entrada_parafm_reciente():
    ruta = _ENTRADA_PARAFM.get("ruta")
    if ruta and Path(ruta).exists() and time.time() - _ENTRADA_PARAFM.get("hora", 0.0) < 3 * 3600:
        return Path(ruta)
    return None


def _politica(reporte):
    intentos, espera = POLITICA_DEFECTO[reporte]
    intentos = int(os.environ.get("REPORTES_SIGAD_INTENTOS", intentos))
    espera = float(os.environ.get("REPORTES_SIGAD_ESPERA", espera))
    return max(1, intentos), max(0.0, espera)


def _motivo_amigable(exc):
    texto = str(exc)
    if isinstance(exc, SinReintento):
        return texto
    if isinstance(exc, mailer.MailError):
        return exc.mensaje_usuario
    if "frmMenuLateral" in texto:
        return "SIGAD no respondió: la pantalla principal no terminó de cargar. Es un problema de la plataforma SIGAD."
    if "Login SIGAD fallido" in texto:
        return "SIGAD no aceptó el ingreso. Revise el usuario y la clave de SIGAD en el panel."
    if "lock de sesión" in texto.lower():
        return "Otro proceso estaba usando SIGAD en ese momento."
    return "Ocurrió un error inesperado al descargar el reporte."


def _extraer(reporte):
    """Devuelve (ruta_del_archivo, fecha_inicio, fecha_fin). Un solo intento: los reintentos los maneja ejecutar()."""
    if reporte == "parafm":
        from . import parafm_extractor as pf
        pf.MAX_INTENTOS = 1
        pf.ESPERA_ENTRE_INTENTOS_S = 0
        ini, fin = contrato.rango_parafm()
        return pf.extraer_parafm(), ini, fin
    if reporte == "operaciones":
        from . import operaciones_por_estado_extractor as op
        ini, fin = contrato.rango_operaciones()
        ruta = op.extraer_operaciones_por_estado(ini, fin, agrupado_por=op.AGRUPACION["EJECUTIVO"], tipo_oper=0)
        return ruta, ini, fin
    if reporte == "tracking":
        from . import tracking
        entrada = _entrada_parafm_reciente()
        if entrada is None:
            if _ENTRADA_PARAFM.get("fallo"):
                raise SinReintento("No se pudo descargar la base de datos de SIGAD, que este reporte necesita.")
            entrada = _extraer("parafm")[0]
            _ENTRADA_PARAFM.update(ruta=str(entrada), hora=time.time())
        return tracking.procesar_tracking(entrada), None, None
    raise ValueError("Reporte no implementado: " + str(reporte))


def _mensaje(reporte, ini, fin, ruta):
    if reporte == "parafm":
        return contrato.asunto_parafm(ini, fin), contrato.cuerpo_parafm(ini, fin)
    if reporte == "tracking":
        return contrato.asunto_tracking(Path(ruta).stem), contrato.cuerpo_tracking()
    return contrato.asunto_operaciones(ini, fin), contrato.cuerpo_operaciones(ini, fin)


def _fallar(cfg, reporte, eid, motivo, detalle):
    estado.finalizar(eid, "error", detalle=(motivo + " | " + str(detalle))[:500])
    destinos = cfgmod.destinatarios_avisos(cfg)
    if destinos:
        try:
            asunto, cuerpo = contrato.armar_aviso(reporte, motivo)
            mailer.send_mail(destinos, asunto, cuerpo, cfg=cfg)
        except Exception as exc:
            logger.warning("No se pudo enviar el aviso de falla: %s" % exc)
    else:
        logger.warning("Hay una falla pero no hay destinatarios de avisos configurados.")
    return 1


def ejecutar(reporte, origen="programada"):
    """Ejecuta un reporte completo. Devuelve 0 si se envio, 1 si fallo."""
    if reporte not in IMPLEMENTADOS:
        raise ValueError("Reporte no implementado: " + str(reporte))
    cfg = cfgmod.cargar()
    if not cfg["reportes"][reporte]["activo"]:
        logger.info("Reporte %s desactivado: no se ejecuta." % reporte)
        return 0
    para, cc = cfgmod.destinatarios(cfg, reporte)
    if not para:
        logger.warning("Reporte %s sin destinatarios configurados: no se ejecuta." % reporte)
        return 1
    eid = estado.iniciar(reporte, origen)
    usuario = cfg["sigad"]["usuario"]
    clave = secretos.obtener("sigad_clave")
    if not usuario or not clave:
        return _fallar(cfg, reporte, eid, "Falta configurar el usuario y la clave de SIGAD.", "")
    os.environ["SIGAD_USER"] = usuario
    os.environ["SIGAD_PASS"] = clave

    intentos, espera = _politica(reporte)
    ultimo = None
    resultado = None
    for n in range(1, intentos + 1):
        estado.intento(eid, n, "")
        try:
            resultado = _extraer(reporte)
            break
        except Exception as exc:
            ultimo = exc
            estado.intento(eid, n, contrato.neutralizar(str(exc))[:200])
            logger.warning("%s: intento %d/%d falló: %s" % (reporte, n, intentos, exc))
            if isinstance(exc, SinReintento):
                break
            if n < intentos:
                time.sleep(espera)
    if resultado is None:
        if reporte == "parafm":
            _ENTRADA_PARAFM["fallo"] = True
        return _fallar(cfg, reporte, eid, _motivo_amigable(ultimo), ultimo)

    ruta, ini, fin = resultado
    if reporte == "parafm":
        _ENTRADA_PARAFM.update(ruta=str(ruta), hora=time.time(), fallo=False)
    try:
        asunto, cuerpo = _mensaje(reporte, ini, fin, ruta)
        mid = mailer.send_mail(para, asunto, cuerpo, cc=cc, attachment=str(ruta), cfg=cfg)
    except Exception as exc:
        return _fallar(cfg, reporte, eid, _motivo_amigable(exc), exc)
    estado.finalizar(eid, "ok", message_id=mid, destinatarios=para + cc)
    logger.info("%s enviado a %s (msg_id=%s)" % (reporte, ", ".join(para), mid))
    return 0


def ejecutar_todos(origen="programada"):
    codigo = 0
    _ENTRADA_PARAFM.update(ruta=None, hora=0.0, fallo=False)
    for r in ORDEN_TODOS:
        codigo = max(codigo, ejecutar(r, origen))
    return codigo


def enviar_resumen(fecha=None):
    """Envia por correo lo ocurrido en el dia. Devuelve 0 si se envio (o esta desactivado), 1 si falla."""
    cfg = cfgmod.cargar()
    rd = cfg["resumen_diario"]
    if not rd["activo"]:
        logger.info("Resumen diario desactivado: no se envia.")
        return 0
    para = rd["para"] or cfgmod.destinatarios_avisos(cfg)
    if not para:
        logger.warning("Resumen diario sin destinatarios: no se envia.")
        return 1
    fecha = fecha or date.today()
    dia = datetime(fecha.year, fecha.month, fecha.day)
    filas = []
    for r_ in IMPLEMENTADOS:
        hoy = estado.hoy(r_, dia)
        enviados = [datetime.fromisoformat(x["fin"]).strftime("%H:%M") for x in hoy if x["resultado"] == "ok" and x.get("fin")]
        errores = [x for x in hoy if x["resultado"] == "error"]
        ultimo = next((x["detalle"] for x in reversed(errores) if x.get("detalle")), "")
        filas.append({"reporte": r_, "enviados": enviados, "fallas": len(errores), "ultimo_error": ultimo})
    try:
        asunto, cuerpo = contrato.armar_resumen(fecha, filas)
        mailer.send_mail(para, asunto, cuerpo, cfg=cfg)
    except Exception as exc:
        logger.warning("No se pudo enviar el resumen diario: %s" % exc)
        return 1
    return 0


TOLERANCIA_MIN = 20           # atraso maximo para considerar una ejecucion "a tiempo"
LIMITE_RECUPERACION = "19:00"  # pasada esta hora no se recupera un horario perdido


def decidir_horario(horario, ahora, cfg):
    """Decide si una ejecucion programada debe correr. Devuelve (ejecutar, motivo).

    Si el equipo estaba apagado, Windows dispara juntas las tareas perdidas al encender: solo corre la del horario
    vencido mas reciente (dentro de la ventana de recuperacion); las demas se omiten para no entrar varias veces a SIGAD."""
    if not horario:
        return True, "sin horario"
    if ahora.weekday() not in cfg["dias"]:
        return False, "hoy no es un día de ejecución"
    hh, mm = (int(x) for x in horario.split(":"))
    programado = ahora.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if programado > ahora:
        return False, "disparo atrasado de otro día (el horario de hoy aún no llega)"
    if ahora - programado <= timedelta(minutes=TOLERANCIA_MIN):
        return True, "a tiempo"
    actual = ahora.strftime("%H:%M")
    if [h for h in cfg["horarios"] if horario < h <= actual]:
        return False, "superado por un horario posterior ya vencido"
    if actual > LIMITE_RECUPERACION:
        return False, "fuera de la ventana de recuperación (después de las %s)" % LIMITE_RECUPERACION
    return True, "recuperado tras un atraso"


def ejecutar_programado(horario, ahora=None):
    """Punto de entrada de las tareas programadas: aplica decidir_horario y, si corresponde, ejecuta todos los reportes."""
    cfg = cfgmod.cargar()
    ejecutar_ahora, motivo = decidir_horario(horario, ahora or datetime.now(), cfg)
    if not ejecutar_ahora:
        logger.info("Horario %s omitido: %s." % (horario, motivo))
        return 0
    if motivo != "a tiempo":
        logger.info("Horario %s se ejecuta: %s." % (horario, motivo))
    return ejecutar_todos("programada")

