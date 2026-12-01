import multiprocessing as mp
import os
import time

import pytest


def _sostener(home, seg, listo):
    os.environ["REPORTES_SIGAD_HOME"] = home
    from reportes_sigad.sigad_lock import sigad_session_lock
    with sigad_session_lock(timeout=5):
        listo.set()
        time.sleep(seg)


def test_exclusion_mutua_entre_procesos(home):
    from reportes_sigad.sigad_lock import LockOcupado, sigad_session_lock
    ctx = mp.get_context("spawn")
    listo = ctx.Event()
    p = ctx.Process(target=_sostener, args=(str(home), 3, listo))
    p.start()
    try:
        assert listo.wait(15)
        with pytest.raises(LockOcupado):
            with sigad_session_lock(timeout=1, retry_interval=0.2):
                pass
    finally:
        p.join(15)
    with sigad_session_lock(timeout=2, retry_interval=0.2):
        pass


def test_reentrada_secuencial(home):
    from reportes_sigad.sigad_lock import sigad_session_lock
    for _ in range(3):
        with sigad_session_lock(timeout=1):
            pass
