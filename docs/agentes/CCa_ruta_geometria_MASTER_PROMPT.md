# MASTER PROMPT — CCa: Ruteo de formas sin historia por geometría (SPP / OptiFierro)
Lee primero `docs/SPEC_MOTOR_RUTA_FORMAS_NUEVAS.md` (contrato). Este prompt define cómo ejecutar F0–F3; F4–F5 solo con orden expresa de Montu.

## Contexto
Repo RodMontu/Optifierro-V2, rama `cajita-viaje-deploy`, TO (Windows + Git Bash, `/c/Users/OptiFierro/Desktop/optifierro`). Backend FastAPI/Python 3.11, Motor en `backend/motor_v2.py` (`resolver_ruta`, `_buscar_ruta_historica`, `_fallback_ad/_ag`, `ajustar_ruta_por_avance`).

## Reglas duras
1. Graphify (`~/graphify-workspace/optifierro` en el Mac Studio): consultar ANTES de proponer cambios en código de OF/TO y regenerar DESPUÉS; el grafo vale solo si `built_at_commit` = commit actual.
2. Cubigest es SOLO LECTURA absoluta (solo SELECT). Registrar cada acceso en `~/MontuMS/docs/bitacora_accesos_torres_ocaranza.md` (siguiente número: 31).
3. NO commit ni push sin que Montu revise el diff. NO desplegar en F0–F3 salvo orden expresa.
4. Despliegue (cuando se ordene): solo `docker compose build --no-cache && docker compose up -d`, nunca `restart` para código. Durante builds, el cambio sin revisar de `motor_v2.py` (lc) debe estar en stash.
5. Sin credenciales en código. Sin tocar `optifierro_v2.db` de producción (usar BD temporal en tests).
6. Cada cambio: entrada en `~/MontuMS/docs/LOG_CAMBIOS_2026.md` (arriba, más nuevo primero) con respaldo `.bak_pre_*` previo; bloque exacto para Changelog/GitHub.
7. Prohibido el voseo en cualquier texto (siempre tú).
8. Procesos largos: sincrónicos o en llamadas separadas; no dejar jobs en background sobre ssh.

## Tareas atómicas
### F0 — Línea base (solo lectura)
Ejecuta `backend/bench_operadores.py` (archivo sin versionar; léelo antes) para Calama, Cerrillos y Coronel, turnos día/noche, fecha actual. Guarda salida en `docs/agentes/CCa_ruta_geometria_F0_baseline.md`. No modifiques nada.

### F0b — Re-validación con ruta física (solo lectura, ventana horaria PTS)
Lee SPEC §2b. `matriz_rutas.json` (congelado 2026-03-19, NroPasos=1) NO sirve para orden de etapas. Prepara (no ejecutes fuera de 05:00–08:00 / 18:00–20:00 ni sin orden de Montu) una query SELECT agrupada por `detallePaquetesPieza.Etiqueta` sobre PIEZA_PRODUCCION para acero grueso, por lotes mensuales, y un script de análisis que cruce ruta física vs. geometría (tramos/radios). Entrega el script y el plan de ejecución; la ejecución la autoriza Montu.

### F1 — Módulo nuevo `backend/ruta_geometria.py` + tests
- `inferir_etapas(tramos: list[float], radios: list[float], diametro: int) -> list[str]` (puro, sin I/O): aplica §4 reglas 1–3 (devuelve etapas lógicas: "CORTE","DOBLADORA","CURVADORA"). Tramos = valores de a..j ≠ 0 tras convertir varchar→float (vacío/"" /no numérico = 0). Radios = k..n.
- `GeometriaProvider`: dado `id_forma` (y `id_detalle_forma`/`IdPieza` si están en el Cuadro), obtiene UNA fila de `DetalleForma` por SELECT (preferir `Piezas.IdDetalleForma`; si no, `TOP 1 ... WHERE IdForma=? ORDER BY Id DESC`). Caché TTL 15 min por forma (patrón de `_tiene_dobleces_esperados`). Fallo → None + `logger.warning`.
- Tests `backend/test_ruta_geometria.py` (unittest, hermético, sin red): casos de §3 (T=1,R=0→CORTE; T>1,R=0→CORTE+DOBLADORA; T>1,R≠0→CORTE+DOBLADORA; T=1,R≠0→CORTE+CURVADORA; varchar vacío; valores no numéricos; fallo del provider).
- Criterio de salida: tests OK.

### F2 — Integración mínima detrás de flag
- En `resolver_ruta`: tras agotar la ruta histórica y solo si `diametro > DIAMETRO_AD_MAX` y `os.environ.get("SPP_RUTA_GEOMETRIA")=="1"`: obtener geometría, `inferir_etapas`, mapear cada etapa a máquina (activa, acepta diámetro, sin avería; DOBLADORA_DEFAULT[sucursal] preferente; curvadora = máquina cuyo nombre contenga "curv" en MAQUINAS_ACTIVAS de la sucursal).
- Etapa sin máquina apta → ruta vacía + razón de bolsa "forma sin historia: falta máquina para <etapa>".
- Devolver el flag `ruta_inferida` sin romper la firma pública: extiende el retorno de forma compatible (p. ej. atributo/dict adicional) y ajusta TODOS los llamadores; consulta Graphify para listarlos.
- Flag apagado = comportamiento idéntico al actual (test de regresión).
- Replay (script de solo lectura, `backend/replay_ruta_geometria.py`): sobre `matriz_rutas.json` (930 combinaciones) ignora la historia y compara etapas inferidas vs. reales; reporta matriz de confusión. Criterios: T=1,R=0 → 100 % corte; recall dobladora/curvadora ≥ 94 %; lista las discrepancias.

### F3 — Visibilidad
Marca `ruta_inferida` en el payload (y una alerta de "forma nueva sin historia" visible al usuario, requisito de diseño original) de programación y en la razón de bolsa; indica qué archivos del frontend la mostrarían (no modifiques UI sin confirmar).

## Entregables y reporte
- Diff completo + resultados de tests + replay + baseline F0, sin commitear.
- Impacto según Graphify (archivos/funciones afectados) y bloque de Changelog.
- Lista de hallazgos que contradigan el SPEC (p. ej. radios con significado distinto al declarado) — detente y repórtalos antes de seguir.
