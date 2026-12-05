# Sistema de Tickets — Edificio Los Espinos

**Estado:** piloto v0.2.0 en producción de prueba con el Comité (desde 2026-12-04).
**URL:** https://tickets.montuschi.cl (residentes) · https://tickets.montuschi.cl/staff/login (staff)
**Dueño:** Montu (Tesorero del Comité). Bibliotecario: Miaude.
**Código:** serverX `~/apps/espinos-tickets` (sin repo git aún). Destino definitivo: servidor propio del edificio (pendiente; la web actual del edificio la aloja Cristóbal).

## Propósito
Canal único para que los residentes ingresen reclamos, hallazgos, preguntas, reservas e ideas. Cada caso se rutea automáticamente al responsable, con trazabilidad completa y transparencia hacia la comunidad. Las tareas de la minuta semanal del Comité también se gestionan aquí, como tickets internos.

## Arquitectura
- **Stack:** FastAPI + Jinja2 (HTML servido por el backend) + SQLite (WAL), en un solo contenedor Docker. Chart.js incluido localmente en `app/static/` (sin CDN).
- **Contenedor:** `tickets-edificio` (compose en `~/apps/espinos-tickets`), puerto `127.0.0.1:8520` → contenedor :8000.
- **Datos:** `~/apps/espinos-tickets/data/tickets.db` (volumen del host; es seguro recrear el contenedor).
- **Publicación:** Cloudflare Tunnel en serverX, regla `tickets.montuschi.cl → http://localhost:8520` en `/etc/cloudflared/config.yml`; CNAME creado por Montu. **Sin** Cloudflare Access: el residente se valida dentro de la app.
- **Configuración (`.env`):** `EDIFICIO_NOMBRE`, `SECRET_KEY`, `HTTPS_ONLY=1`, `TZ_LOCAL`, `OTP_FIJO`, `SMTP_*`.

## Modelo de proceso (diseño de Montu)
Tres niveles de atención: Conserje de turno (primera línea) → Administración (resuelve o escala) → Comité (decide y devuelve la ejecución a Administración).

| Tipo | Entra a | Notas |
|---|---|---|
| Reclamo | Conserje de turno | El conserje solo deriva a Administración |
| Hallazgo | Conserje de turno | El conserje puede cerrarlo si lo resuelve en el momento |
| Pregunta / información | Administración | |
| Reserva de espacio común | Administración | Sin control de choque de horarios (aprobación humana) |
| ¡Tengo una idea! | Administración | Aporte de Cristóbal |
| Gestión interna | Persona asignada | Tareas de la minuta semanal; invisibles para residentes |

**Estados:** Ingresado → Leído (automático al abrirlo el responsable) → En curso → En Comité → Cerrado | Cancelado | Anulado. "Modificado" se registra como evento, no como estado.
**Reglas:** cancelar = solo quien creó el ticket; anular = solo el Comité; cerrar, escalar, asignar, resolver y anular exigen un comentario. Los tickets externos van a la cola "conserje de turno", nunca a un conserje con nombre.

**Métricas** (calculadas desde el log `eventos`; se informan medianas):
- abordaje = ingreso → primera acción del staff
- gestión = abordaje → cierre
- total = ingreso → cierre
- tiempo en Comité = suma de los tramos en `en_comite`

## Roles y pantallas
- **Residente:** `/ingresar` (correo o celular del listado + código de un solo uso, 15 min, máx. 5 intentos) → `/nuevo` → confirmación → `/mi-panel` (mis tickets con su estado y entidad responsable; debajo, la gestión del edificio de 90 días **solo con cantidades por tipo**, por privacidad). `/panel` es un panel público agregado.
- **Staff:**
  - `/staff`: bandeja con Mi cola / Todos / Gestión interna.
  - `/staff/dashboard`: KPIs, gráficos y "Mis tickets" (asignados a mí / creados como residente, enlazados por el correo del usuario).
  - `/staff/interno/nuevo`: carga masiva desde la minuta (`Tarea | usuario`).
  - `/staff/residentes`: carga del listado .xlsx/.csv (Comité y Administración).
  - `/staff/usuarios`: alta de usuarios (solo Comité).
- **Conserjería:** al iniciar sesión entra a `/staff/conserjeria`, que consulta `/staff/api/conserjeria` cada 15 s, suena (WebAudio) y notifica hasta que se abre el ticket (`tickets.alerta_conserje`). Requiere un clic en "Activar alertas sonoras" por cada carga de la página.

## Modelo de datos (SQLite)
`usuarios` (rol comite/administracion/conserje, email) · `residentes` (nombre, depto, email, celular, activo) · `otp` · `tickets` (folio T-xxxx / GI-xxxx, tipo, estado, cola, asignado_a, residente_id, alerta_conserje…) · `eventos` (log completo de transiciones y comentarios; `publico=0` = nota interna) · `correos` (bandeja de salida).

## Correos
- Al cerrar un ticket externo se encola el aviso al residente con el comentario de resolución.
- `app/mailer.py` envía cada 60 s **solo si** `SMTP_HOST/USER/PASS` están configurados. Pendiente: Gmail del edificio con clave de aplicación.
- Con `OTP_FIJO` vacío, el código de acceso también se envía por correo.

## Listado de residentes
- Fuente: Excel "VALIDACION_RESIDENTES_NOVIEMBRE_2026" (exportación de ComunidadFeliz, columnas Unidad / Nombre y apellido / Rol / Estado de rol / Correo / Teléfono…).
- El importador detecta columnas por nombre, excluye `Rol = Corredor` y fusiona en un solo registro a una persona con varias unidades (deptos `A101/A102`).
- Carga 2026-12-03: 120 residentes activos; 15 filas sin correo ni teléfono; 12 con solo celular (no recibirán código por correo).

## Usuarios staff (2026-12-04)
- **Comité:** `rmontuschi`, `calegria`, `efourt`
- **Administración (RY Asesorías):** `ryanez`, `pmeza`
- **Conserjería:** `conserjeria` (cuenta genérica del laptop) + individuales `jcatalan`, `mgonzalez`, `aaguilar`, `glisboa`, `kurrutia` (para tareas internas)
- **Claves:** provisorias de piloto, comunicadas por Montu vía WhatsApp; no se registran aquí.
- El correo de staff de `rmontuschi` (`rodrigo@montuschi.cl`) no coincide con su correo del listado de residentes → su lista "creados como residente" queda vacía hasta alinearlos.

## Operación
```bash
# Estado y logs
docker ps --filter name=tickets-edificio
docker logs --tail 50 tickets-edificio
curl -s http://127.0.0.1:8520/healthz

# Reconstruir tras cambios de código
cd ~/apps/espinos-tickets && docker compose up -d --build

# Crear usuario staff
docker exec -it tickets-edificio python crear_usuario.py <usuario> "<Nombre>" <comite|administracion|conserje> '<clave>' [correo]

# Respaldo de la base
sqlite3 ~/apps/espinos-tickets/data/tickets.db ".backup '/home/x/backups/tickets-$(date +%F).db'"
```
Tests end-to-end: `PYTHONPATH=. python tests/test_e2e.py` (requiere `httpx`).

## Riesgos y pendientes del piloto
1. `OTP_FIJO=1010`: cualquiera que conozca un correo del listado puede entrar como ese residente. **Vaciar antes de abrir a todos los residentes** (requiere SMTP).
2. Claves staff provisorias e iguales para todos; no hay pantalla de cambio de clave ni límite de intentos en el login staff. **Prioridad 1 de la v0.3.**
3. SMTP del edificio pendiente → los correos de cierre quedan en cola.
4. Sin respaldo automático de `tickets.db` (agregar cron).
5. Código sin repositorio git → crear repo (privado) antes de la v0.3.
6. Bot de WhatsApp: se desarrolla aparte con Nod/n8n y se integrará después.
7. Reservas sin validación de choque de horarios.
8. Migración al servidor definitivo del edificio.

## Historial de decisiones
- Se evaluaron osTicket, Zammad, Frappe Helpdesk y Notion. Se descartó Notion (2026-12-03): el portal del residente exige el plan Business y no ofrece control fino del flujo. Se optó por una plataforma propia, porque el modelo de estados de Montu ("En Comité", reglas de cancelar/anular, cola de turno) choca con los productos existentes.
- Validación del residente con código por correo y no con Cloudflare Access (Access dejaría fuera a los residentes).
- El panel público solo muestra cantidades, nunca el detalle de los tickets (privacidad).
