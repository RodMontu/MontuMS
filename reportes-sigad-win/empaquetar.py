"""Empaqueta el proyecto en entrega/reportes-sigad-win.zip y verifica que no falte nada.
Uso: python3 empaquetar.py"""
import os
import zipfile

RAIZ = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(RAIZ, "entrega", "reportes-sigad-win.zip")
EXCLUIR_DIRS = {"entrega", "build", "dist", "__pycache__", ".pytest_cache", ".git"}
EXCLUIR_ARCHIVOS = {"secretos_dev.json", "empaquetar.py"}
esperados = set()
with zipfile.ZipFile(SALIDA, "w", zipfile.ZIP_DEFLATED) as z:
    for d, dirs, files in os.walk(RAIZ):
        dirs[:] = [x for x in dirs if x not in EXCLUIR_DIRS]
        for f in files:
            if f.endswith((".pyc", ".env", ".key", ".pem")) or f in EXCLUIR_ARCHIVOS:
                continue
            ruta = os.path.join(d, f)
            rel = os.path.relpath(ruta, RAIZ)
            esperados.add(rel)
            z.write(ruta, os.path.join("reportes-sigad-win", rel))
en_zip = {n.split("/", 1)[1] for n in zipfile.ZipFile(SALIDA).namelist()}
faltan = sorted(esperados - en_zip)
assert not faltan, "FALTAN EN EL ZIP: %s" % faltan
modulos = [f for f in os.listdir(os.path.join(RAIZ, "reportes_sigad")) if f.endswith(".py")]
for m in modulos:
    assert "reportes_sigad/" + m in en_zip, "falta el modulo " + m
print("zip OK: %d archivos, %d modulos, %d KB" % (len(en_zip), len(modulos), os.path.getsize(SALIDA) // 1024))
