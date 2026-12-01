# Bitácora Pecas

## 09-10-2026 (08:36–)
- Pedido: reportes SIGAD desde el día 1 de hace 2 meses.
- Hallazgos: el término era "hoy" (no fin de mes); Tracking usa 90 días móviles.
- Decidido: solo ParaFM, término "hoy". Cambiados run_parafm.py y parafm_extractor.py. Probado en cálculo; falta corrida real 11:05.
- 11:36 Verificado con corrida real 11:05: ParaFM 01/08→09/10, 2.647 filas; BBDD AMPLIADA actualizada y cuadrada. Cambio cerrado.

## 20-10-2026
- Pecas pidió agregar gpizarro@agenciapizarro.com (Para) a los reportes ParaFM y Operaciones x Estado. Hecho en run_parafm.py y run_operaciones.py; prueba en seco OK. Pendiente: verificar corrida real 17:05.

- 17:30 Verificado con corridas reales (17:06 Operaciones, 17:28 ParaFM): gpizarro@ en Para. Cambio cerrado.
- Pendiente aparte: Pecas pidió que serverX use el usuario SIGAD de Gastón (SIGAD_USER/SIGAD_PASS en .env, solo Rodrigo puede editarlo). Mensaje para Rodrigo preparado. Riesgo avisado: SIGAD admite una sola sesión por usuario.

## 21-10-2026
- Pedido: manual del reporte Tracking ETA's para Gastón. Solo lectura en serverX (app.py, extractores, timer, último output). Manual entregado como documento. Corregido registro del 09-10 en CAMBIOS_PECAS.md.
