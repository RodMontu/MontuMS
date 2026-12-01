from email import message_from_bytes, policy

from reportes_sigad import config, estado, runner, secretos


def _preparar(smtp_sim, activo=True, para="", avisos="av@x.cl"):
    rec, puerto = smtp_sim
    cfg = config.cargar()
    cfg["correo"].update(remitente="emisor@example.com", smtp_host="127.0.0.1", smtp_puerto=puerto, seguridad="none")
    cfg["avisos_falla"]["para"] = avisos
    cfg["resumen_diario"].update(activo=activo, para=para)
    config.guardar(cfg)
    secretos.guardar("correo_clave_app", "clave ok")
    return rec


def test_resumen_cuenta_envios_y_fallas_del_dia_sin_palabras_reservadas(smtp_sim):
    rec = _preparar(smtp_sim)
    i = estado.iniciar("parafm")
    estado.finalizar(i, "ok")
    j = estado.iniciar("operaciones")
    estado.finalizar(j, "error", detalle="SIGAD ParaFM no respondió | Operaciones x Estado")
    assert runner.enviar_resumen() == 0
    m = message_from_bytes(rec.sobres[0].content, policy=policy.default)
    cuerpo = m.get_body().get_content()
    assert m["Subject"].startswith("Resumen diario de reportes SIGAD — ")
    assert rec.sobres[0].rcpt_tos == ["av@x.cl"]
    assert "Base de datos SIGAD: 1 envío(s)" in cuerpo
    assert "Operaciones por Estado: sin envíos hoy | 1 ejecución(es) sin éxito" in cuerpo
    assert "Tracking ETA: sin envíos hoy" in cuerpo
    texto = (m["Subject"] + cuerpo).lower()
    assert "parafm" not in texto and "operaciones x estado" not in texto


def test_resumen_va_a_sus_propios_destinatarios_si_los_hay(smtp_sim):
    rec = _preparar(smtp_sim, para="r@x.cl")
    assert runner.enviar_resumen() == 0
    assert rec.sobres[0].rcpt_tos == ["r@x.cl"]


def test_resumen_desactivado_no_envia(smtp_sim):
    rec = _preparar(smtp_sim, activo=False)
    assert runner.enviar_resumen() == 0
    assert rec.sobres == []


def test_resumen_sin_ningun_destinatario_falla_sin_enviar(smtp_sim):
    rec = _preparar(smtp_sim, avisos="")
    assert runner.enviar_resumen() == 1
    assert rec.sobres == []
