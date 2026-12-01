from reportes_sigad import cartera_sac

SIMPLE = '''REPORTES = [
    {"nombre": "operaciones", "busqueda": '((OR FROM "rodrigo@montuschi.cl" FROM "descargasigad@agenciapizarro.cl") SUBJECT "Operaciones x Estado")'},
    {"nombre": "parafm", "busqueda": '((OR FROM "rodrigo@montuschi.cl" FROM "descargasigad@agenciapizarro.cl") OR SUBJECT "ParaFM" BODY "ParaFM")'},
]
'''
ESCAPADO = 'REPORTES = [\n    {"nombre": "operaciones", "busqueda": "((OR FROM \\"rodrigo@montuschi.cl\\" FROM \\"descargasigad@agenciapizarro.cl\\") SUBJECT \\"Operaciones x Estado\\")"},\n]\n'
NUEVO = "reportes@agenciapizarro.com"


def _busquedas(texto):
    ns = {}
    exec(texto, ns)
    return [r["busqueda"] for r in ns["REPORTES"]]


def test_sin_cartera_sac_instalada(tmp_path):
    estado, msg = cartera_sac.verificar(NUEVO, tmp_path / "no_existe.py")
    assert estado == "no_encontrado"


def test_verificar_distingue_si_reconoce_o_no_al_remitente(tmp_path):
    f = tmp_path / "config.py"
    f.write_text(SIMPLE, encoding="utf-8")
    assert cartera_sac.verificar(NUEVO, f)[0] == "falta"
    assert cartera_sac.verificar("rodrigo@montuschi.cl", f)[0] == "ok"


def test_ajustar_agrega_el_remitente_con_respaldo_y_sintaxis_valida(tmp_path):
    f = tmp_path / "config.py"
    f.write_text(SIMPLE, encoding="utf-8")
    estado, msg = cartera_sac.ajustar(NUEVO, f)
    assert estado == "ajustado"
    nuevo = f.read_text(encoding="utf-8")
    for b in _busquedas(nuevo):
        assert '(OR FROM "descargasigad@agenciapizarro.cl" FROM "%s"))' % NUEVO in b
        assert b.count("(") == b.count(")")
    respaldos = list(tmp_path.glob("config.py.bak_*"))
    assert len(respaldos) == 1 and respaldos[0].read_text(encoding="utf-8") == SIMPLE
    assert cartera_sac.ajustar(NUEVO, f)[0] == "ok"
    assert len(list(tmp_path.glob("config.py.bak_*"))) == 1


def test_ajustar_respeta_comillas_escapadas(tmp_path):
    f = tmp_path / "config.py"
    f.write_text(ESCAPADO, encoding="utf-8")
    assert cartera_sac.ajustar(NUEVO, f)[0] == "ajustado"
    b = _busquedas(f.read_text(encoding="utf-8"))[0]
    assert 'FROM "%s"' % NUEVO in b and b.count("(") == b.count(")")


def test_formato_desconocido_no_se_toca(tmp_path):
    f = tmp_path / "config.py"
    f.write_text('BUSQUEDA = "ALL"\n', encoding="utf-8")
    assert cartera_sac.verificar(NUEVO, f)[0] == "falta"
    estado, msg = cartera_sac.ajustar(NUEVO, f)
    assert estado == "manual" and "no lo modifiqué" in msg
    assert f.read_text(encoding="utf-8") == 'BUSQUEDA = "ALL"\n'
    assert list(tmp_path.glob("config.py.bak_*")) == []
