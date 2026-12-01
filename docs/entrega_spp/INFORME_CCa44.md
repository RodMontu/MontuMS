# Informe — Manual Técnico SPP v3.1.0 (alcance CCa-44)

Archivo editado: `tecnico/MANUAL_TECNICO_SPP.md` (802 líneas; original 950). Verificación contra `/Users/montu/spp-entrega` (solo lectura). El `grep` de cierre sobre el manual devuelve vacío. No se usó git, ni servidores, ni subagentes.

## (a) Qué cambió
- Encabezado: versión del sistema 3.1.0, fecha 09-10-2026, repositorio `SPP` (rama `main`, etiqueta `v3.1.0`). Se quitó la bitácora de versiones del documento, la "convención de trazabilidad" con comentarios HTML y la referencia a `VERIFICACION_MANUAL_TECNICO.md`.
- 1.1/1.2: los puertos 8001/3001 ya no son "por confirmar": salen de `docker-compose.override.yml` (se incluye su texto). Se quitó la columna "estado al verificar" (uptime). Ollama: se documentan sus dos usos reales.
- 1.3: tabla de versiones conservada, rotulada "al 30-09-2026" (no verificable en el código; sí se comprobaron `requirements.txt`, `package.json` y Dockerfiles).
- 2.2: scrapers con credenciales por variables de entorno; resumen semanal del Cuadro. 2.2-bis reescrita: de "decisión tomada, implementación pendiente" a descripción del estado final (el importador ya está programado y es la fuente del adelanto y la Bolsa), con la limitación de Coronel.
- 2.4 y 2.5: se eliminó el relato de "correcciones de auditoría" y la investigación SSL como bitácora; ahora hay descripción del estado, hipótesis descartadas (datos técnicos conservados) y mitigación vigente.
- 3: inventario conservado; se agrega `cuadro_resumen_semanal` y las columnas nuevas de `trabajos_optisteel`.
- 4: reglas sin etiquetas internas (ASG-/FP-/AR-/B-xx). Correcciones por contradicción con el código: prioridad de la ventana de turno (primero `turnos_programados`, luego Geovictoria; antes decía al revés), fusión de averías (3 fuentes; caducidad opcional desactivada), duración de tareas (usa DeltaT histórico; antes decía "constantes propias"), "Reprogramar" vs. corrida automática. Secciones nuevas: 4.1 (operador/ayudante por cargo, máquina detenida sin operador), 4.2 (capacidad), 4.11 (adelanto y ribetes), 4.12 (Vista Semanal), 4.13 (`/api/version`, `VersionWatcher`, sesión 8 h), 4.14 (antigüedad de averías). 4.5 incluye el barrido final de las 08:10/20:10.
- 5: se agrega `job_importar_optisteel` y el resumen semanal en el sync horario.
- 6: tabla de endpoints completada; nueva 6.2 sobre autenticación real.
- 7: despliegue alineado con `README.md` (`build --no-cache backend frontend` + `up -d --force-recreate`), rama `main`; advertencia de que `POST /generar` guarda el plan; rollback por etiqueta (sigue "no ensayado").
- 8–10: síntomas actualizados y ampliados; sección 9 (respaldos) conservada como recomendación; mapa de archivos del repo `SPP` y tabla de variables.
- 11 (nueva): "Puntos pendientes de confirmación y recomendaciones" para el mantenedor. Referencias: solo `README.md`, `CHANGELOG.md`, `docs/` y código.

## (b) Afirmaciones actualizadas o agregadas y su respaldo
- Viaje como unidad de la cajita (Gantt y Bolsa), niveles de criterio, `CAJITA_VIAJE_VIGENTE_DESDE` por defecto `2099-01-01`: `routers/programacion.py` — `_nivel_criterio_comun`, `_agrupar_consecutivos_por_criterio`, `_construir_evento_grupo`, `_agrupar_cajitas_por_viaje`, `_obtener_pendientes_bolsa_optisteel`, `obtener_programacion`.
- Adelanto (5 días, 30 min mínimos, pieza completa a una máquina, operador habitual/autorizado sin solape, 15 min de setup, tolerante a fallos): `motor_v2.py::completar_con_adelanto`; invocado en `main.py::_ejecutar_generacion` y `programacion.py::generar_programacion`.
- Marca "adelantada" y propagación: `programacion.py::_marcar_adelanto_desde_cuadro`, `_construir_evento_grupo` (`any`), `reprogramar_pid` (campo `viene_de_futuro`).
- Ribetes (negro segmentado = adelantada, naranja segmentado = no A630, coexistencia con offsets, leyenda): `GestorProgramacion.tsx` — `DraggableTimelineEvent` (`esNoA630`, `futuroStyle`), leyenda de estados.
- Operador/ayudante por cargo y salvaguarda: `cargos.py`; `programacion.py::_obtener_operadores_disponibles`, `_obtener_presencia_capacidad`; `routers/operadores.py`; `routers/jornada.py::get_personal_disponible`.
- Capacidad (presentes, ±15 min, colación, ausencia parcial ≥30 min, 0 sin operadores): `motor_v2.py::_calcular_capacidad_mh`, `_ventana_turno`; ventana ±15: `programacion.py::_ventana_desde_geovictoria`, `_ventana_desde_turnos_programados`, `_resolver_ventana_override`.
- Máquina detenida sin operador: `programacion.py::_quitar_operador_de_maquinas_detenidas`; Motor: `estado_maquinas.py::obtener_estado_efectivo_maquinas`.
- Vista Semanal (Fierro Preparado delgado/grueso, Largo Comercial aparte, nota de fuera de ventana): `cuadro_resumen.py`, `programacion.py::_obtener_resumen_cuadro_por_fecha`, `obtener_proyeccion_semanal`, `VistaSemanal.tsx`, `universo_fechas.py::clasificar_fecha`.
- Historial en gris y barrido final: `main.py::_job_verificar_etapas_completadas`, `_ejecutar_generacion` (llamada previa al vaciado de `global_eventos`); `programacion.py::_marcar_etapas_congeladas`, `obtener_programacion`.
- Antigüedad de averías (>7 días, solo manuales): `GestorAverias.tsx` (`AVERIA_MANUAL_ANTIGUA_DIAS`, `esAntigua`).
- Recarga automática: `main.py::version_check` (`/api/version`), `frontend/src/components/VersionWatcher.tsx` (poll 60 s, cuenta regresiva 10 s, espera sin arrastre ni modal), `nginx.conf` (caché), `Dockerfile` (BUILD_INFO).
- Sesión 8 h: `routers/auth.py::SESSION_HOURS`. Credenciales por entorno: `cubigest_credenciales.py`, `scraper_optisteel.py`, `.env.example`.
- Limitación Coronel: `test_scraper_optisteel_coronel.py` (docstring), `scraper_optisteel.py` (RuntimeError sin adjunto), `importar_optisteel.py::ejecutar_importacion` (rango desde hoy). Job de importación: `main.py` (`job_importar_optisteel`, `:45`, horas 0-7 y 9-23).
- Reintento de conexión (3 × 1,5 s): `database_cubigest.py::CubigestDB.connect`; `execute_query` sigue devolviendo `[]` ante error.
- Mapas de sucursal: `database_cubigest.py` (`get_cubigest_sucursal_ids`, `_BODSUC_MAP`, `_PREFIX_MAP`, `_ESTEX1_BODCOD`), `motor_v2.py::SUCURSALES`.
- Fórmula de duración: `motor_v2.py::estimar_duracion_min`. Alerta de reparto: `motor_v2.py::programar_turno` (umbral 0,80; sin auto-división).
- Validación de sesión limitada: `routers/auth.py` y `routers/sucursales.py` (única validación; no hay middleware global).
- Ollama (modelos): `routers/averias.py::normalizar`, `routers/programacion.py::generar_argumento`.
- Despliegue, puertos y variables: `README.md`, `docker-compose*.yml`, `.env.example`, `integraciones/geovictoria/` (compose y `scheduler.py`).

## (c) NO VERIFICADO
- Tabla de versiones de componentes (1.3): se mantiene "al 30-09-2026"; solo `APScheduler`, `holidays`, React, TypeScript, Vite y Tailwind se comprobaron contra `requirements.txt`/`package.json`.
- Inventario de 33 tablas (3): "al 28-09-2026"; la base de datos no está en el repositorio. Se contrastó contra los `CREATE TABLE` del código; `sesiones` y `usuarios` no tienen `CREATE` visible en los módulos revisados.
- 8.1/8.2 mencionan `GET /api/admin/scheduler/estado` y `/sistema/estado` solo por su existencia; no se leyó su contenido.
- Cifras de pruebas en vivo en 2.5 (15 conexiones exitosas, 4 de 5 fallidas, 287 etiquetas) y el hallazgo de `ldd`: provienen del manual original, no verificables en el código.
- Error HTTP 500 de `CuadroProgramacionPr.aspx` para Cerrillos y su origen en el IIS de Cubigest (2.2, 11.5): el código solo muestra que se trata como fallo.
- Existencia de copias manuales de respaldo en el servidor y que no haya respaldo automatizado en el servidor (9): solo se verificó que el repositorio no incluye ninguno.
- Porcentaje estimado de etiquetas FP-LC (0,4–0,9 %) del original: se eliminó por no ser verificable.
- Que la sincronización horaria esté activa en producción: depende del `.env` del servidor.
- Efecto de ejecutar la importación de Coronel con un rango que empiece antes de ayer (propuesta en 11.1): no probado.
- Frecuencia real de grupos de cajitas con estados mezclados.

## (d) Decisiones por ambigüedad
- Ruta de despliegue: se reemplazó `C:\Users\OptiFierro\...` por `C:\Users\<usuario>\...` para no publicar un nombre de usuario del servidor (el nombre de la carpeta `optifierro` se conserva).
- `FP-LC` se conserva como nombre técnico real de la máquina ficticia del código; las etiquetas de reglas internas (FP-/AR-/ASG-…) se eliminaron conservando el concepto.
- Se sustituyó "decisión de Montu/Gustavo/José" por reglas del sistema, y por "decisión de TO" solo en la cajita = viaje y en la exclusión de sucursales Cubigest 2/7/11. Se dejó solo la regla vigente de cajita = viaje, sin la reversión.
- Se eliminaron los números de línea citados (cambiaron en 3.1.0); solo se citan archivo y función.
- Los nombres de los archivos de respaldo manual (uno contenía un apellido) se eliminaron.
- Los comentarios del código fuente mencionan nombres y etiquetas internas; no se tocaron (alcance: solo el manual).
- Los modelos Ollama se nombran porque están en el código y el mantenedor debe descargarlos.
- La inexistencia de validación de sesión en la mayoría de endpoints se documentó como limitación (6.2 y 11.6), en vez de repetir la afirmación del borrador de que "todos requieren token", que el código contradice.
- Las ITs detenidas: el código solo las excluye en `POST /generar`, no en la corrida automática; se documentó en 4.3 y 11.2 como diferencia vigente (el borrador no la mencionaba).

## (e) Preguntas abiertas para el proveedor
1. ¿Debe `_ejecutar_generacion` (corrida automática) excluir las ITs detenidas y reaplicar movimientos manuales, igual que "Reprogramar"?
2. ¿Se prevé unificar la fuente de etiquetas de hoy (SQL directo vs. `trabajos_optisteel`)?
3. ¿Hay una gestión para que Cubigest corrija `DescargarOptistel.aspx` para Coronel, o conviene pedir el rango con inicio anterior a ayer?
4. ¿Se activará `SYNC_HORARIO_ACTIVO` en producción? De lo contrario el resumen semanal y el Cuadro solo se refrescan por Geovictoria o manualmente.
5. ¿Se agregará validación de sesión en el servidor para todos los endpoints antes de exponer el sistema fuera de la LAN/VPN?
6. ¿Se desea fijar versiones en `requirements.txt` para la entrega?
7. ¿Se quiere declarar `optifierro-ollama` en el compose de entrega?
8. ¿Confirma el proveedor que `docs/MANUAL_TECNICO_SPP.md` del repositorio de entrega debe reemplazarse por este archivo? (La copia actual de `docs/` es el borrador sin limpiar.)
