import logging

from .cli import main

try:
    codigo = main()
except SystemExit:
    raise
except BaseException:
    # Sin consola (pythonw) un error fatal seria invisible: queda en el registro.
    logging.getLogger("reportes-sigad").exception("Error fatal")
    raise
raise SystemExit(codigo)
