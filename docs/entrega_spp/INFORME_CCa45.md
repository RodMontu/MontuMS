# INFORME CCa-45 — Manuales de usuario del SPP, versión 3.1.0 (09-10-2026)

Archivos editados en `/Users/montu/spp-manuales/usuario/`: `MANUAL_USUARIO_SPP.md`, `GUIA_RAPIDA_JEFE_PLANTA.md`,
`FICHA_TECNICA_SPP.md`. Código de referencia: `/Users/montu/spp-entrega` (solo lectura). El `grep` de cierre sobre
los tres archivos devuelve vacío.

## (a) Qué cambió por archivo

**MANUAL_USUARIO_SPP.md**
- Encabezado: versión 3.1.0 / 09-10-2026. Se eliminaron "Reemplaza a v1", las referencias a verificaciones internas,
  al cambio "de Gustavo", los comentarios de fuente, las etiquetas internas (ASG-01, B35, QA, etc.) y los relatos
  de correcciones de auditoría.
- Sección 3: nuevas descripciones de sesión de 8 horas, recarga automática, panel de carga/asistencia, operador
  mostrado por el Motor, asignación manual (lápiz), máquina detenida sin operador, adelanto automático, historial
  gris con barrido final, modal con ajuste de duración, Bolsa (orden, detención de IT), Vista Semanal rehecha
  (Fierro Preparado, nota de "fuera de ventana"), Averías (formulario real, antigüedad de manuales >7 días,
  estados No Liberada/Ingresada), Administración (pestañas por rol, alertas de tardanza en Geovictoria).
- Sección 5: reescrita en tres tablas (cajitas del Gantt, tarjetas de la Bolsa, filas de máquina) para corregir
  que el ribete rojo/verde/gris pertenece a la tarjeta de la Bolsa y no a la cajita del Gantt.
- Sección 6A: horarios, operador/ayudante por cargo, capacidad en minutos-hombre; sección 6: tabla de
  actualizaciones ampliada (OptiSteel, barrido final, sync horario, versión nueva); FAQ ampliadas (6, 7, 8);
  limitaciones (Coronel); la antigua sección 10 pasa a "Puntos pendientes de confirmación y recomendaciones".
- Se eliminaron las columnas "Fuente" con archivos/funciones y los nombres internos (tablas, funciones, commits).

**GUIA_RAPIDA_JEFE_PLANTA.md**: versión/fecha 3.1.0; ribetes corregidos (negro = adelantado, naranja = no A630,
ambos juntos); se quitaron referencias a archivos y líneas de código; se agregaron adelanto, lápiz de asignación,
operadores por cargo, antigüedad de averías, recarga automática y sesión de 8 horas. Extensión: ~75 líneas (dos páginas).

**FICHA_TECNICA_SPP.md**: versión 3.1.0 / 09-10-2026; repositorio de entrega `SPP` (rama `main`, etiqueta
`v3.1.0`); criticidad "MEDIA (definida de común acuerdo con TO)"; acceso de soporte descrito en genérico; Ollama
corregido (no es un contenedor del compose); puertos según `docker-compose.override.yml`; despliegue según README;
variables `CUBIGEST_WEB_USER`, `CUBIGEST_WEB_PASS`, `CAJITA_VIAJE_VIGENTE_DESDE`; Geovictoria como servicio de
`integraciones/geovictoria`; sección 8 renombrada "Aspectos normativos — puntos pendientes de confirmación con TO".

## (b) Afirmaciones actualizadas o agregadas y su respaldo en el código

| Afirmación | Respaldo |
|---|---|
| Sesión de 8 horas | `backend/routers/auth.py`, `SESSION_HOURS = 8`, `_validate_session` |
| Recarga automática (poll 60 s, espera sin arrastre ni modal, aviso de 10 s) | `frontend/src/components/VersionWatcher.tsx`; `backend/main.py`, `GET /api/version` |
| Adelanto: ≥30 min libres, hasta 5 días, operador presente/autorizado/sin solape, pieza completa, no modifica el plan; en corrida automática y Reprogramar | `backend/motor_v2.py::completar_con_adelanto`; `backend/main.py::_ejecutar_generacion`; `backend/routers/programacion.py::generar_programacion` |
| Máquinas excluidas del adelanto (detenida, ingresada, no liberada) | mismos puntos de llamada (bloque `_maquinas_excluidas_adel`) |
| Ribete negro segmentado: viaje solo en fechas posteriores del Cuadro; el grupo hereda si cualquier etiqueta lo tiene | `routers/programacion.py::_marcar_adelanto_desde_cuadro`, `_construir_evento_grupo`; `GestorProgramacion.tsx::futuroStyle` |
| Ribete naranja segmentado (calidad ≠ A630); negro por fuera cuando coexisten | `GestorProgramacion.tsx::DraggableTimelineEvent` (`esNoA630`, `futuroStyle`, `outlineOffset`) |
| Gris con candado, verde, borde morado "no liberada", sombras roja/ámbar, "⚠ ATRASO" (días de atraso > 0), 📌 | `GestorProgramacion.tsx::DraggableTimelineEvent`; `motor_v2.py::_etiqueta_prioridad` |
| Ribete izquierdo rojo/verde/gris es de la tarjeta de la Bolsa; IT detenida y modal "Detener IT" | `GestorProgramacion.tsx::DraggableTarea`, modales Detener/Liberar IT |
| Leyenda "Estado máquinas" y badges DETENIDA / SEMIOPERATIVA / Sin clasificar | `GestorProgramacion.tsx` (`ESTADO_STYLES`, leyenda) |
| Operador/ayudante por cargo de Geovictoria; ayudantes no reciben máquinas; sin cargo utilizable no se filtra | `backend/cargos.py`; `routers/jornada.py` (personal disponible); `routers/programacion.py::_obtener_operadores_disponibles` (filtrar_presentes_por_cargo) |
| Capacidad en minutos-hombre: presentes por cargo, descuenta colación y tolerancia, parcial ≥30 min, futuro desde dotación planificada, indicador (no limita) | `motor_v2.py::_calcular_capacidad_mh`, `UMBRAL_AUSENCIA_PARCIAL_MIN`; `routers/programacion.py::_obtener_presencia_capacidad` |
| Ventana ±15 min y cadena de prioridad de horario (turnos_programados → Geovictoria → jornada → respaldo) | `routers/programacion.py::_resolver_ventana_override`; `motor_v2.py::_get_config_turno` |
| Máquina detenida sin operador; Gantt muestra el operador realmente asignado | `routers/programacion.py::_quitar_operador_de_maquinas_detenidas`; `GestorProgramacion.tsx` (`operadoresDelMotor`, `operadorEfectivo`) |
| Motor excluye detenida/ingresada/no liberada; semi-operativa sí recibe trabajo | `motor_v2.py::programar_turno` (fusión de `estado_maquinas`) |
| Vista Semanal = Cuadro, solo Fierro Preparado (≤16 / >16), Largo Comercial aparte, nota "fuera de ventana", sync de 3 semanas / 1 semana | `routers/programacion.py::_obtener_resumen_cuadro_por_fecha`, `obtener_proyeccion_semanal`; `cuadro_resumen.py`; `main.py::_job_sync_horario`; `VistaSemanal.tsx` |
| Historial gris y barrido final antes de 08:10/20:10 | `main.py::_ejecutar_generacion` (llamada a `_job_verificar_etapas_completadas`); `routers/programacion.py::_marcar_etapas_congeladas` |
| Antigüedad de averías manuales, umbral >7 días | `GestorAverias.tsx` (`AVERIA_MANUAL_ANTIGUA_DIAS`, `formatAntiguedad`) |
| Estados de Cubigest y fusión de fuentes | `database_cubigest.py::obtener_estado_maquinas`; `estado_maquinas.py` |
| Credenciales del portal por variables de entorno | `backend/cubigest_credenciales.py`; `backend/.env.example`; README |
| Limitación de Coronel (descarga sin archivo adjunto) | `backend/scraper_optisteel.py`; `backend/test_scraper_optisteel_coronel.py`; CHANGELOG |
| Reglas de agrupación de la cajita y vigencia configurable | `routers/programacion.py::_nivel_criterio_comun`, `_agrupar_consecutivos_por_criterio`, `CAJITA_VIAJE_VIGENTE_DESDE` |
| Jobs y horarios (08:08, 08:10, 20:08, 20:10, :30, */30, 08:51, 21:21, OptiSteel :45 salvo hora 8, sync horario) | `backend/main.py` (CronTrigger) |
| Posiciones manuales y asignación de personal solo se reaplican en "Reprogramar" | `routers/programacion.py::generar_programacion` (bloque de posiciones manuales y `jornada_asignacion_manual`); ausentes en `main.py` |
| Fechas de universo (30 / 21 / 60 días) | `backend/universo_fechas.py` |
| Producción por Máquina (N≥15, ±10 %, 30 registros por largo, P25–P75) | `routers/tiempos_maquina.py`; `TiemposPorMaquina.tsx` |
| Pestañas de Administración por rol; Visualizador no ve Administración; alertas de tardanza en Geovictoria | `Administracion.tsx`; `App.tsx` |
| Máquinas por planta, restricciones, FP-LC (forma 1, 6–12 m, ≤16 mm) | `motor_v2.py` (`MAQUINAS_ACTIVAS`, restricciones, `es_despacho_directo`) |
| Mensajes de rechazo al arrastrar | `GestorProgramacion.tsx::handleDragEnd`; `routers/programacion.py::reprogramar_pid` |
| Puertos, despliegue y variables (ficha) | `docker-compose.yml`, `docker-compose.override.yml`, README, `backend/.env.example`, `integraciones/geovictoria/docker-compose.yml` |

## (c) NO VERIFICADO (conservado o redactado con reserva)

- Versiones instaladas de la tabla de la ficha (FastAPI 0.141.1, Uvicorn 0.54.0, etc.), "33 tablas" de SQLite y que
  el servidor sea Windows 11: provienen de revisiones en producción previas; el repositorio no las contiene. Se
  rotuló la columna como "instalación de referencia (28-09-2026)".
- Ejemplos de hebras por máquina (p. ej. Dobladora 2 de Coronel): dependen de la base de datos, que no está en el
  repositorio; se retiraron las cifras y se explicó la regla general.
- Régimen de 42 horas y alteración de turnos desde 01-03-2026 (ficha, sección 8): se conserva como punto
  pendiente de confirmación; no hay respaldo en el código.
- Que la cuenta de conexión a Cubigest sea de solo lectura: el código solo ejecuta SELECT; los permisos de la
  cuenta no son verificables (se redactó como recomendación).
- Aspecto real en planta del borde morado de "no liberada" y mezcla de estados en un grupo (sección 10 del manual).
- Funciones no cubiertas por falta de verificación: reparto en paralelo entre máquinas (solo mencionado en el
  modal), campos de los Gestores de Piezas y Materia Prima.
- Alojamiento del repositorio `SPP` (se omitió "GitHub").

## (d) Decisiones por ambigüedad

- Los números "(10)", "(8)", "(9)" del listado de máquinas eran cantidades de máquinas, no identificadores; se
  rotularon como "N máquinas".
- La regla de colación se corrigió: solo es configurable cuando el horario sale de la jornada configurada; con
  horario real de Geovictoria es siempre 13:00–14:00 / 01:00–02:00.
- "Ribete rojo/verde/gris" se reubicó en la tarjeta de la Bolsa porque en el Gantt no existe (se verificó en
  `DraggableTarea`). El ribete naranja de máquina semi-operativa ya no existe; se mantuvo solo el badge.
- "Vista Semanal": el Largo Comercial se guarda pero la pantalla no lo muestra; se explicó como "aparte, fuera de los
  totales". Se retiró la leyenda antigua de la Vista Semanal y se citó la nota actual.
- Botón de averías: en pantalla dice "Levantar" (no "Levantar avería") y "Analizar Falla"; se usaron los textos reales.
- Se mantuvo la mención de la agrupación por viaje condicionada a una fecha de vigencia, porque por defecto está
  inactiva en el código (`2099-01-01`).
- La sección de aspectos normativos se conservó sin atribuciones; se reescribió el estado como "Pendiente de
  confirmación con TO / asesoría legal".
- Descripción del acceso de soporte: SSH con llave a través de VPN, sin alias ni equipos.
- Se mantuvieron las direcciones IP de Cubigest (`192.168.1.195`) por ser datos de la instalación del cliente.

## (e) Preguntas abiertas para el proveedor

1. El aviso de pantalla "El servidor no entregó el horario del turno…" nombra a una persona en el código
   (`GestorProgramacion.tsx`). ¿Se reemplaza por "soporte técnico" antes de la entrega?
2. El código usa como valor por defecto de `GEOVICTORIA_API_URL` una IP del entorno de origen
   (`http://192.168.1.111:8002`), distinta del valor del README/`.env.example`. ¿Se corrige el valor por defecto?
3. `CAJITA_VIAJE_VIGENTE_DESDE` por defecto desactiva la agrupación: ¿se entrega configurada con una fecha?
4. ¿Dónde se aloja el repositorio `SPP` (para indicarlo en la ficha)?
5. ¿Se confirma el umbral de 7 días de averías manuales y la regla de "ATRASO" con TO?
6. Comentarios de código con nombres propios y referencias internas (`CCa`, `Montu`, rutas) siguen presentes en el
   código fuente; no son parte de los manuales, pero el cliente los recibirá.
