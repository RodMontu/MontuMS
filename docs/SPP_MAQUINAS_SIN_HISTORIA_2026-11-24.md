# SPP — Máquinas sin registro histórico suficiente en Cubigest (insumo informe Fase 1)
Fecha de corte: 24-11-2026. Fuente: catálogo MAQUINA de Cubigest + registros de PIEZA_PRODUCCION (últimos 90 días, desde 24-08-2026) + catálogo del SPP.
Nota: Cubigest registra como máximo 2 estaciones por pieza; en acero grueso la curvadora suele quedar fuera, por lo que los conteos de curvadoras están subestimados aunque la máquina trabaje.

## A. Máquinas que el SPP usa y que NO tienen historia (o casi) en Cubigest
| Planta | Máquina | Situación en Cubigest | Registros 90 d | Último registro | Efecto en el SPP |
|---|---|---|---|---|---|
| Calama | CER 108 (curvadora manual) | No existe en el catálogo de producción (solo en Averías) | — | — | Forzada en el SPP; sin base para asignarle trabajo (criterio por pieza: Fase 2) |
| Calama | Cortadora Manual | Registra poco | 95 | 23-11 | Rendimiento estimado con muestra chica |
| Coronel | Curvadora 1 | Casi sin registros | 3 | 04-09 | Sin rendimiento medible |
| Coronel | Curvadora 2 | Sin registros en 90 d | 0 | 14-01-2026 | Sin rendimiento medible (además, detenida) |
| Coronel | Dobladora 4 | Registra poco | 60 | 19-11 | Muestra chica (semioperativa) |
| Coronel | Línea Corte Coronel | Registra poco | 73 | 23-11 | Corte sub-registrado |

## B. Máquinas que existen en Cubigest pero NO están en el SPP
| Planta | Máquina | Registros 90 d | Último registro | Lectura |
|---|---|---|---|---|
| Cerrillos | CURVADORA 2 | 523 | 23-11 | Máquina activa con historia. Su ausencia en el SPP hace que la ruta histórica de F22/F164/F239 se derive a otra máquina. Recomendación: darla de alta (diámetros, operadores) |
| Cerrillos | Dobladora Manual 3 | 36 | 30-09 | Uso esporádico; evaluar alta |
| Cerrillos | VRP 2 Schnell | 0 | 17-07-2026 | Sin uso reciente |
| Cerrillos | COIL 14 | 0 | 27-02-2021 | Fuera de uso |
| Cerrillos | EURA 20_2 | 0 | 05-12-2025 | Fuera de uso |
| Calama | Prima 12 | 0 | 02-06-2021 | Fuera de uso |
| Coronel | Cortadora 1 / 2 / 3, Dobladora 1, EURA 20_2, PRIMA 12 CORONEL | 0 | 2022–2025 | Fuera de uso |
(Se excluyen registros no productivos: despacho, recepción de colada, conectores, pruebas de TI, puentes grúa, Armacero.)

## C. Implicancia para la Fase 2
Sin historia no hay rutas ni tiempos que aprender. Propuesta de Montu para la Fase 2: muestreo real de tiempos con las grabaciones de las cámaras de seguridad de cada planta, cruzadas con la lista y el orden de trabajos del día, analizadas con IA para obtener el tiempo real de cada trabajo por máquina.
