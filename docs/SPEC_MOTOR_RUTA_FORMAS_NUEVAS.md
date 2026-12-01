# SPEC — Ruteo de formas sin historia por geometría (Motor SPP)
Fecha: 2026-11-04 · Autor: Mi TI · Estado: ACEPTADA por Montu como punto de partida (regla) · Motor NO modificado.

## 1. Problema
`resolver_ruta` (motor_v2.py) hoy: FP-LC > ruta histórica (matriz_rutas.json, luego rutas_por_forma) > fallback por diámetro > vacío.
Fallback actual: AD (Ø≤16) → 1 máquina estribadora/EURA; AG → solo línea de corte (la etapa siguiente "la determina Cubigest").
Una forma nueva (o sin producción en ~2 años) con dobleces o curvado queda planificada sin dobladora/curvadora: subestima carga y puede asignar a máquina inadecuada.

## 2. Fuente de geometría (evidencia, Cubigest solo lectura, 2026-11-04)
- Documentación: `auditoria_cerrillos_2026/esquema_cubigest_tablas_OT.txt` (repo TO) y `docs/handoff_actual.md`.
- **Fuente elegida: `DetalleForma`** (por pieza; enlace exacto `Piezas.IdDetalleForma`). Campos: `a..j` = largos de cada tramo recto (mm, varchar; vacío o 0 = tramo inexistente); `k,l,m,n` = **radios de curvatura** (real; fuente: Roberto, anotación de Montu 2026-11-04; 0 = sin radio).
- `DetalleFormas` (X,Y,NroPunto,EsAngulo) **NO es geometría del fierro**: son coordenadas de pantalla (≈0–120) de las etiquetas de cotas ('N') y ángulos ('A') sobre la imagen. Uso permitido: verificación cruzada del nº de tramos (coincide con tramos de a..j en 901/930 casos). Descartada para ángulos/radios.
- `DoblezPiezas`: cobertura 101/339 formas y baja precisión → solo apoyo opcional, no decide.
- Corrige el supuesto de la Fase 4 del handoff (derivar ángulos/radios desde X,Y).

## 2b. ADVERTENCIA — calidad de la historia que usa el Motor (hallazgo 2026-11-04)
- `backend/matriz_rutas.json` es un archivo estático generado el **2026-03-19** por `extractor_rutas.py` con ventana de **12 meses** (≈mar-2025 a mar-2026). Toda forma producida por primera vez después de esa fecha no está en él.
- Ese extractor agrupaba por `dp.id` en vez de `dp.Etiqueta`: **`NroPasos=1` en el 100 % de las 2.133 combinaciones** (causa raíz CERRADA en `actualizaciones_plan_motor_tiempos.md`, pero el JSON NO se regeneró). La "ruta histórica" del Motor es por tanto de **una sola máquina** (la más frecuente entre pasos), nunca multi-etapa. En Cubigest real, ≈15,5 % de las etiquetas de acero grueso de Cerrillos (último mes) pasan por más de una máquina.
- `rutas_por_forma` (SQLite) viene de `LOG_PIEZA_PRODUCCION` (`migrate_rutas_forma.py`, sin filtro de fecha) y el Motor solo usa `ruta_log[:1]`.
- Consecuencia: la validación de la sección 3 clasifica por "máquina más frecuente registrada", no por la ruta física completa. Es una aproximación válida para decidir "¿requiere dobladora/curvadora?", **no** para el orden de etapas. Debe re-validarse con datos agrupados por Etiqueta (ver F0b).
- Efecto en "formas sin historia": con ventana de 12 meses y archivo congelado en marzo, el universo sin historia es mayor al de "formas no producidas en 2 años". En marzo Montu pidió originalmente 6 meses de historia por cambios de máquinas/operadores/sucursales.

## 2c. Requisitos de diseño original relevantes (grabación Montu–Roberto, 2026-03-09)
- Jerarquía de objetivos del Motor: **1) cumplir fechas con clientes, 2) aumentar producción**. Es la función objetivo de OPT-MOTOR-01 (hoy el Motor es voraz sin objetivo).
- Alerta ante elemento nuevo: si aparece un operador, máquina o dato faltante (diámetros de máquina, máquinas de operador), el sistema debe **alertar** para que el usuario lo incorpore. Aplica también a **forma sin historia**: además de inferir la ruta, avisar. (Pendiente verificar qué parte existe hoy.)
- Ejecución: 08:00 L–V (Cerrillos también 20:00 para turno noche) y botón Reprogramar; cuadre con INET al cierre de la jornada.
- Conexiones a bases de datos con IP configurable por variable de entorno (INET y Cubigest podrían separarse de servidor).

## 3. Validación histórica (930 combinaciones sucursal-forma-diámetro, ruta más frecuente de matriz_rutas.json; IDs de máquina → nombre vía MAQUINA)
Acero grueso (Ø>16), 308 combinaciones. T = nº de tramos con largo ≠ 0 en a..j; R = algún radio (k..n) ≠ 0:
| Caso | Resultado histórico |
|---|---|
| T=1 y R=0 | 17/17 solo corte |
| T>1 y R=0 | 93/93 dobladora |
| T>1 y R≠0 | 167 dobladora · 11 curvadora · 3 solo corte |
| T=1 y R≠0 | 12 curvadora · 5 dobladora (71 % curvadora) |
Dobladora/curvadora detectadas con T>1 ó (T=1 y R≠0): 271/288 (94 %); falsos positivos: 3/20 formas "solo corte".
Acotaciones: 1 pieza por forma (la más reciente); radios ≠0 también aparecen en rutas con dobladora (167 casos) → **R≠0 por sí solo NO implica curvadora**; la separación dobladora/curvadora con T>1 queda sin resolver (pendiente: calibrar con la magnitud del radio, ver F4).
Acero delgado (Ø≤16): 622 combinaciones; ruta casi siempre estribadora/EURA (487); dobladora 23, curvadora 4 → se mantiene el fallback actual.
Curvadora en historia: solo Cerrillos (19) y Coronel (8). Calama: ninguna (la curvadora no existe en Cubigest; escalado por Montu a Gerencia Operaciones y TI).

## 4. Regla de decisión (v1, acero grueso, solo si `sin_historial`)
1. T=1 y R=0 → [CORTE]
2. T>1 → [CORTE, DOBLADORA]  (si además R≠0 se registra `radio_presente=True`; sin cambiar de etapa en v1)
3. T=1 y R≠0 → [CORTE, CURVADORA]
4. Máquina por etapa: activa (MAQUINAS_ACTIVAS + estado de averías), acepta el diámetro, sin restricción dura de largo violada. Dobladora preferente: DOBLADORA_DEFAULT[sucursal] si cumple.
5. Si la sucursal no tiene máquina apta para una etapa → pieza a bolsa_sin_asignar con razón "forma sin historia: falta máquina para <etapa>". Nunca asignar en silencio a otra máquina.
6. Toda ruta inferida lleva flag `ruta_inferida=True` (visible en Gantt/Programación) hasta que exista historia real.
7. Compatibilidad de formas (`compatibilidad_formas`): para forma sin historia, **permitida si diámetro y geometría calzan**, con la marca de "ruta inferida" para validación del jefe de planta. (Decisión por defecto propuesta; Montu puede cambiarla.)
8. Si falla la lectura de Cubigest o no hay fila de geometría → comportamiento actual (fallback) + flag `geometria_no_disponible`; nunca romper la programación.
9. Acero delgado: sin cambios (fallback actual).

## 5. Decisiones abiertas (no bloquean F0–F3)
- D1: forma 58 Coronel: máquinas permitidas (hoy ruteo por diámetro).
- D2: ¿restricciones blandas pasan a bloquear? D3: ¿mandan las máquinas del Gestor o la lista fija MAQUINAS_ACTIVAS?
- D4: separación dobladora vs curvadora con T>1 y R≠0 (calibrar por magnitud de radio).
- D5: conectar `compatibilidad_formas`/rutas editables al Motor (prioridad 1 de Montu, siguiente etapa).
- D6: materia prima — Fase 2 (desconectada por decisión).
- D7: regenerar la historia de rutas: corregir `extractor_rutas.py` (agrupar por `Etiqueta`), ventana a definir (6 vs 12 vs 24 meses), refresco periódico en lugar de archivo congelado. Es la mejora más grande para formas conocidas y reduce los casos sin historia. Barrido masivo: solo en ventanas 05:00–08:00 / 18:00–20:00 (PTS).

## 6. Plan atómico
- F0 Línea base (solo lectura): `bench_operadores.py` → producción, atrasos y minutos ociosos por turno/planta, antes de cualquier cambio. Registrar números.
- F0b Re-validación con datos agrupados por Etiqueta (ruta física multi-etapa) para acero grueso, 1–2 plantas, dentro de ventana horaria PTS (05:00–08:00 / 18:00–20:00), solo SELECT, lotes por mes. Confirma o ajusta §4 (incluido el orden de etapas y dobladora vs curvadora). No bloquea F1.
- F1 Módulo nuevo `backend/ruta_geometria.py`: función pura `inferir_etapas(tramos, radios, diametro)` + `GeometriaProvider` (Cubigest SELECT-only vía `Piezas.IdDetalleForma`, caché TTL por forma, fallo silencioso). Tests unitarios tabla-dirigidos (casos de §3) sin red.
- F2 Integración mínima en `resolver_ruta` detrás de flag de entorno `SPP_RUTA_GEOMETRIA=1` (apagado por defecto); devuelve también `ruta_inferida`. Replay: sobre las 930 combinaciones ignorar historia y reportar matriz de confusión (criterio: T=1,R=0 → 100 % corte; recall dobladora/curvadora ≥ 94 %).
- F3 Bolsa con razón explícita + marca "ruta inferida" en API/UI (Gantt/Programación) + **alerta de forma nueva** (requisito de diseño original: avisar al usuario para que valide/incorpore la ruta).
- F4 Calibración: distribución de magnitud de radios por clase (dobladora vs curvadora) usando muchas piezas por forma; proponer umbral para D4.
- F5 Despliegue (`docker compose build --no-cache && up -d`), bench posterior vs F0, LOG + bitácora, Graphify regenerado y restamp.

## 7. Dependencias y riesgos
- `backend/motor_v2.py` tiene un cambio SIN REVISAR (fix lc: es_despacho_directo + LARGO_BARRA_MM) y archivos sin versionar (test_despacho_directo_barra.py, bench_operadores.py, test_bench_operadores.py). **Revisar/commitear ese cambio antes de F2** para no mezclar diffs.
- Latencia Cubigest: consultar solo para formas `sin_historial` y cachear.
- Graphify: consultar antes de F2 (impacto de resolver_ruta) y regenerar tras cada cambio real.
