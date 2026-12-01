# Cambios hechos por Mi TI sobre /srv/eta-tracking

Este archivo lo escribe Mi TI (usuario x). `CAMBIOS_PECAS.md` es del agente de Pecas y no se modifica desde aquí. **Lee este archivo antes de editar `run_operaciones.py` o el `.env`.**

## 23-10-2026 — Operaciones x Estado: de 3 a 8 intentos por horario (autorizado por Montu)

- `run_operaciones.py`: `MAX_INTENTOS` 3 → 8; la espera entre intentos sigue en 120 s. Sin otros cambios de código.
- **Por qué:** desde el 22-10 el menú de SIGAD carga solo en ~8 % de los logins (21-oct: ParaFM 77 %, Operaciones 62 %; 22-oct: 7 % y 0 %; 23-oct: 10 % y 0 %), con ambos usuarios y ambos extractores. Con 3 intentos Operaciones terminaba sin reporte casi siempre.
- **Efecto esperado:** probabilidad de éxito por horario de ~22 % a ~49 %. Es un parche hasta la versión nueva con reintento rápido.
- **Respaldo:** `/home/x/backups/eta-tracking-20261023/run_operaciones.py.20261023_1527`. **Rollback:** copiarlo sobre `/srv/eta-tracking/run_operaciones.py`.

## 23-10-2026 — El robot entra a SIGAD con el usuario de Gastón (gpk)

- `SIGAD_USER` y `SIGAD_PASS` del `.env` ahora son los de Gastón (cambio transitorio). Si Gastón entra a SIGAD con ese usuario durante una corrida, uno de los dos queda fuera. No volver al usuario de Pecas sin avisar a Montu.

## 23-10-2026 (noche) — Paquete Windows 0.2.0 final (no toca producción)
- Se instala con la ejecución automática desactivada; se activa con un botón del panel cuando Montu confirme que serverX fue pausado. Incluye resumen diario opcional y verificación/corrección guardada del filtro de remitente de Cartera SAC. Detalle en `LOG_CAMBIOS_2026.md`. serverX sin cambios.
