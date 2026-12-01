"""Envio de correo por SMTP (Gmail / Google Workspace con contrasena de aplicacion).
Los mensajes de MailError.mensaje_usuario estan pensados para mostrarse a una persona no tecnica."""
import email.policy
import logging
import mimetypes
import os
import smtplib
import socket
import ssl
import time
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid
from pathlib import Path

from . import config as cfgmod
from . import secretos

logger = logging.getLogger("reportes-sigad.correo")

MIME_FIJOS = {
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".xls": "application/vnd.ms-excel",
    ".csv": "text/csv",
    ".pdf": "application/pdf",
    ".txt": "text/plain",
    ".zip": "application/zip",
}


class MailError(RuntimeError):
    def __init__(self, mensaje_usuario, detalle="", reintentable=False):
        super().__init__(mensaje_usuario + ((" | " + detalle) if detalle else ""))
        self.mensaje_usuario = mensaje_usuario
        self.detalle = detalle
        self.reintentable = reintentable


def _timeout() -> float:
    return float(os.environ.get("REPORTES_SIGAD_SMTP_TIMEOUT", "30"))


def _reintentos() -> int:
    return max(1, int(os.environ.get("REPORTES_SIGAD_SMTP_REINTENTOS", "3")))


def _esperas():
    crudo = os.environ.get("REPORTES_SIGAD_SMTP_ESPERAS", "3,8")
    return [float(x) for x in crudo.split(",") if x.strip()] or [3.0]


def _conectar(c):
    host, puerto, seg = c["smtp_host"], int(c["smtp_puerto"]), c["seguridad"]
    if seg == "ssl":
        return smtplib.SMTP_SSL(host, puerto, timeout=_timeout(), context=ssl.create_default_context())
    s = smtplib.SMTP(host, puerto, timeout=_timeout())
    if seg == "starttls":
        s.ehlo()
        s.starttls(context=ssl.create_default_context())
        s.ehlo()
    return s


def _texto_servidor(exc) -> str:
    err = getattr(exc, "smtp_error", b"")
    if isinstance(err, bytes):
        err = err.decode("utf-8", errors="replace")
    return str(err)


def _traducir(exc, remitente: str) -> MailError:
    detalle = repr(exc)
    if isinstance(exc, smtplib.SMTPAuthenticationError):
        return MailError(
            "Google no aceptó la contraseña de aplicación de %s. Revise que sea la clave de 16 letras creada "
            "para esta cuenta, que la verificación en 2 pasos siga activa y que la contraseña de la cuenta "
            "no se haya cambiado después." % remitente, detalle, False)
    if isinstance(exc, ssl.SSLError):
        return MailError(
            "No se pudo abrir una conexión segura con el servidor de correo. Revise que la fecha y la hora "
            "del computador estén correctas.", detalle, False)
    if isinstance(exc, smtplib.SMTPRecipientsRefused):
        return MailError("El servidor de correo rechazó una o más direcciones de destino. Revise los destinatarios.", detalle, False)
    if isinstance(exc, smtplib.SMTPResponseException):
        codigo = int(exc.smtp_code)
        low = _texto_servidor(exc).lower()
        if codigo == 552 or "5.3.4" in low or "message size" in low:
            return MailError("El archivo adjunto es demasiado grande para el servidor de correo.", detalle, False)
        if "5.4.5" in low or "quota" in low or "daily" in low:
            return MailError("Se alcanzó el límite diario de envíos de la cuenta de correo. Se reintentará más tarde.", detalle, False)
        if 400 <= codigo < 500:
            return MailError("El servidor de correo no pudo atender el envío en este momento.", detalle, True)
        return MailError("El servidor de correo rechazó el envío: " + _texto_servidor(exc)[:200], detalle, False)
    if isinstance(exc, (smtplib.SMTPServerDisconnected, socket.timeout, TimeoutError, OSError)):
        return MailError(
            "No hay conexión con el servidor de correo. Revise la conexión a internet del computador.", detalle, True)
    return MailError("No se pudo enviar el correo por un error inesperado.", detalle, False)


def _login(s, remitente, clave):
    """Autentica. Gmail suele CORTAR la conexion (en vez de responder 535) cuando la clave es invalida."""
    try:
        s.login(remitente, clave)
    except smtplib.SMTPServerDisconnected as exc:
        raise MailError(
            "Google cerró la conexión al validar la contraseña de aplicación. Casi siempre significa que la "
            "contraseña es incorrecta o que hubo varios intentos fallidos seguidos: revise la clave y espere "
            "unos minutos antes de probar de nuevo.", repr(exc), False) from exc


def _credenciales(cfg):
    c = cfg["correo"]
    remitente = c["remitente"]
    clave = secretos.obtener("correo_clave_app")
    if not remitente or not clave:
        raise MailError("Falta configurar el correo emisor (dirección y contraseña de aplicación).")
    # Google muestra la clave en grupos de 4 letras separados por espacios.
    return remitente, clave.replace(" ", "")


def send_mail(to, subject, body, cc=None, attachment=None, cfg=None):
    """Envia un correo y devuelve su Message-ID. to y cc: texto con comas o lista."""
    cfg = cfgmod.cargar() if cfg is None else cfgmod.validar(cfg)
    c = cfg["correo"]
    remitente, clave = _credenciales(cfg)
    para = cfgmod.normalizar_correos(to)
    copia = cfgmod.normalizar_correos(cc)
    if not para:
        raise MailError("El correo no tiene destinatarios.")
    msg = EmailMessage(policy=email.policy.SMTP)
    msg["From"] = formataddr((c.get("nombre_visible") or "", remitente))
    msg["To"] = ", ".join(para)
    if copia:
        msg["Cc"] = ", ".join(copia)
    msg["Subject"] = subject
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=remitente.split("@")[-1])
    msg.set_content(body, charset="utf-8")
    if attachment:
        ruta = Path(attachment)
        mime = MIME_FIJOS.get(ruta.suffix.lower()) or mimetypes.guess_type(str(ruta))[0] or "application/octet-stream"
        tipo, sub = mime.split("/", 1)
        msg.add_attachment(ruta.read_bytes(), maintype=tipo, subtype=sub, filename=ruta.name)
    todos, vistos = [], set()
    for d in para + copia:
        if d.lower() not in vistos:
            vistos.add(d.lower())
            todos.append(d)

    esperas, ultimo = _esperas(), None
    for n in range(1, _reintentos() + 1):
        try:
            s = _conectar(c)
            try:
                _login(s, remitente, clave)
                s.send_message(msg, from_addr=remitente, to_addrs=todos)
            finally:
                try:
                    s.quit()
                except Exception:
                    pass
            return msg["Message-ID"]
        except MailError:
            raise
        except Exception as exc:
            ultimo = _traducir(exc, remitente)
            if not ultimo.reintentable or n >= _reintentos():
                logger.warning("El envio fallo: %s" % ultimo.detalle)
                raise ultimo from exc
            espera = esperas[min(n - 1, len(esperas) - 1)]
            logger.warning("Envio fallo (intento %d): %s. Reintento en %.0fs" % (n, ultimo.detalle, espera))
            time.sleep(espera)
    raise ultimo


def probar_login_detallado(cfg=None):
    """Prueba conexion y login SIN enviar correo. Devuelve (ok, mensaje_para_el_usuario, detalle_tecnico)."""
    cfg = cfgmod.cargar() if cfg is None else cfgmod.validar(cfg)
    try:
        remitente, clave = _credenciales(cfg)
        s = _conectar(cfg["correo"])
        try:
            _login(s, remitente, clave)
        finally:
            try:
                s.quit()
            except Exception:
                pass
        return True, "La cuenta de correo funciona correctamente.", ""
    except MailError as e:
        if e.detalle:
            logger.warning("La prueba del correo fallo: %s" % e.detalle)
        return False, e.mensaje_usuario, e.detalle
    except Exception as exc:
        err = _traducir(exc, cfg["correo"]["remitente"])
        logger.warning("La prueba del correo fallo: %s" % err.detalle)
        return False, err.mensaje_usuario, err.detalle


def probar_login(cfg=None):
    ok, mensaje, _ = probar_login_detallado(cfg)
    return ok, mensaje


def enviar_prueba(destino=None, cfg=None):
    cfg = cfgmod.cargar() if cfg is None else cfgmod.validar(cfg)
    destino = destino or cfg["correo"]["remitente"]
    return send_mail(
        to=destino,
        subject="Correo de prueba — Reportes Automáticos SIGAD",
        body=("Hola,\n\nEste es un correo de prueba. Si lo está leyendo, el envío de correos "
              "funciona correctamente.\n\n— Reportes Automáticos SIGAD (Montuschi Consultores SpA)"),
        cfg=cfg,
    )
