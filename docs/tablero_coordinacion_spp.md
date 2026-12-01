# Tablero de coordinacion — SPP (entrega jueves 24-09-2026)
**Ventana coordinadora:** "Coordinacion entrega final SPP" (Proyecto Mi TI). Ultima actualizacion: 2026-09-23.
**Regla:** cada ventana/agente actualiza SU fila al empezar y al terminar. Detalle en `pendientes_sistema_planificador.md`.
**Territorio compartido (serializar, nunca en paralelo real):** `backend/routers/programacion.py`, `backend/motor_v2.py`, `frontend/.../GestorProgramacion.tsx`.
**Prioridad de entrega (Montu 23-09):** TODO lo relacionado al Motor de Tiempos. Recorte del resto: lo define Montu.

| Ventana / Agente | Puntos | Estado | Archivos que toca | Informe |
|---|---|---|---|---|
| CCa-1 (solo lectura) | HEBRAS-01 RCA + estado real B35 | TERMINADO 23-09 (HEBRAS: causa raiz hallada; B35: ABIERTO) | ninguno (lectura) | docs/agentes/CCa1_hebras_b35_20260923.md |
| CCa-2 (solo lectura) | B16/B26/B44 estado + blast radius Graphify | TERMINADO 23-09 | ninguno (lectura) | docs/agentes/CCa2_motor_blast_20260923.md |
| V1 (ventana Motor) | HEBRAS-01 | DESPLEGADO Y VERIFICADO 23-09 (`badc672`) | `motor_v2.py` | agentes/V1_hebras01_fotos_20260923.md |
| V2 (ventana Pantalla) | B35 pantalla | DESPLEGADO Y VERIFICADO 23-09 (`0522109`) | `programacion.py`, `GestorProgramacion.tsx` | agentes/diffs/B35_diff_20260923.patch |
| V3 (ventana B26) | B26-A | DESPLEGADO Y VERIFICADO 23-09 (`a6c94ea`) | `tiempos_maquina.py`, `TiemposPorMaquina.tsx` | agentes/CCa3_b26_implementacion_20260923.md |
| V4 (ventana diseno) | B16 spec (sin codigo) | SPEC CERRADA 23-09 (lista para Ola 2) | ninguno | prompts/V4_b16_diseno.md -> B16_diseno_spec.md |
| CCa-4 → Coordinadora | B35 causa raiz #3: scheduler `main.py` | COMMITEADO `8604d50` + DESPLEGADO 23-09; push origin OK; Graphify regenerado (927 nodos, 69 comunidades, built_at_commit 8604d50) | `backend/main.py` | LOG 23-09 noche |
| CCa-5 (Ola 2) | B16 capacidad (no invasiva) | COMMITEADO `bb0c194` + DESPLEGADO 23-09 noche; pendiente verificacion real 08:10 de manana | `motor_v2.py`, `programacion.py`, `main.py`, `test_b16_capacidad.py` | agentes/CCa5_b16_implementacion_20260923.md |
| CCa-6 (solo lectura) | B45 FP-LC: mapa + propuesta | TERMINADO 23-09 | ninguno | agentes/CCa6_b45_fplc_mapa_20260923.md |
| CCa-7 (worktree, ya retirado) | B45 FP-LC fuera del SPP | COMMITEADO `4325640` + DESPLEGADO Y VERIFICADO 23-09 noche | `motor_v2.py`, `programacion.py`, `main.py`, `maquinas.py` | agentes/CCa7_b45_implementacion_20260923.md |
| CCa-8 (Ola 3) | Gantt: B42 -> B44(a) -> B43 | TERMINADO 23-09; integrado a master (`1dda6e0` B42 y `122f0cb` B44a via cherry-pick 24-09 ~08:12; B42 luego SUPERADO por el merge de B42 v2 `cc5cf7e`). **B44(a) CERRADO 26-09 por Montu** (queda cubierto por B44 general, no se trackea aparte). **B43-corregido (CCa-8b, `cf3d322`) sigue ABIERTO 26-09**: fin de semana sin trabajos para adelantar, Montu no pudo hacer QA visual del ribete; hallazgo aparte sin confirmar — la Bolsa de Trabajo Pendiente parecía mostrar la cajita con la IT en vez de la Etiqueta, visto de pasada, a monitorear | ya integrado | agentes/CCa8_ola3_gantt_20260923.md, agentes/CCa8b_b43_correccion_20260924.md |
| CCa-9 (Ola 3) | B39 averias desde Cubigest | PARCIAL: solo trazabilidad de fuente (`45065f7`, integrado). La regla completa de fusion SQLite/Cubigest (punto 2 de su encargo) NO se implemento — leer `agentes/CCa9_ola3_averias_20260923.md` antes de continuar B39 | ya integrado | agentes/CCa9_ola3_averias_20260923.md |
| Carlitos 3.8 | A15: auditoria IT 339 + "32 x 0 mm" | TERMINADO 24-09. Causa de "32 x 0mm" corregida (`1cd8f88`, CCa-10). IT 339: 2 causas de datos en Cubigest (fuera de ventana + sin piezas cargadas); Cerrillos 24-09 con el mismo problema, sin avisar aun a Jose Auger | ninguno | agentes/CARLITOS38_it339_20260923.md |
| Carlitos 3.6 | Fase 0: verificar B38, B13, B6 | TERMINADO 23-09. B38 PARCIAL (no oculta en el Gantt ya agendado), B13 obsoleto (pendiente cerrar formalmente), B6 nunca existio (pendiente cerrar formalmente) | ninguno | agentes/CARLITOS36_fase0_20260923.md |
| Gemini/Antigravity | A14 documentacion de entrega + A12 ficha tecnica | ENTREGADO 24-09 (4 archivos en `docs/entrega/`, 27 "POR CONFIRMAR", secciones de Ola 3 quedaron "PENDIENTE DE CIERRE"). **La Coordinadora NO ha revisado el contenido linea por linea**, y quedo desactualizado por todo lo desplegado despues (B42 v2, sync, B44b, QA) | solo `docs/entrega/` | docs/entrega/INDICE_ENTREGA.md |
| CCa-20 (averias-cubigest) | Bug de join Cubigest (`MAQ_ID`→`MAQ_NRO`) + averías visibles en sección Averías + Motor fusiona SIEMPRE | **COMMITEADO `e635f6a` + DESPLEGADO Y VERIFICADO 26-09** (merge fast-forward `0ad166a..e635f6a`). El "feed muerto" de CCa-9 era este bug de join, verificado contra capturas reales de Montu (7/7 IDs coinciden con `MAQ_NRO`, 0 con `MAQ_ID`). Job cada 30 min (directo, sin scraper) + tabla `averias_cubigest` + `GET /api/averias` mezcla manual+Cubigest marcado por `fuente` (sin exponer detalle de más, por pedido de Montu). `motor_v2.py` fusiona SIEMPRE esta fuente con el gestor manual (cualquiera excluye) — reemplaza a propósito la cautela de CCa-9, riesgo aceptado por Montu ("hoy nadie usa el sistema"). Fallback en vivo se mantiene como red de seguridad residual, por decisión de Montu. 64/64 tests, Graphify regenerado (1134 nodos, 1871 edges) | `database_cubigest.py`, `main.py`, `motor_v2.py`, `routers/averias.py`, `GestorAverias.tsx` | agentes/CCa_averias_cubigest_20260926.md |

| CCa-21 (gantt-zoom) | B47: zoom horizontal + pan en la línea de tiempo del Gantt | **COMMITEADO `bd11c3f` + DESPLEGADO Y VERIFICADO 27-09** (merge fast-forward `e635f6a..bd11c3f`, push OK). Hook `useGanttZoom.ts` nuevo: 4 niveles (jornada completa/media/2h/1h según duración real del turno), centrado en hora actual, pan por arrastre. `getEventStyle` sin tocar — el ensanche sale del contenedor compartido `overflow-x-auto` (header+filas), columna fija con `sticky`. Riesgo dnd-kit resuelto (`data-gantt-draggable`/`data-gantt-label`). **Sin verificación en navegador real** (no hay Playwright en este frontend) — solo `tsc`/`build` + inspección de código. Graphify regenerado (1143 nodos, 1888 edges). **Pendiente: pasada visual de Montu** antes de dar el ajuste fino por cerrado (no bloqueante) | `GestorProgramacion.tsx`, `hooks/useGanttZoom.ts` (nuevo) | agentes/CCa_gantt_zoom_20260926.md |

| CCa-22 (fix-averias-ventana) | Ventana de averías excluía notificaciones sin resolver + bug de formato de fecha vs Cubigest | **COMMITEADO `f298721` + DESPLEGADO 27-09** (push OK). Montu detectó con capturas reales que "Dobladora 3" (Coronel, SEMI desde 23-09) no aparecía en la sección Averías. Fix 1: `EstadoMaq != 'OP'` se trae SIEMPRE sin importar antigüedad (la ventana de 3 días solo limita histórico resuelto). Fix 2, más grave, hallado al verificar el fix 1 en vivo: fecha se mandaba `YYYY-MM-DD`, la sesión Cubigest usa `@@LANGUAGE='Español'` (DMY) → error `22007` silencioso → **`averias_cubigest` nunca tuvo una fila desde el deploy de anoche** — corregido a `YYYYMMDD`. **Verificación end-to-end BLOQUEADA** por conexión SSL intermitente a Cubigest (mismo síntoma ya documentado por CCa-9 días atrás, no introducido por este fix) — se resuelve sola con el job de 30 min o se puede forzar manualmente más tarde. Hallazgo aparte: este job no trackea error/staleness como sí lo hace `sync_estado` — candidato a mejora futura | `routers/averias.py` | agentes/CCa_fix_ventana_averias_20260927.md |

| CCa-23 (averias-estado-unificado) | Una sola definición de estado efectivo de máquina (Motor + Gestor de Averías + Gantt) | **COMMITEADO `5072159` + DESPLEGADO Y VERIFICADO 28-09** (push OK). `backend/estado_maquinas.py` nuevo, lo usan el Motor y los 3 endpoints de averías; nombres normalizados; solo máquinas activas del SPP; `GestorAverias.tsx` con badge Cubigest y antigüedad. 73 tests OK. Contadores en producción: Calama 4/2/2, Cerrillos 9/0/1, Coronel 6/1/2. Montu confirma (28-09) que Curvadora 2 de Coronel (DET desde 01-04) sigue realmente detenida → debe verse DETENIDA en el Gantt (lo hace con este cambio). **Pendiente de decisión:** averías nuevas que aparecen a media jornada (hoy 09:03–09:23: COIL 14 M y Dobladoras en Calama, EURA 16 en Cerrillos) ya se ven en Averías y en la fila del Gantt, pero las cajitas ya asignadas por el plan de las 08:10 se quedan en esas máquinas hasta que el jefe presione "Reprogramar" | `estado_maquinas.py` (nuevo), `motor_v2.py`, `routers/averias.py`, `GestorAverias.tsx` | agentes/CCa_averias_estado_unificado_20260928.md |
| CCa-24 (unificar-generacion-auto-manual) | Pipeline compartido entre generación automática y botón "Reprogramar" | **COMMITEADO `332f98c` en rama propia `unificar-generacion-auto-manual`, SIN mergear, SIN desplegar.** `ejecutar_pipeline_generacion()` compartida; fix de bug (automático vaciaba en memoria TODOS los eventos de la sucursal sin filtrar turno/fecha). 82/82 tests. **3 dudas abiertas sin resolver** (ver informe): `programacion_detalle`/`system_logs` no se actualizan en la corrida automática; el automático cambia de fuente de etiquetas al unificar (deja de marcar `resultado='error'` si Cubigest cae); `bolsa_json` se persiste también en el automático (ampliación no pedida). **Pendiente: que Montu revise el diff y decida merge/deploy** | `programacion.py`, `main.py`, `test_unificar_generacion.py` | agentes/CCa_unificar_generacion_20260928.md |
| CCa-29 (cajita-viaje) | Gustavo (TO) revierte lo pedido por José Auger: la cajita del Gantt y de la Bolsa vuelve a representar el viaje/IT completo (agrupación de etiquetas), no una etiqueta suelta | **COMMITEADO `19c2148` en rama aislada `cajita-viaje-deploy` (cherry-pick de `31d63a9` sobre `master` limpio, deliberadamente SIN CCa-24) + DESPLEGADO Y VERIFICADO 29-09** (build+recreate backend/frontend, logs limpios, HTTP 200). Agrupación por (viaje/IT + máquina), criterio jerárquico calidad→diámetro→forma→largo con degradación a "Forma n°: varios"; aplica a Gantt y Bolsa; ajuste de duración manual pasa a operar sobre el grupo. **NO retroactivo**: `CAJITA_VIAJE_VIGENTE_DESDE=2026-09-29` en `backend/.env` — rige desde la corrida de mañana martes 08:10 en adelante. 16/16 tests nuevos + 5/5 regresión B42v2 verificados independientemente por Miaude (no solo por CCa). Badge "N ITs"→"N cajitas" corregido (label, sin cambio de prop). Decisión completa en `MAPA_DECISIONES_SPP.md` sección 3b-2 (GAN2-01..08). **Manuales v2 CERRADOS 29-09** (commits `a2a3a4c` + `05388f8`, MontuMS): `MANUAL_USUARIO_SPP.md`→v2.1, `GUIA_RAPIDA_JEFE_PLANTA.md`, `MANUAL_TECNICO_SPP.md` (sección 4.9 nueva), `CAPTURAS_PENDIENTES.md` — investigación en código confirmó que la alerta de "serie ≥80%" del Motor es independiente de esta agrupación, no cambia. **Pendiente real, no cerrado:** verificación visual de Montu de la corrida de mañana martes | `programacion.py`, `GestorProgramacion.tsx`, `test_cajita_viaje.py` | agentes/CCa_cajita_viaje_20260929.md, agentes/CCa_manuales_cajita_viaje_20260929.md |

## Protocolo de deploy y commits — clarificado 24-09 (noche), con acuerdo de Montu

**Contexto que lo motiva:** mientras el SPP no tiene usuarios reales en producción, Montu decide que el modo de trabajo por defecto es desplegar e iterar: si al revisar aparece algo NO bloqueante, se aborda después; si es bloqueante, se detiene. No hace falta pedir permiso para esto en cada ocasión — es la postura vigente mientras no haya usuarios reales.

**Por qué un cambio en una rama no se ve en el navegador:** una rama/worktree sin mergear a `master` y sin reconstruir los contenedores (backend y/o frontend, según qué se cambió) nunca se refleja en pantalla, sin importar el caché del navegador. Ver el cambio requiere, en este orden: (1) mergear la rama a `master`, (2) `docker compose build`/`up` del contenedor afectado.

**Quién ejecuta el deploy:** no hay una regla escrita de "solo la Coordinadora aprieta el botón" — lo que sí existe es que ella otorga el turno, porque es quien tiene visibilidad de las ventanas activas en paralelo (qué rama, qué worktree, qué archivos toca cada una). Esa visibilidad es la que decide si un merge+rebuild es seguro en ese momento, no la mecánica del comando en sí.

**El riesgo real a chequear antes de cada rebuild — NO es choque de ramas.** Git resuelve los conflictos de código al momento del merge; eso no es un problema especial. El riesgo real y más inmediato es operativo: si otra ventana tiene en ESE momento un proceso activo contra el contenedor compartido (`optifierro-backend` u otro) — un `docker exec` corriendo, un arnés de pruebas a medio camino — un rebuild/restart se lo corta sin aviso. Por eso, antes de otorgar un turno de deploy, la Coordinadora confirma con las demás ventanas activas si tienen algo corriendo contra el contenedor en ese instante (chequeo de segundos, no un freno del trabajo).

**Procedimiento acordado:** la ventana que quiere desplegar pide el turno a la Coordinadora; ella confirma que ninguna otra ventana tiene un proceso activo contra el contenedor compartido; se otorga el turno; se mergea la rama a `master` y se reconstruye; se verifica (funcional y visual) antes de otorgar el siguiente turno.
**Ola 2:** B16 (tras commit de V1 y V2 + spec V4). **Ola 3:** B44 (tras B35 y B16).

## Hallazgos verificados por la Coordinadora (23-09)
- B35: `git log` de TO (checkout real) termina en `ff00b59` (B34, 22-09); no hay commit de B35 y `git status` no muestra `programacion.py` ni `GestorProgramacion.tsx` modificados. Afirmacion "B35 corregido y desplegado" del prompt de continuidad NO respaldada por git — pendiente veredicto de CCa-1.
- B26: commits `77bc809` y `818bc18` (21-09) ya renombraron a "Produccion por Maquina", agregaron filtro largo y ton/hora por quintil — B26 NO parte de cero.
- Graphify (`~/graphify-workspace/optifierro`) en HEAD `ff00b59`, igual que TO: vigente.
- A14 no existe en la tabla del Grupo A de `pendientes_sistema_planificador.md` (salta A13 -> A15): reponer antes de la Fase 6.

| V5 (ventana B42 v2, hallazgo de QA) | B42 v2: cajita = etiqueta | DESPLEGADO Y VERIFICADO 24-09 (`cc5cf7e` merge + `0553f5f` sync UI + `f430b75` fix Largo->mm). Revision visual de Montu: sin bloqueo. B47 (zoom timeline) nace de esta revision, post-entrega | `motor_v2.py`, `programacion.py`, `database_cubigest.py`, `GestorProgramacion.tsx` (liberados, ya no bloqueados) | agentes/B42_v2_spec.md |
| CCa-15 (QA-A) | Universo de compromisos | TERMINADO 24-09. 5 hallazgos: QA-A-01 BLOQUEANTE (ventana fija -30d/+21d oculta 37.492 etiquetas atrasadas y 28.469 "muy futuras" en Cerrillos) y QA-A-02 BLOQUEANTE (Compromisos Futuros vs Proximas Semanas: kg distintos, >2x, para la misma ventana) **SIGUEN SIN CORREGIR** — depende del diseno de V6. QA-A-03/04/05 (ALTO/MEDIO) tambien sin corregir | ninguno (solo diagnostico) | agentes/QA_A_universo_20260924.md |
| CCa-16 (QA-B) | Secciones operativas | TERMINADO 24-09. Los 2 hallazgos criticos (averias cruza plantas, inyeccion SQL) CORREGIDOS y desplegados (`95ea2fd`). Sin corregir: badge "datos suficientes" enganoso en Produccion por Maquina, ton/hora 10-50x bajo (B26-B), y `capacidad_mh` sospechosamente igual en las 3 plantas (no concluyente, revisar) | ninguno (solo diagnostico) | agentes/QA_B_operativo_20260924.md |
| CCa-17 | Sync unificado + job horario A4 | TERMINADO e INTEGRADO 24-09 (`0e443da` backend, `0553f5f` UI). Job horario **ENCENDIDO 26-09** (`SYNC_HORARIO_ACTIVO=1`) — ver PENDIENTES CONSOLIDADOS. **Sesion de diseno 26-09 (los 3 puntos pendientes #3/#4/#6):** punto #3 (blindar fallo silencioso de `_obtener_pids_pendientes`) resulto YA RESUELTO como efecto colateral del fix QA-A-01 de hoy (ahora propaga `RuntimeError` en vez de `[]`). Puntos #4 (refactor scheduler al Cuadro) y #6 (unificar ventana -30/+21) se evaluaron juntos: Miaude propuso retirar el scraper `scraper_cuadroprogramacion.py` y usar SQL directo como fuente unica — **Montu decidio NO hacerlo**: se queda con el scraper para el Cuadro de Programacion (trae prioridad/status/observacion que la consulta directa no tiene), solo sube la cadencia del job a **cada 30 min** (commit `0ad166a`, desplegado y verificado). Puntos #4/#6 quedan formalmente ABIERTOS pero DESCARTADOS de por ahora — no se persigue el rediseno | `main.py` (cron `*/30`) | agentes/CCa17_sync_20260924.md |
| CCa-18 | B44(b): capacidad real por maquina | TERMINADO e INTEGRADO 24-09 (`5679dc9`). Verificado: campo presente, FP-LC ausente, sin efecto en el Motor | ya integrado | agentes/CCa18_b44b_20260924.md |
| V6 (ventana de diseno, sin codigo) | Reglas de fecha del universo (atrasadas, proximas, "muy futuras") | SPEC CERRADA 24-09 con Montu: atrasada valida 1-30d / suciedad >30d, proxima 0-21d, lejana normal 22-60d, muy futura >60d o (horizonte reprogramacion >120d y fecha >21d). Leyenda UI acordada. `TOP 2000` de `_obtener_pids_pendientes` YA TRUNCA hoy en Cerrillos (2.231 filas medidas sin limite) — riesgo a resolver antes de ensanchar ventana. Registrado en MAPA_DECISIONES_SPP (UNI-01..05, PENDIENTE). Archivos libres para implementar: los 4 endpoints del universo + 2 componentes frontend + `database_cubigest.py`/`programacion.py` (ya no bloqueados, B42 v2 desplegado) | ninguno (solo diseno) | agentes/UNIVERSO_FECHAS_spec.md |
| R1 (worktree `universo-fechas`) | Modulo `universo_fechas.py` (V6 seccion 5, fundacional) | TERMINADO y VERIFICADO 24-09: 11/11 tests, firma `clasificar_fecha(fecha_despacho, horizonte_reprog=None, hoy=None)`. Copiado por la Coordinadora a los 3 worktrees dependientes 25-09, import confirmado en los 3 | archivo nuevo | agentes/CCa_universo_fechas_20260924.md |
| R2+R2b (worktree `qa-a03-mp`) | QA-A-03: Materia Prima sobreestimaba demanda (939k/115k sin filtrar) | CERRADO 25-09. Filtro avance<100 + universo: Cerrillos 665.445 kg demanda, muy_futura 236 ITs/5.117.400 kg aparte con leyenda. Verificado end-to-end real (no simulado) contra Cubigest, coherencia exacta total=demanda+suciedad+muy_futura en las 3 sucursales | materias_primas.py, database_cubigest.py | agentes/CCa_qa_a03_mp_20260924.md (secc. "Cierre 25-09") |
| R3 (worktree `proximas-semanas`) | QA-A-02 mitad "Proximas Semanas" | TERMINADO 24-09, verificado cruzado 25-09: coincide con Compromisos Futuros para rango identico (189.345,0 vs 189.345,7 kg, dif. 0,0004%). Hallazgo aparte: "semana 1" son rangos de fecha DISTINTOS por defecto entre las 2 pantallas (calendario lun-dom vs hoy+6d) — no es bug de datos, es definicion de UI a decidir | calendario_futuro.py, CalendarioFuturo.tsx | agentes/CCa_proximas_semanas_20260924.md, agentes/QA_cruzada_semana1_20260925.md |
| R4 (worktree `vista-semanal-qa`) | QA-A-01 (bloqueante) + QA-A-02 mitad "Vista Semanal" + TOP 2000->3000 + error visible Cubigest | TERMINADO 24-09, BUG encontrado por QA cruzada 25-09 y CORREGIDO por la Coordinadora: `clasificar_fecha` recibia string en vez de `date` en programacion.py, fallaba silencioso (792 etiquetas en 0). Fix verificado con 5 casos sinteticos (sin Cubigest disponible desde esta sesion, ver bug de encoding abajo) | programacion.py, compromisos_semanales.py, VistaSemanal.tsx | agentes/CCa_vista_semanal_qa_20260924.md (addendum 25-09) |
| Hallazgo suelto 25-09 (RESUELTO) | `database_cubigest.py:~86/~105`: `print` con emoji ❌ en manejo de error de `connect()`/`execute_query()` reventaba con `UnicodeEncodeError` bajo consola Windows cp1252, enmascarando el error real de conexion a Cubigest | RESUELTO 25-09 por la Coordinadora (pedido directo de Montu, "nunca tierra de nadie"): emoji reemplazado por `[ERROR]`, mismo estilo que `[WARN]` ya usado en el archivo | database_cubigest.py (worktree `qa-a03-mp`) | agentes/CCa_qa_a03_mp_20260924.md (addendum 25-09 #2) |
| Unificacion semana 1/2/3 (RESUELTO) | Proximas Semanas usaba rolling `hoy..+6d`, Compromisos Futuros usa semana calendario lun-dom (`_lunes_de_semana`) — Montu pidio unificar adoptando el criterio de Compromisos Futuros para ambas | RESUELTO 25-09 por la Coordinadora en el worktree `proximas-semanas`: `lunes_semana1`/`domingo_semana3` reemplazan el rolling; reordenada la clasificacion para que dias ya pasados de la semana en curso no caigan en "atrasadas". Verificado: calculo real hoy (25-09) da lunes=21-09, domingo_semana3=11-10, coincide con `_lunes_de_semana(0)` | calendario_futuro.py (worktree `proximas-semanas`) | agentes/CCa_proximas_semanas_20260924.md (addendum 25-09) |
## DEPLOY 25-09 — las 5 ramas integradas y en produccion

Turno de deploy otorgado por Montu 25-09. Orden de merge (fast-forward limpio, sin conflictos, los 5 sets de
archivos son disjuntos salvo la dependencia comun en `universo_fechas.py`):

`f430b75` (base) -> `625cc8b` (universo-fechas) -> `3ee59fa` (qa-a03-mp) -> `3ffa0e1` (proximas-semanas) ->
`f38999d` (vista-semanal-qa) -> `52568d1` (gantt-label-swap) = **master actual**

Push a `origin/master` (GitHub RodMontu/Optifierro-V2) confirmado. `docker compose build --no-cache backend
frontend && up -d` — build de frontend corrio `tsc -b` real sin errores (valida los 3 cambios de frontend:
CalendarioFuturo.tsx, VistaSemanal.tsx, GestorProgramacion.tsx). Backend arranco limpio, sin errores de
import de `universo_fechas.py`. Verificado en vivo contra el backend real (no simulado):
- `/api/calendario-futuro?sucursal_id=10` -> semana 1 = "21 sep – 27 sep", 713 kg — coincide exacto con la
  semana calendario de Compromisos Futuros (antes hubiera mostrado ~189k kg con el rolling hoy+6d viejo).
- `/api/compromisos-semanales?sucursal_id=10&semana_offset=0` -> `lunes:"2026-09-21", domingo:"2026-09-27"`
  — misma semana exacta que calendario-futuro. Unificacion confirmada en produccion, no solo en el fix.
- `/api/programacion/semanal?sucursal_id=10` -> responde con datos reales, sin error.

Worktrees y ramas locales de las 5 tareas eliminados (merge completo, nada pendiente). `master` es la unica
copia de trabajo activa en TO.

**Pendiente para otra sesion (no bloqueante):** Fase 3 (compromisos jefes de planta), Fase 4 (decision de
Montu sobre A4/job horario), Fase 5 (QA-B: badge "datos suficientes" enganoso, ton/hora bajo B26-B,
`capacidad_mh` sospechoso), Fase 6 (A14 docs), B13/B6 (cierres administrativos), B47 (zoom timeline,
post-entrega). Regresion visual B44a/B43 con mouse real: Montu aun no la reverifico tras el merge de B42 v2.

---

## PENDIENTES CONSOLIDADOS — al cierre de esta ventana (registrado 26-09, ver nota de fecha abajo)

**Nota de fecha:** esta ventana uso "25-09" en commits/nombres de archivo por un desfase de reloj no detectado
a tiempo; la fecha real de estos hallazgos y del deploy es 26-09-2026. No se renombraron archivos ya creados.

**URGENTE — RESUELTO 26-09 al arranque de esta ventana:** `ssh TO "echo PING"` responde, `git log -1` en TO
confirma `52568d1` (ultimo estado esperado de `master`), `docker compose ps` muestra `optifierro-backend` y
`optifierro-frontend` arriba hace 32h sin reinicio, `git worktree list` limpio. Fue un hiccup pasajero de red
o TO durmiendo, no una caida real — el deploy de las 5 ramas sigue en pie tal como se documento.

**Decisiones de Montu, no tareas de codigo:**
- A4 / job horario automatico: **ENCENDIDO 26-09** (`SYNC_HORARIO_ACTIVO=1` en `backend/.env`, contenedor recreado con `--force-recreate`). Verificado con `POST /api/sync/ejecutar` manual: las 3 sucursales OK en universo y en Cuadro OptiSteel (Cerrillos incluido — el error 500 conocido de A13 es intermitente, no ocurrio en esta corrida). Corre automatico Lun-Sab 06-22h, minuto :05. Nuevo requisito de cajas grises (arriba) ya resuelto antes de encenderlo.
- B44a: **CERRADO 26-09** (Montu, se funde en B44 general). B43: **sigue ABIERTO** — fin de semana sin trabajos, no se pudo hacer QA visual del ribete; hallazgo aparte sin confirmar (Bolsa de Trabajo mostrando cajita con IT en vez de Etiqueta, a monitorear).
- Avisar a Jose Auger (Cerrillos): mismo problema de datos de IT 339 (fuera de ventana/sin piezas cargadas) — **CERRADO 26-09**: Montu lo hace personalmente cuando lo vea (estima martes 29-09), no requiere accion nuestra.

**QA-A (CCa-15) — 3 de 5 cerrados hoy (QA-A-01/02/03), sin tocar:**
- QA-A-04 y QA-A-05 (ALTO/MEDIO) — detalle en `agentes/QA_A_universo_20260924.md`, leer antes de asignar.

**QA-B (CCa-16) — 2 criticos cerrados, sin corregir:**
- Badge "datos suficientes" enganoso en Produccion por Maquina.
- Ton/hora 10-50x bajo (B26-B).
- `capacidad_mh` igual en las 3 plantas — no concluyente, revisar si es bug o coincidencia.

**Trabajo parcial:**
- B38: no se oculta en el Gantt ya agendado.
- B39: solo trazabilidad de fuente; falta la fusion SQLite/Cubigest (punto 2 del encargo original a CCa-9). **Aclaracion Montu 26-09**: el punto no es solo reflejar Averias en la Gantt — hay que verificar que lo mostrado realmente conversa (esta sincronizado) con lo que el scraper extrae de Cubigest.
- CCa-17: **CERRADO 26-09** (sesion de diseno corta con Montu). Punto #3 ya estaba resuelto (efecto colateral
  QA-A-01). Puntos #4/#6: Montu decidio NO retirar el scraper del Cuadro (trae prioridad/status/observacion
  que la consulta directa no tiene) — solo subio la cadencia a 30 min (`0ad166a`, desplegado). Quedan
  formalmente abiertos pero descartados de por ahora, no se persigue el rediseno.

**Cierres administrativos:** B13 y B6 — **CERRADOS 26-09** en `pendientes_sistema_planificador.md`, confirmado
por Montu (B13: probo el SPP 25-09 sin problema de extraccion de Etiquetas, queda monitoreando dia a dia; B6:
no lo recuerda, no se retoma).

**Documentacion:**
- A14/A12 (`docs/entrega/`): **decision Montu 26-09 — se deja en espera hasta tener todo el sistema resuelto y
  terminado, no tocar aun.** (27 "POR CONFIRMAR" y secciones "PENDIENTE DE CIERRE" siguen sin actualizar por diseño).
- `MAPA_DECISIONES_SPP.md`: **ACTUALIZADO 26-09** — seccion 3c paso de `PENDIENTE` a `VIGENTE` (UNI-01..05
  implementadas y desplegadas).
- B47 (zoom horizontal Gantt): **CERRADO Y DESPLEGADO 27-09** (`bd11c3f`) — ver fila CCa-21 arriba. Pendiente
  solo una pasada visual de Montu para el ajuste fino de la sensación de arrastre/centrado, no bloqueante.

**Cabo suelto viejo, probablemente resuelto pero nunca cerrado formalmente:** CCa-5 (B16 capacidad) quedo
anotado el 23-09 como "pendiente verificacion real 08:10 de manana" — esa manana ya paso hace dias, nadie
registro el veredicto.

**No bloqueante, post-entrega:** Fase 3 (compromisos jefes de planta: B40 descuento MP por avance, B41
asignacion default Coronel, ambos sin disenar aun — necesitan sesion con Montu como V4/V6), B47 (zoom
horizontal del timeline, sin diseno de UI).
