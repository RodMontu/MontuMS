# reportes-sigad-win (núcleo portable)

Versión portable (Windows, macOS y Linux) del sistema de reportes automáticos de SIGAD.
Especificación y decisiones: `MontuMS/docs/ESPECIFICACION_INSTALADOR_REPORTES_SIGAD.md`.

## Estado
- Hito A (núcleo): rutas, configuración, secretos, candado de sesión SIGAD, correo SMTP, estado y contrato de salida, con pruebas.
- Pendiente: runners (ParaFM, Operaciones, Tracking), panel, instalador Windows, pruebas en la VM.

## Pruebas (contenedor aislado, sin tocar producción)
docker run --rm --entrypoint sh -e PYTHONPATH=/work -e PYTHONDONTWRITEBYTECODE=1 -v /home/x/MontuMS/reportes-sigad-win:/work -w /work eta-tracking-eta-tracking -c "pip install -q --root-user-action=ignore -r requirements-dev.txt && python3 -m pytest -q -p no:cacheprovider"

## Reglas que no se rompen
- Los asuntos, cuerpos y adjuntos de los 3 reportes replican a serverX (ver contrato.py): Cartera SAC los identifica por remitente y asunto.
- Los avisos de falla y el resumen diario nunca contienen las palabras reservadas del filtro de Cartera SAC (prueba automática).
- Ninguna clave se escribe en archivos del programa ni en registros: viven en el almacén seguro del sistema.
