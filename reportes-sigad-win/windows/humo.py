"""Prueba de humo del empaquetado: se ejecuta con el Python que se va a distribuir."""
import importlib
import os
import tempfile

for m in ["pandas", "openpyxl", "xlrd", "dateutil", "requests", "playwright", "fastapi", "uvicorn", "keyring", "reportes_sigad"]:
    importlib.import_module(m)
    print("importa OK:", m)

import keyring

keyring.set_password("ReportesSIGAD-humo", "sonda", "valor")
assert keyring.get_password("ReportesSIGAD-humo", "sonda") == "valor"
keyring.delete_password("ReportesSIGAD-humo", "sonda")
print("Almacen de claves OK:", type(keyring.get_keyring()).__name__)

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.firefox.launch(headless=True)
    pg = b.new_page()
    pg.set_content("<h1>ok</h1>")
    assert pg.inner_text("h1") == "ok"
    b.close()
    c = p.chromium.launch(headless=True)
    pg = c.new_page()
    pg.set_content("<h1>ok</h1>")
    assert pg.inner_text("h1") == "ok"
    c.close()
print("Firefox y Chromium OK")

os.environ["REPORTES_SIGAD_HOME"] = tempfile.mkdtemp()
from reportes_sigad import cli

assert cli.main(["autodiagnostico"]) == 0
print("HUMO OK")
