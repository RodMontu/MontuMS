# Registro para el informe a Gustavo — SPP validación con jefes de planta (nov-2026)
Regla: se registra ESFUERZO e impacto por punto, SIN tiempos. Excluido del informe: autoaprendizaje (interno).
Formato por punto: Planta(s) origen · Problema · Causa raíz · Solución · Esfuerzo (componentes, investigación, pruebas, agentes) · Estado · Fase.

## Ya realizado antes de esta campaña
- FP-LC (paquetes de largo comercial fuera del flujo de corte) · Coronel/Calama, aplicado a 3 plantas · causa: largo en unidades mezcladas (metros Cubigest / mm Cuadro), la regla nunca disparaba con datos de Cubigest · normalización única de unidades + barra completa en grueso · commit b8a0e97 · validado 14-nov: 0 residual desde 06-nov · Fase 1.
- Largos ×1000 en la ficha (5.050.000 mm) · Coronel · misma causa · formateo normalizado · b8a0e97 · Fase 1.
- Diámetro visible en Bolsa de Trabajo · Calama · b8a0e97 · Fase 1.
- Duración estimada en el modal · Coronel · b8a0e97 · Fase 1.
- Persistencia del Gestor de Piezas (UPSERT) · Coronel · e44357c · Fase 1.
- Maestros de Calama clasificados como ayudantes en GeoVictoria · override temporal + regularización RRHH (Erick ya corregido en GV) · b8a0e97 · Fase 1.
- Depuración de dotación Calama y compatibilidad Coil 14M Ø22 · datos · Fase 1.
- Exportación Gantt Excel/PDF · 715b3b5 · Fase 1.

## Campaña por ondas (se completa a medida que cierran los carriles)

### Ola 0/1 (14-nov, rama integ/ola1, pendiente de revisión y despliegue)
Línea base medida con banco de pruebas propio (réplica de 5 días hábiles, 09–13 nov, 3 plantas) → antes/después en cada punto.
- **Integridad de presencia (P1)** · Cerrillos (caso 05-nov), aplica a 3 plantas · Causa raíz: clave de GeoVictoria caducada el 04-nov y respaldo silencioso a "todos" con datos viejos; además el turno noche se generaba aunque nadie estuviera de noche · Solución: distingue GeoVictoria caído (respaldo con alerta visible) de "sin personas" (vacío con alerta), guarda de fecha, turno noche detectado solo desde GeoVictoria · Esfuerzo: RCA en producción (asistencia, programaciones guardadas, logs), 3 componentes backend, 31 pruebas nuevas, 2 defectos adicionales corregidos en el respaldo · Fase 1.
- **Ingesta del Cuadro (P2)** · Coronel/Cerrillos · Hallazgo: la ingesta no pierde datos (Cuadro = importado, kg a kg); la diferencia 16–19 t vs 3,4 t es bruto vs pendiente (sin producido ni FP-LC) + posible criterio de fecha IT vs viaje (en verificación); HTTP 500 de Cerrillos fue del portal de Cubigest 05–09 nov · Solución: resumen diagnóstico semanal en cada importación · Esfuerzo: RCA de 7–10 días de logs y 4 tablas · Fase 1.
- **Motor de jornada (P6, P8–P11)** · 3 plantas · Setup 25 min; diámetro estable por máquina; operador estable (una máquina por jornada; Maestro si existe, si no rotación diaria; competencias mandan; corte primero); jerarquía atrasados → día → adelantados (ya se cumplía, ahora con pruebas); corte previo de lo que se dobla · Resultado banco: cambios de diámetro −33% a −53%; cambios de operador por máquina −75% a −98%; máquinas por operador 2,2–4,3 → 1,3–2,5 · Esfuerzo: lectura completa del motor (2,1 mil líneas), 5 incrementos con 38 pruebas · Fase 1.
- **Duplicación de carga en el adelanto (nuevo, K8)** · 3 plantas · Causa: el adelanto reprogramaba etiquetas que el motor ya tenía como atrasadas (kilos completos repetidos; hasta 23,5% de la carga de un turno) · Solución: exclusión por etiqueta · Resultado: duplicados 0 · Fase 1.
- **Cajitas por diámetro y largo real (P7)** · Coronel, aplica a 3 plantas · Causa: el largo era criterio degradable, no condición de corte (~40% de las cajitas multi-etiqueta mezclaban largos) · Solución: misma Ø + mismo largo real (Piezas.LargoReal de Cubigest, con normalización de unidades) · Fase 1.
- **Indicadores de carga (N1)** · 3 plantas · Producto terminado / sin terminar / procesamiento, en pantalla y en Excel/PDF; alerta de presencia visible · Limitación: "sin terminar" depende de rutas multi-paso (P19) · Fase 1.
- **Catálogo: CER 108 y edición de máquinas (P22, P3)** · Calama/3 plantas · Curvadora manual incorporada como máquina local marcada "no está en Cubigest"; bug: editar diámetros/hebras de una máquina modificaba máquinas de otras plantas con el mismo id interno (corregido); hallazgo: Carro de Corte de Calama configurado solo para 8–16 mm, por lo que el grueso de Calama se ruteaba a la Cortadora Manual (corrección de datos pendiente de aprobación) · Fase 1.
- **Análisis de cortadoras (decisión de diseño)** · Datos de producción de Cubigest (8 semanas): Calama y Coronel con un operador dominante en corte; Cerrillos con operador por turno rotando semanalmente.

### Ola 2 (15-nov, desplegada 016f064)
- **Averías: máquinas excluidas por error (Cerrillos)** · Causa raíz: la sincronización de avisos de Cubigest no actualizaba avisos antiguos que volvían a operativa; la curvadora Schnell (reparada el 09-nov) siguió excluida hasta el 15-nov y las Tecmor S40 figuraban "no liberadas" · Solución: re-sincronización por aviso y regla "manda la columna Estado de Cubigest (OP/DET)" · Resultado: las 11 máquinas de Cerrillos operativas, incl. curvadora y Tecmor · Fase 1.
- **Adelanto con el mismo operador en su máquina** · Coronel: cambios de operador por máquina −38% adicional · Fase 1.
- **Maestros de Calama**: regularizados en GeoVictoria por RRHH; se retiró el ajuste manual del SPP · Fase 1.

### Hallazgos de calidad de datos en Cubigest (insumo para gerencia; 30 días, 15-oct a 13-nov, 3 plantas)
- **Consignación incompleta de estaciones:** en acero grueso la gran mayoría de las etiquetas registra UNA sola estación (Cerrillos: 1.545 con 1 máquina, 201 con 2, 30 con 3+; Calama: 695 / 98 / 2; Coronel: 360 / 16 / 1), y la estación registrada suele ser la de doblado, no la de corte (Cerrillos: RoboMaster 60 sola en 845 etiquetas vs. Línea de Corte sola en 247; corte→doblado registrado solo 32 veces). El paso de corte se pistolea poco, lo que sesga a la baja toda medición de tiempos y cargas de corte.
- **Máquinas que trabajan pero no registran producción:** Coronel Curvadora 1 y 2; Cerrillos Dobladora Manual 3 y VRP 2 Schnell; Calama CER 108 (ni siquiera existe en el catálogo). El catálogo de tótems: en Cerrillos solo las máquinas de primera estación tienen tótem; en Coronel ninguna.
- **Semántica del avance (PIE_AVANCE):** solo toma 50 y 100; el 50 aparece únicamente en máquinas de corte (corte hecho de una pieza de dos etapas) y es poco frecuente.
- **Fechas:** ITs con fecha de entrega anterior a la de despacho (p. ej. CEO-40/42/44: entrega 26–29 oct, despacho 09-nov) y fecha de viaje vacía.
- Lectura de fondo (Montu): la operación prioriza producir sobre consignar; sin datos consignados no hay base para mejorar estándares ni planificar con precisión. Recomendación a gerencia: disciplina de pistoleo por estación y alta de máquinas faltantes en Cubigest.
