import os
import sys

import pytest

from reportes_sigad import secretos


def test_roundtrip_borrado_y_permisos(home):
    assert secretos.obtener("sigad_clave") is None
    secretos.guardar("sigad_clave", "p4ss/ñ$")
    assert secretos.obtener("sigad_clave") == "p4ss/ñ$"
    assert secretos.existe("sigad_clave")
    if sys.platform != "win32":
        assert os.stat(secretos._archivo()).st_mode & 0o777 == 0o600
    secretos.borrar("sigad_clave")
    assert secretos.obtener("sigad_clave") is None


def test_nombre_desconocido(home):
    with pytest.raises(secretos.SecretosError):
        secretos.guardar("otra_cosa", "x")
