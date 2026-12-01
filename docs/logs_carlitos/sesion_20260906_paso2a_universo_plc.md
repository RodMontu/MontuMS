# Sesión de Carlitos - Paso 2a: Universo PLC

## Fecha: 2026-09-06

### Paso 1: Ejecución del script para extraer datos de ProduccionesPLC
- Se ejecutó script Python para extraer registros de ProduccionesPLC con fechas de inicio y fin no nulas
- El script generó un archivo CSV en el contenedor: /app/plc_universo_2a.csv
- Total de filas procesadas: 4180

### Paso 2: Extracción del esquema de PIEZA_PRODUCCION
- Se consultó el esquema de la tabla PIEZA_PRODUCCION en la base de datos Cubigest
- Se obtuvieron las primeras 12 columnas de la tabla (TOP 50 ordenadas por ORDINAL_POSITION)

### Resultados obtenidos:
- FILAS_TOTALES: 4180
- Columnas de PIEZA_PRODUCCION: 
  - PIE_ETIQUETA_COLADA (varchar)
  - PIE_ETIQUETA_PIEZA (int)
  - PIE_FECHA_PRODUCCION (datetime)
  - PIE_OPERARIO (varchar)
  - PIE_MAQUINA (int)
  - PIE_DESPACHO_BODEGA_ACOPIO (int)
  - PIE_DESPACHO_CAMION (int)
  - PIE_ESTADO (varchar)
  - Pie_Origen (varchar)
  - IdMuestreo (int)
  - pie_Turno (varchar)
  - PIE_AVANCE (int)
  - PIE_IdEtiquetaAza (int)
  - ColadaProcesada (varchar)

### Limpieza:
- Se eliminaron los archivos temporales tanto en el servidor TO como en el Mac Studio