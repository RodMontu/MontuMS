from reportes_sigad import estado


def test_flujo_completo(home):
    i = estado.iniciar("parafm")
    estado.intento(i, 1, "frames no cargaron")
    estado.finalizar(i, "ok", message_id="<x@y>", destinatarios=["a@b.cl"])
    assert estado.ultima("parafm")["resultado"] == "ok"
    assert estado.ultimo_ok("parafm")["id"] == i
    j = estado.iniciar("parafm")
    estado.finalizar(j, "error", detalle="boom")
    assert estado.ultimo_ok("parafm")["id"] == i
    assert estado.ultima("parafm")["id"] == j
    assert len(estado.hoy("parafm")) == 2
    assert estado.ultima("operaciones") is None
    assert [r["id"] for r in estado.ultimas("parafm", 5)] == [j, i]
