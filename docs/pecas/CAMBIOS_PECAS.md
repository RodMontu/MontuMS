# CAMBIOS_PECAS — serverX

## 09-10-2026 — ParaFM: rango desde el día 1 de hace 2 meses

**Qué:** el reporte ParaFM ahora se extrae desde el día 1 de hace 2 meses hasta hoy
(antes: desde el día 1 del mes anterior). Ej. hoy 09-10-2026: 01/08/2026 → 09/10/2026.

**Por qué:** pedido de Pecas, para que BBDD AMPLIADA de Cartera SAC 2026 se refresque con un período más largo.

**Alcance decidido con Pecas:**
- Solo ParaFM. Operaciones x Estado sin cambios (sigue desde el 1° del mes anterior).
- Tracking (sigad_extractor.py) sin cambios: usa ventana móvil de 90 días, que ya es más amplia (hoy parte 11-07).
- Fecha de término se mantiene en "hoy" (no fin de mes).

**Archivos:** `/srv/eta-tracking/run_parafm.py` (`_calcular_rango`, fechas de asunto/cuerpo) y
`/srv/eta-tracking/parafm_extractor.py` (`extraer_parafm`, filtro en SIGAD). El cálculo estaba duplicado; se cambió igual en ambos:
`mes_ant = (hoy.month - 3) % 12 + 1` / `año_ant = hoy.year if hoy.month > 2 else hoy.year - 1`.
Editado vía `docker exec eta-tracking` (el usuario pecas no tiene escritura en el host). Dueño y permisos conservados.
Respaldos: `/srv/pecas/respaldos/eta-tracking/*.20261009_0851`.

**Cómo se probó:**
- py_compile OK en ambos archivos.
- `_calcular_rango()` con fechas simuladas: 09-10-2026→01-08; 01-11-2026→01-09; 31-12-2026→01-10;
  15-01-2027→01-11-2026; 28-02-2027→01-12-2026; 01-03-2027→01-01-2027. Todo correcto.
- Pendiente: corrida real de las 11:05 del 09-10-2026 (asunto esperado "Reporte ParaFM SIGAD — 01/08/2026 al 09/10/2026")
  y actualización de BBDD AMPLIADA por el script de Cartera SAC en el notebook de Pecas.

**Efecto esperado:** el archivo ParaFM crece ~50% (≈3.300 filas vs ≈2.170). El script de Cartera SAC lee el período del asunto, así que no requiere cambios.

**Prueba real — corrida 11:05 del 09-10-2026: OK**
- sigad-parafm.service terminó 11:17 con status=0/SUCCESS.
- `parafm_2026-10-09.xlsx`: 2.647 filas. FECHA INGRESO min 02-08-2026, max 09-10-2026
  (ago 1.207 / sep 1.113 / oct 327). Comparado con 08-10: 1.407 filas, min 01-09.
- Correo recibido con asunto "Reporte ParaFM SIGAD - 01/08/2026 al 09/10/2026".
- Cartera SAC (notebook, registro.log 11:21): BBDD AMPLIADA borradas 2.628, pegadas 2.647, total 22.788.
  Cuadre: 22.769 − 2.628 + 2.647 = 22.788. Agosto ya existente en BBDD AMPLIADA (2.628 − 1.421 = 1.207) = agosto del reporte nuevo (1.207): no se perdieron filas.
- Sin cambios de código en el script del notebook.
- Nota: el usuario pecas no puede leer journalctl de servicios del sistema (no está en grupo adm/systemd-journal); la verificación se hizo por systemctl status + archivo + log del notebook.


## 20-10-2026 — gpizarro@ agregado como destinatario de ParaFM y Operaciones x Estado

**Qué:** los correos con la base de datos ("Reporte ParaFM SIGAD" y "Reporte Operaciones x Estado")
ahora van **Para:** a.rivera@agenciapizarro.com, gpizarro@agenciapizarro.com — **CC:** rodrigo@montuschi.cl (sin cambio).

**Por qué:** pedido de Pecas. Destinatario en "Para", no en CC (decisión de Pecas).

**Alcance:** solo el correo de éxito (`_notificar_exito`). Los correos de error (Para: rodrigo@, CC: Pecas) no cambian.
Tracking (sigad-extraccion-diaria) no cambia.

**Archivos:** `/srv/eta-tracking/run_parafm.py` y `/srv/eta-tracking/run_operaciones.py`:
nueva constante `EMAIL_GPIZARRO` y `to=f"{EMAIL_PECAS}, {EMAIL_GPIZARRO}"`.
Editado vía `docker exec eta-tracking` (pecas no tiene escritura en el host). Dueño x:x y permisos 664 conservados.
Respaldos: `/srv/pecas/respaldos/eta-tracking/*.20261020_1602`.

**Cómo se probó:**
- py_compile OK en ambos.
- Prueba en seco dentro del contenedor (envío a Gmail interceptado, no salió ningún correo):
  ambos mensajes con From rodrigo@montuschi.cl | To a.rivera@…, gpizarro@… | Cc rodrigo@montuschi.cl.
- Pendiente: confirmar encabezados en la corrida real de las 17:05 del 20-10-2026.

**Sin efecto en el notebook:** el script de Cartera SAC busca los reportes por remitente/asunto, no por destinatarios.

**Prueba real 20-10-2026: OK**
- sigad-operaciones-estado terminó 17:07 y sigad-parafm 17:28, ambos status=0/SUCCESS.
- Encabezados leídos por IMAP en la bandeja de Pecas: Operaciones x Estado 17:06 y ParaFM 17:28 → To: a.rivera@agenciapizarro.com, gpizarro@agenciapizarro.com | Cc: rodrigo@montuschi.cl. Corridas anteriores (13:07, 15:07/15:17) solo a Pecas.
- Aviso ✅ BBDD de Cartera SAC 17:10 (notebook) también salió a a.rivera@ + gpizarro@. Cambio cerrado.

## 21-10-2026 — Corrección de registro: el Tracking usa el guardado ParaFM

- Al armar el manual del reporte Tracking ETA's para Gastón se revisó el código real.
- `app.py` → `run_sigad_flow()` descarga con `parafm_extractor.extraer_parafm()` (guardado "ParaFM"), no con `sigad_extractor.py` ("Reporte SAC", 90 días).
- Por eso la entrada del 09-10-2026 quedó imprecisa: el cambio de rango (día 1 de hace 2 meses → hoy) también aplica al Tracking.
- Sin cambios de código. Verificado con la corrida del 21-10 15:05: entrada parafm_2026-10-21.xlsx (3.165 filas, 2.830 despachos) → salida sigad_tracking_2026-10-21.xlsx (307 despachos).
