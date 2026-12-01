# SPP — Plan de trabajo por ondas (v1, aprobado por Montu 2026-11-14 21:08)
Origen: minutas 04/05-nov de Calama, Coronel y Cerrillos + dictado de Montu 14-nov. Coordinador: Mi TI (ventana coordinadora). Ejecutores: CCa (cuenta secundaria) en paralelo, Carlitos3.6 para datos de Cubigest.

## Reglas de esta campaña
- Todo cambio aplica a las 3 plantas salvo que Montu diga lo contrario.
- Worktrees en el Mac Studio: ~/spp-work/<carril> (rama feat/<carril> desde b8a0e97; repo bare ~/spp-work/repo.git; venv Python 3.11 ~/spp-work/.venv). CCa: commits locales en su rama, sin push. Merge/push/deploy solo tras revisión del diff de cada ola por Montu.
- CCa en paralelo como procesos administrados (salida a ~/spp-work/reportes/*.log), máx. 3-4. Generador ≠ evaluador (carril H).
- CCa: TO solo lectura; Cubigest SOLO METADATOS, registrados como tales en la bitácora. Datos de negocio de Cubigest: Carlitos3.6.
- Graphify: consulta antes de cada carril, regeneración tras cada merge.
- Cada reporte de agente trae ficha de esfuerzo → SPP_REGISTRO_INFORME_GUSTAVO.md (sin tiempos).

## Decisiones de Montu (14-nov)
- Setup por cambio de diámetro: 25 min fijos, 3 plantas.
- Diámetro: cada máquina mantiene un diámetro toda la jornada salvo agotamiento o urgencia.
- Operador: una máquina por jornada. Maestro (pestaña Maestros) si está configurado (Calama, Cerrillos); en blanco = rotación día a día (Coronel, política de Nelson). Competencias siempre mandan. Rotación por defecto: no repetir la máquina del día hábil anterior si hay otra apta.
- Acero grueso: corte primero (cuello de botella). "Operador de corte fijo toda la jornada": se valida con datos de Cubigest (Carlitos C2) antes de fijarlo.
- Jerarquía: atrasados → día en curso → adelantados solo con capacidad remanente.
- Corte previo: en corte grueso, primero lo que lleva doblado/curvado posterior; barras rectas al final.
- Turno noche: lo determina GeoVictoria (hoy solo Cerrillos); sin personas de noche no se programa noche; nunca "usar todos" en silencio.
- Cajitas: agrupar por diámetro y largo idéntico (largo REAL, campo que ya calcula Cubigest).
- Indicadores (N1): t producto terminado / t producto sin terminar / carga por máquina (se mantiene). Terminado = la tarea cierra el último paso de la ruta (limitación conocida en grueso hasta resolver 3 etapas).
- CER 108 (curvadora manual Calama): alta local en el SPP con marca "manual, no está en Cubigest".
- Fase 2 (solo backlog e informe): tiempos no productivos (descarga camiones, despacho, averías), ayudantes y muestreo, Ø16 rollo/barra sin datos de planilla, materia prima.
- Autoaprendizaje: pendiente INTERNO, diseño pronto, NO va en el informe a Gustavo.

## Carriles
A presencia (feat/presencia) · B motor-jornada (feat/motor-jornada, dueño exclusivo de motor_v2.py) · C cajitas-largo · D indicadores-carga · E catalogo-cer108 · F ingesta-cuadro · G datos Cubigest (Carlitos3.6) · H banco-pruebas (evaluador).

## Ondas
- Ola 0: RCA y línea base (A, F, H, G-C1 metadatos, G-C2 cortadoras) + inspección manual de Montu de una pieza compleja (letras a..n).
- Ola 1: A, B (B1-B5), C1, D, E → integración integ/ola1, Graphify, revisión de diff de Montu, deploy único, validación con jefes de planta.
- Ola 2: B split automático (P13), C2 largo real, F corrección, E2 competencias curvadora; P4 y P21 con transcripciones en bruto.
- Ola 3: ruteo por geometría (P5 Forma 2, curvatura→curvadora incl. Ø22→CER 108, P14 pata FÓRMULA 12 con límites de jefes de planta, P20 umbral estribadoras), P19 D7, debate de calibración de duraciones (P16b).
- Ola 4: P23 flujo 3 etapas, video tutorial, informe a Gustavo.
