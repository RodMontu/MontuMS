═══════════════════════════════════════════════
## 2026-12-04 (22:20) — Visual-Voice a Carlitos4 y descarga de Whisper por inactividad (stt-mac, stt-vexa)
═══════════════════════════════════════════════
**Quién:** Miaude, por pedido de Montu (04-12 22:08 → 22:20).

**Visual-Voice** (`~/visual-voice/main.py`, serverX; respaldo `main.py.bak_pre_carlitos4_*`):
- Hallazgo: `/analyze` e `/idiograma` dependían de Flash (:11500) / Pro (:11501) y `/consolidate` de Ollama (:11434): todos retirados. Sin errores en logs de 10 días (sin uso reciente).
- `resolve_llm_backend()` → primario Carlitos4 (:11504, `carlitos4`), respaldo Carlitos3.8 (:11505). `/consolidate` usa el mismo resolver. Payloads con `chat_template_kwargs: {enable_thinking: false}` (JSON rápido aunque el Model Manager cambie el default). Mapa conceptual: alias por defecto `carlitos4`, mensaje de error apunta a `cl.montuschi.llama-server-carlitos4`.
- Deploy: `docker compose up -d --build`. Prueba real por LAN: `/analyze` 8 s, `/idiograma` 16 s, `/consolidate` 11 s, estructura esperada por el frontend.

**stt-mac (:8765) y stt-vexa (:8767)** (`~/stt-mac/main.py` v1.2.0 y `~/stt-vexa/main.py` v1.3.0-vexa, sin git; respaldos `main.py.bak_pre_idle_*`):
- RCA: mlx-whisper 0.4.3 guarda el modelo en `ModelHolder` (caché de clase) hasta que el proceso muere; `mx.clear_cache()` solo libera buffers. Cada servicio dejaba ~3 GB residentes tras la primera transcripción.
- Hilo `stt-idle-unload`: tras `STT_IDLE_UNLOAD_S` (default 900 s) sin uso y sin transcripción en curso, suelta `ModelHolder` + `gc.collect()` + `mx.clear_cache()`. `/health` agrega `modelo_cargado` e `idle_unload_s`.
- Medido (instancia de prueba, 40 s): 135 MB en reposo → 3.445 MB tras transcribir → 492 MB tras descargar; recarga + transcripción 2 s.

**Changelog/GitHub (visual-voice):**
```
VV: /analyze, /idiograma y /consolidate a Carlitos4 (:11504) con respaldo Carlitos3.8

- resolver Flash/Pro y Ollama reemplazado (modelos retirados 2026-11-15 / 2026-12-04)
- enable_thinking:false por peticion; mapa conceptual con alias carlitos4
```
**Changelog/GitHub (MontuMS):**
```
docs: VV a Carlitos4 y descarga de Whisper por inactividad en stt-mac/stt-vexa
```

═══════════════════════════════════════════════
## 2026-12-04 (22:00) — Pi: proveedor y wrapper propios para Carlitos4
═══════════════════════════════════════════════
**Quién:** Miaude, por pedido de Montu. Respaldos `*.bak_pre_carlitos4_20261204_215905` en `~/.pi/agent/`.
- `~/.pi/agent/models.json`: nuevo proveedor `carlitos4` → `http://192.168.1.102:11504/v1`, modelo `carlitos4` (entrada texto + imagen, `supportsReasoningEffort: false`). El proveedor `carlitos36` queda como compatibilidad (renombrado en su descripción).
- `~/.pi/agent/settings.json`: default de Pi → `carlitos4` / `carlitos4`.
- `~/bin/Carlitos4`: deja de ser symlink; wrapper propio con `--provider carlitos4 --model carlitos4`. `~/bin/Carlitos3.6` sin cambios (alias).
- Verificado: `pi --list-models` muestra carlitos4 con imagen; `Carlitos4` crea y ejecuta un .py y se identifica como carlitos4; `Carlitos3.6` responde.

**Changelog/GitHub:**
```
docs: Pi con proveedor y wrapper propios para Carlitos4
```

═══════════════════════════════════════════════
## 2026-12-04 (21:45) — LLM locales: VL retirado, Carlitos3.8 a b12977, selector de thinking en Model Manager
═══════════════════════════════════════════════
**Quién:** Miaude, por pedido de Montu (04-12 21:22 → 21:45). Continúa la entrada de las 21:20. Referencia viva: `docs/LLM_LOCALES_COMO_ACCEDER.md` §2, §4.1, §4.2 y §8.

**Pruebas antes de decidir (evidencia, `~/bench/qwen4_vs/`):**
- Visión (`vision_test.py`: gráfico de barras + tabla + texto chico, 3 reps): Carlitos4 7/7 en lectura y falla solo el total calculado (siempre el mismo valor); qwen3-vl igual en lectura y da un total distinto en cada corrida. → **Carlitos4 cubre a VL.** Video: ningún modelo se usa con video en llama-server; no evaluado.
- Código y tools (`bench_coderflash.py`, 3 reps): coder-flash 33/33 tests en 3/3 corridas (Carlitos4: 2/3) y ~84 t/s. → **coder-flash se mantiene** (manual, no ocupa RAM si no está cargado).
- Carlitos3.8 en b12977 vs b10280 (batería completa, 3 tareas × 3): igual o mejor (código 2/3 vs 1/3), 18,0 vs 16,5 t/s.
- Bug de gramática (`maxLength` anidado ≥ 2000): b12977 lo corrige (2000 y 5000 → 200); b10280 sigue con 400.

**Cambios:**
- **VL retirado:** borrados `qwen3-vl-30b-a3b-instruct-UD-Q4_K_XL.gguf` + `mmproj-qwen3-vl-30b-a3b-F16.gguf`; plist `*.disabled-20261204`; quitado del Model Manager. Sin consumidores (grep en Mac, Hermes y LibreChat).
- `~/bin/modo-vl` y `~/models/router_{production,candidatos}.ini` (nombraban modelos borrados) → `~/backups/retirados_20261204/`.
- **Carlitos3.8 → llama.cpp b12977** (solo cambia el binario en `ProgramArguments.0`). Homebrew b10280 queda solo para coder-flash.
- **Plantilla Qwen4 parcheada** `~/models/qwen4/chat_template_montu.jinja` (`--chat-template-file` en Carlitos4; original en `chat_template_oficial.jinja`): en conflicto `enable_thinking` vs `reasoning_effort` manda la petición en vez de lanzar HTTP 500. Sin el parche, poner el servidor en low/high/xhigh rompía a Nod y Estudio de Video (envían `enable_thinking:false`). Verificado: 4 modos de servidor × 4 tipos de petición → 16/16 OK.
- **Model Manager: selector de thinking** (columna "Thinking"; `POST /api/thinking {label, modo}`): Carlitos3.8 `off|on` (`--chat-template-kwargs`), Carlitos4 `off|low|high|xhigh` (`--reasoning off` | `--reasoning on --reasoning-effort X`). Escribe el plist (respaldo en `~/apps/model-manager/backups/`) y, si el modelo está cargado, bootout + bootstrap (~30 s; corta peticiones en curso). Coder-Flash sin selector.
- LibreChat (`/srv/librechat/librechat.yaml`, respaldos `.bak_pre_*`): `modelDisplayLabel` de Mac-Carlitos36 → "Mac Studio (Carlitos4 - Qwen4-35B-A3B)" (el `name` se mantiene: los agentes Aurora y Nacho lo referencian en MongoDB); quitados los endpoints Mac-Flash, Mac-Pro y Mac-GPTOSS (ningún agente los usaba). Contenedor reiniciado, readiness OK.

**Incidente durante la implementación (RCA):** en la primera prueba del selector, Carlitos4 (~1-2 min) y Carlitos3.8 (~3-4 min, ~21:33) quedaron abajo. Causa 1: `launchctl bootout` es asíncrono; el código esperaba que se liberara el puerto, pero launchd seguía desregistrando el job y `bootstrap` devolvió `5: Input/output error`. Causa 2: `bootstrap` puede devolver ese mismo error 5 **y aun así levantar el servicio** (log de launchd + inicio del PID a las 21:36:19), así que el reintento fallaba por "ya cargado". Corrección: esperar la desregistración y tomar como árbitro el estado real (`launchctl list`), no el código de retorno. Agravante: el script de prueba no se detenía al primer error (se rehízo con aborto inmediato). Después: 11/11 reinicios OK.

**Verificación final:** Nod por :11514 (tools) y :11515 (maxLength 2000), `carlitos3-6` heredado, `enable_thinking:false`, JSON schema y llamada desde serverX → OK. Estado: Carlitos4 y Carlitos3.8 arriba, thinking OFF.

**Pendiente (requiere a Montu):** los proxies 11514/11515 ya no son necesarios; para retirarlos hay que apuntar Nod (Settings → Models) a `192.168.1.102:11504` / `:11505` y luego desactivar los LaunchAgents. Se dejan corriendo (son transparentes).

**Changelog/GitHub:**
```
docs: VL retirado, Carlitos3.8 a b12977, selector de thinking en Model Manager

- vision: Carlitos4 cubre a qwen3-vl; coder-flash se mantiene (33/33 en codigo)
- Carlitos3.8 en llama.cpp b12977 (+9% t/s, corrige bug de gramatica)
- plantilla Qwen4 parcheada: la peticion manda sobre reasoning_effort (sin 500)
- Model Manager /api/thinking + RCA bootout/bootstrap asincrono
- LibreChat: endpoints muertos fuera, etiqueta Carlitos4
```

═══════════════════════════════════════════════
## 2026-12-04 (21:20) — Carlitos4 (Qwen4-35B-A3B) reemplaza a Carlitos3.6 en :11504; limpieza de modelos locales
═══════════════════════════════════════════════
**Quién:** Miaude, por pedido de Montu (04-12 20:38 → 21:20). Referencia viva: `docs/LLM_LOCALES_COMO_ACCEDER.md` §2, §4.1 y §8.

**Contexto:** Alibaba liberó Qwen4-35B-A3B el 04-12-2026 (Apache 2.0; MoE 35B + tabla n-gram 20B + MTP 2B ≈ 57B totales, ~3.8B activos; contexto 1M; visión). Necesita llama.cpp ≥ b12969 (`qwen4_moe`); Homebrew estaba en b10280.

**Cambios en el Mac Studio:**
- Borrados de `~/models` (decisión de Montu): `qwen3-coder-next-80b-a3b-Q4_K_M`, `qwen3-30b-a3b-instruct-Q4_K_M` (Flash), `nemotron-3-nano-omni-30b-a3b-Q4_K_XL`, `gpt-oss-20b-MXFP4` (Lite) y, tras validar Carlitos4, `qwen3.6-35b-a3b-Q4_K_M`. Disco: 28 → 110 GiB libres (con Qwen4 ya descargado).
- LaunchAgents desactivados (bootout + plist renombrado `*.disabled-20261204`, reversible): `cl.montuschi.llama-server` (Flash), `-pro`, `-gptoss`, `-carlitos36`.
- llama.cpp **b12977 (v1.1.1) aislado** en `~/apps/llama.cpp-b12977/llama-b12977/` (release oficial macOS arm64). Homebrew sigue en b10280 para Carlitos3.8: sin riesgo de regresión en producción.
- Modelo en `~/models/qwen4/` (repo `ggml-org/Qwen4-35B-A3B-GGUF`): Q4_K_M (3 shards, 32,9 GB) + `mmproj` Q8_0 + `mtp` Q8_0.
- Nuevo LaunchAgent `cl.montuschi.llama-server-carlitos4` → `192.168.1.102:11504`, `--alias carlitos4`, `-c 65536`, MTP (`-md mtp… --spec-type draft-mtp --spec-draft-n-max 3`), visión (`--mmproj`), `--jinja --reasoning off`. RunAtLoad+KeepAlive = true.
- **Decisión de Montu: Carlitos4 toma el puerto 11504** (en vez de migrar consumidores). llama-server acepta el `model` heredado `carlitos3-6`, así que Hermes (Rabín/Nacho/Risko), LibreChat (Aurora, Nacho, Mac-Carlitos36), Dify, Jan, Estudio de Video, `clasificar_directo.py`, Nod (proxy :11514) y el wrapper Pi `Carlitos3.6` siguen funcionando sin cambios.
- Model Manager (`server.py`): entrada carlitos36 → carlitos4 (11504, 33,4 GB); quitadas Flash, Pro y Lite. `~/bin/modo-desarrollo` apunta a carlitos4. Symlink `~/bin/Carlitos4 → Carlitos3.6`. Respaldos `*.bak_pre_carlitos4_20261204_211057`.

**RCA thinking:** `--chat-template-kwargs {"reasoning_effort":"off"}` → HTTP 500 en todas las peticiones: llama-server inyecta `enable_thinking=true` por defecto y la plantilla Qwen4 lanza `Conflicting thinking settings`. Fix: `--reasoning off`. Thinking a pedido: `chat_template_kwargs {"enable_thinking": true}`. `reasoning_effort` suelto en la petición → 500 (no usar).

**Benchmark propio** (`~/bench/qwen4_vs/`, 3 tareas × 3 reps, thinking OFF): tool-call estilo Nod 3/3 en los tres modelos; código (validar RUT, 33 tests) éxito 3.6 = 0/3, 3.8 = 1/3, Carlitos4 = 2/3; minuta 3.6 = 2/3, 3.8 = 3/3, Carlitos4 = 3/3. Generación mediana: 3.6 ≈ 60 t/s, 3.8 ≈ 16,5 t/s, Carlitos4 ≈ 65 t/s (con MTP). Tiempo de las 9 corridas: 60 s / 213 s / 48 s. Muestra chica (n = 3): señal, no estudio.

**Verificación post-cambio:** `carlitos3-6` directo, `enable_thinking:false`, Nod vía proxy :11514 con tools, `response_format json_schema` (patrón `clasificar_directo`), llamada desde serverX y agente Pi (`Carlitos4` crea y ejecuta un .py) → todo OK.

**Pendientes:** `~/bin/modo-vl` y `~/models/router_*.ini` siguen nombrando modelos borrados (Flash); el endpoint de LibreChat se llama aún `Mac-Carlitos36` (cosmético); evaluar si el proxy :11514 sigue siendo necesario con b12977; migrar Carlitos3.8 a b12977 solo tras prueba propia.

**Changelog/GitHub:**
```
docs: Carlitos4 (Qwen4-35B-A3B) reemplaza a Carlitos3.6 en :11504

- llama.cpp b12977 aislado en el Mac Studio; Homebrew b10280 intacto
- borrados Flash, Pro, Lite, nemotron y qwen3.6 (GGUF); plists .disabled-20261204
- thinking OFF con --reasoning off (RCA del 500 por reasoning_effort)
- benchmark ~/bench/qwen4_vs; LLM_LOCALES §2/§4.1/§8, INVENTARIO, NOD_N8N
```

═══════════════════════════════════════════════
## 2026-12-04 (08:20) — Sistema de Tickets Edificio Los Espinos: piloto v0.2.0 en producción de prueba
═══════════════════════════════════════════════
**Quién:** Miaude, por pedido de Montu (03-12 19:36 → 04-12 08:16). Documento maestro: `docs/TICKETS_EDIFICIO_LOS_ESPINOS.md`.

- Plataforma propia (FastAPI + SQLite + Jinja) tras evaluar osTicket, Zammad, Frappe Helpdesk y Notion (Notion descartado por Montu el 03-12).
- Despliegue: contenedor `tickets-edificio` en serverX, `~/apps/espinos-tickets`, `127.0.0.1:8520`; datos en `data/tickets.db`.
- Cloudflare Tunnel: regla `tickets.montuschi.cl → http://localhost:8520` (#20) insertada antes del catch-all; respaldo `/etc/cloudflared/config.yml.bak-20261203-tickets`; `ingress validate` OK; cloudflared reiniciado; montuschi.cl y visual-voice verificados después del reinicio. CNAME creado por Montu (04-12).
- v0.2.0: validación del residente contra el listado + código (`OTP_FIJO=1010` solo para el piloto), Mi panel (mis tickets + 90 días solo con cantidades), Mis tickets del staff, pantalla de conserjería con alerta sonora, bandeja de salida de correos (SMTP pendiente), tipo Gestión interna, estados En Comité / Cancelado / Anulado.
- Listado de residentes cargado (120 activos). Fix del importador: "Nombre y apellido" se tomaba como apellido y la columna Rol ("Arrendatario") como nombre; se excluyen corredores.
- Usuarios staff creados (Comité 3, Administración 2, Conserjería 1 genérica + 5 individuales) con claves provisorias de piloto.
- `crear_usuario.py` acepta un correo opcional como 5.º argumento.
- **Pendientes críticos:** cambio de clave + límite de intentos en el login staff; vaciar `OTP_FIJO` y configurar el Gmail del edificio; respaldo automático de la base; repo git.

═══════════════════════════════════════════════
## 2026-12-03 (11:10) — Visual-Voice: progreso resiliente, BD persistente en host y retención 24 h
═══════════════════════════════════════════════
**Quién:** Miaude, por pedido de Montu (03-12 09:16 → 11:02). Repo `~/visual-voice` (serverX), commits `3df52e9` → `8662b9c` → `cfb2551` → `89322e0`.

**Disparador:** Pecas reportó VV "pegado sin avances" con un audio de 77,5 min (reportado como 776 min).
**RCA:** el backend terminó bien (8 secciones Whisper OK en ~4 min, autoguardado en BD); la UI quedó congelada porque `es.onerror=()=>{es.close()}` cerraba el SSE en silencio y sin reintento, la cola `JOB_QUEUES` es de un solo consumo (no se puede volver a leer) y el ping SSE de 120 s superaba el idle de 100 s de Cloudflare. Mitigación inmediata: transcripción descargada desde la BD y enviada a Pecas por WhatsApp.

**Parte A — Progreso resiliente (`8662b9c`)**
- `main.py`: `JOB_STATE` + `TrackedQueue` (subclase de `asyncio.Queue` que actualiza una foto del progreso con cada mensaje; `run_job` intacto). Nuevo `GET /job/{id}` (`?full=1` incluye transcripciones; al terminar siempre las incluye). Ping SSE 15 s; headers `Cache-Control: no-cache, no-transform` y `X-Accel-Buffering: no`. Limpieza de `JOB_STATE` a 24 h.
- `static/index.html`: si cae el SSE → "Conexión interrumpida — reconectando…" y polling a `/job/{id}` cada 5 s; `job_id` en `localStorage` (`vv_job_activo`) → al recargar se retoma el trabajo o se muestra el resultado; si el job ya no existe (reinicio) avisa y remite al Historial.
- Pruebas: corte forzado del SSE tras el primer evento → el polling completa (vía LAN; Cloudflare Access impide probar con curl); reanudación tras recarga en navegador real, 0 errores JS.

**Parte B — BD persistente + imagen reproducible (`cfb2551`)**
- Hallazgo: `/app/visualvoice.db` vivía en la capa del contenedor (nunca montada): recrearlo borraba todo el historial. Además `pypdf` estaba instalado a mano en el contenedor (imagen de agosto, anterior a su ingreso en `requirements.txt`).
- `docker-compose.yml`: volumen `./data:/app/data` + `DB_PATH=/app/data/visualvoice.db`.
- `requirements.txt` fijado con `==` a lo que corría en producción; `constraints.txt` (pip freeze, 57 paquetes); `Dockerfile` instala con `-c constraints.txt`; `.dockerignore` (excluye `*.db`, `data/`, `*.bak*`, `.git`, `.env`).
- Imagen reconstruida con versiones idénticas; corte de ~30 s; `integrity_check` ok; prueba `--force-recreate` → BD intacta.
- Lección: Compose identifica sus contenedores por labels, no por nombre; renombrar el contenedor viejo no lo preserva como rollback (lo reemplazó). Para rollback, usar `docker commit` a una imagen.

**Parte C — Retención 24 h (`89322e0`)**
- Decisión de Montu: VV no es repositorio; Montu y Pecas descargan la transcripción y la procesan fuera (Gemini).
- `main.py`: `_purge_old_transcriptions()` borra transcripciones + secciones (y huérfanas) con más de `TRANSCRIPTION_TTL_HOURS` (env, default 24), con `PRAGMA secure_delete=ON`; corre al arrancar (`init_db`) y cada hora (`cleanup_sessions`); log `[RETENCION]`.
- Historial previo borrado (139 transcripciones / 509 secciones; secure_delete + VACUUM: 3,9 MB → 24 KB). Usuarios Montu/Pecas conservados. Copias eliminadas: respaldo en `~/backups/visual-voice/`, BD vieja del host, imagen `rollback-20261203`, descargas en el Mac.
- Prueba: fila de 25 h borrada, fila de 1 h conservada.

**Hallazgos abiertos (no tocados):**
- `/consolidate` llama a Ollama `192.168.1.102:11434` (dado de baja 2026-11-15) y `/analyze` + `/idiograma` a llama-server Flash/Pro `:11500/:11501` (no responden): esas funciones están caídas. Operativos: STT `:8765`, Mapa Conceptual `:11504` (carlitos3-6) y minutas por OpenRouter.
- Frontend usa `user_id:1` fijo (todo queda a nombre de Montu); con la retención 24 h se descarta separar usuarios.
- `nvidia-smi` en serverX no se comunica con el driver de la P104-100 (VV no afectado: STT en el Mac).

**Changelog/GitHub:**
```
visual-voice (serverX ~/visual-voice, git local):
3df52e9 VV: baseline - Mapa Conceptual migrado de Ollama a llama-server :11504
8662b9c VV: progreso resiliente - JOB_STATE + GET /job/{id}, ping SSE 15s, fallback polling, reanudación
cfb2551 VV: BD persistente en host (./data), imagen con versiones fijadas, .dockerignore
89322e0 VV: retención 24 h de transcripciones (secure_delete); historial previo borrado
```

═══════════════════════════════════════════════
2026-12-03 (01:10) — Asistente: Centro de Gestión en Notion + WAHA + workflows n8n (captura, portería, recordatorios, plan del día)
═══════════════════════════════════════════════
**Quién:** Miaude, por pedido de Montu (01-12 22:34 y 03-12 00:27). Referencia: `docs/NOD_N8N.md` §7–11.

**Notion:** página privada "Centro de Gestión" con bases Tareas, Acuerdos, Ideas, Fuentes y Contactos del asistente (lista de permitidos). Integración `n8n-serverX` creada por Montu; credencial n8n "Notion account".
**Sync documentos:** `~/bin/sync_asistente.sh` + LaunchAgent `cl.montuschi.sync-asistente` (15 min) → `serverX:~/asistente/docs` (solo texto, 53 MB). Manual OK; por launchd falla por TCC (`Operation not permitted`) hasta dar Acceso total al disco a `/usr/bin/rsync`.
**WAHA:** `~/apps/waha` en serverX, `devlikeapro/waha` 2026.11.1, motor GOWS, red `n8n_default`, `127.0.0.1:3010`. Secretos generados en servidor; credenciales n8n `mtWahaApiKey0001` y `mtWahaHook000001`. Sesión sin vincular (pendiente QR de Montu).
**Workflows (publicados):** capturar, portería WhatsApp, recordatorios (5 min), plan del día (consulta) y plan del día (envío 07:30). Fuentes en `MontuMS/asistente-n8n/`.
**RCA durante la construcción:** plan del día devolvía "Error in workflow" → `ExpressionError: invalid syntax`: los `}}` de objetos JS dentro de `={{ … }}` cierran la expresión. Fix en `build.py` (`fix_expr`).
**Pruebas:** captura idea/tarea OK; plan del día OK; portería: 403 sin token, spam detenido sin LLM, ruta dueño completa (falla solo el envío por sesión no vinculada). Datos de prueba neutralizados (contacto PRUEBA inactivo, tarea de prueba Descartada).
**Aviso:** n8n advierte Postgres 16 fuera del rango soportado → planificar migración a 17.

**Bloque Changelog/GitHub:**
```
feat(asistente): Centro de Gestión Notion + WAHA + workflows n8n
- Notion: Tareas, Acuerdos, Ideas, Fuentes, Contactos del asistente
- sync ~/Documents/Asistente -> serverX (rsync + LaunchAgent; falta FDA para rsync)
- WAHA 2026.11.1 GOWS en serverX (red n8n_default, 127.0.0.1:3010)
- n8n: capturar, porteria WhatsApp, recordatorios, plan del dia (consulta + envio 07:30)
- fix: '}}' dentro de expresiones n8n (fix_expr en build.py)
```

═══════════════════════════════════════════════
2026-11-30 (20:55) — n8n en serverX + Nod (agente personal) en Mac Studio + llama-schema-proxy
═══════════════════════════════════════════════
**Quién:** Miaude, por pedido de Montu (30-nov 02:25, 20:25, 20:47 y 20:57). Referencia completa: `docs/NOD_N8N.md`.

**1. n8n (serverX):**
- Instalado n8n 2.49.8 + PostgreSQL 16 (alpine) en `/home/x/apps/n8n` (`compose.yml`, `.env` chmod 600, `db/`, `data/`, `files/`). Red `n8n_default`. Publicado en `192.168.1.111:5678` (solo LAN). TZ America/Santiago, `N8N_SECURE_COOKIE=false`, runners habilitados; sandbox/Instance AI no activados.
- Secretos generados en el servidor (`openssl rand`). **Respaldar `.env`** (contiene `N8N_ENCRYPTION_KEY`).
- Verificado: `/healthz` 200 desde serverX y desde el Mac Studio; n8n ~720 MB, Postgres ~55 MB.
- Sin Cloudflare (pendiente, con Montu presente).

**2. Nod — decisión de arquitectura:** app de escritorio nativa en el Mac Studio (sin Docker), no self-host en serverX. Motivos: serverX con ~10 GB libres de 31 (Nod pide 8 GB), 80/443 ocupados por el nginx de Dify, y el runtime de Nod controla contenedores en el mismo host que producción. Limitación aceptada: tras reinicio, Nod no corre hasta iniciar sesión. Montu instaló Nod (`/Applications/Nod.app`, datos en `~/.nod-desktop/`).

**3. RCA "failed to parse grammar" (Nod → Carlitos3.6/3.8, HTTP 400):**
- Log `/tmp/llama-server-carlitos36.err`: `parse: error parsing grammar: number of rules that are going to be repeated multiplied by the new repetition exceeds sane defaults`.
- Causa raíz: la tool `task` de Nod declara `wakeCheck.target` (string anidado en objeto) con `maxLength: 2000` → GBNF `char{1,2000}`, que el parser de llama.cpp b10280 rechaza por límite de complejidad. LibreChat no manda esa tool, por eso funciona.
- Reproducido: string anidado maxLength 256 → 200, 1000 → 200, 2000 → 400. Problema conocido upstream (llama.cpp #25923/#25895), sin fix confirmado → no se actualizó llama.cpp.
- **Fix:** `~/apps/llama-schema-proxy/proxy.py` (stdlib) elimina `maxLength` > 1000 de `tools`/`response_format` y reenvía con streaming. LaunchAgents `cl.montuschi.llama-schema-proxy-36` (127.0.0.1:11514 → :11504) y `-38` (127.0.0.1:11515 → :11505), RunAtLoad + KeepAlive. Prueba: directo 400, vía proxy 200, streaming OK.
- Nod configurado (OpenAI-compatible, sin API key): primario `http://127.0.0.1:11515/v1` (carlitos3-8), secundario `http://127.0.0.1:11514/v1` (carlitos3-6). Montu confirma Nod funcionando.
- Sin cambios en llama-server ni en otros consumidores.

**Docs actualizados:** `NOD_N8N.md` (nuevo), `INVENTARIO_MAESTRO.md` (§2.6.2, §2.7.5, Mac Studio inferencia local), `LLM_LOCALES_COMO_ACCEDER.md` (§4.2 nuevo, §6).

**Bloque Changelog/GitHub:**
```
feat(infra): n8n en serverX + Nod en Mac Studio + llama-schema-proxy
- n8n 2.49.8 + Postgres 16 en ~/apps/n8n (serverX), 192.168.1.111:5678 LAN-only
- Nod como app desktop en Mac Studio (decisión vs self-host en serverX)
- RCA: tool task de Nod (maxLength 2000 anidado) rompe la gramática de llama.cpp b10280
- Fix: llama-schema-proxy (127.0.0.1:11514/11515) quita maxLength>1000
- docs: NOD_N8N.md nuevo; INVENTARIO_MAESTRO y LLM_LOCALES_COMO_ACCEDER actualizados
```

═══════════════════════════════════════════════
2026-11-30 (00:40) — VM windows11: canal SSH para Claude + KPI SAC guardado como .pbip y verificado
═══════════════════════════════════════════════
**Quién:** Miaude, por pedido de Montu (30-nov 00:11 y 00:23). Objetivo: que Claude opere dentro de la VM para editar XLSX/CSV/Power BI de la Agencia Pizarro.

**RCA "Desktop Commander no funciona en la VM"** (logs `%LOCALAPPDATA%\Claude\logs\` de la VM):
- `mcp-server-Desktop Commander.log`: arranque 29-11 23:57 → "Server started and connected successfully", `tools/list` respondido, **0 `tools/call`** en todo el log. El servidor está sano.
- `remote-control.log`: `machine=WindowsVM`, `state off`, `sessions=0`, `persistedFolders=0` → la VM no está registrada como dispositivo remoto.
- Causa raíz: no es una falla. Cada chat se amarra a un solo dispositivo; los chats de Montu están amarrados al Mac Studio, así que las herramientas del Claude Desktop de la VM nunca están disponibles en ellos.
- Detalle: Claude Desktop de la VM es MSIX 6.28899.6; la entrada `desktop-commander` (npx) de `%APPDATA%\Claude\claude_desktop_config.json` no se carga; corre la extensión "Desktop Commander" con Node incluido.

**Solución adoptada (sin cambios de infraestructura):** canal `Desktop Commander (Mac) → ssh VM-OF → PowerShell` (ya existía: OpenSSH Server en la VM + socat `:2222 → 192.168.122.210:22` en serverX + alias `VM-OF` en el Mac). El shell por defecto de OpenSSH es `cmd.exe`, por lo que se usa `powershell -NoProfile -EncodedCommand <base64 UTF-16LE>`.

**KPI SAC.pbip:** Montu lo guardó el 30-11 00:21 en `C:\pruebas\pbix\` (`KPI SAC.pbip`, `KPI SAC.SemanticModel\` TMDL, `KPI SAC.Report\` PBIR). Copia de revisión en el Mac: `~/pbip_review/20261130_0024/`.

**Verificación de los cambios hechos a mano** (TMDL + datos del .pbix con pbixray):
1. Consulta `Usuarios SIGAD` (expresión, sin carga) desde la hoja del Calendario Vacaciones: OK.
2. `BBDD crudo` + `BBDD` traduce `Ejecutivo Cartera` y `Usuario Apertura Despacho` con `Record.FieldOrDefault`: OK; "Ximena Muñiz" corregido.
3. `BBDD AMPLIADA` TIPO TRAMITE con `Replacer.ReplaceValue`: OK, NORMAL 11.183 / ADELANTAR 10.460, 0 "ADELANORMALTAR".
4. `Despachos Vacaciones SAC` robusta (`Table.Skip` hasta la fila con "FINAL DESPACHOS" + `SelectColumns` de 6 columnas): OK. Se dejó fuera "Periodo Vacaciones", que ningún visual usa.

**Hallazgos nuevos (para decidir con Pecas):**
- "Priscila Undurraga" (hoja Usuarios SIGAD) vs "PRISCILLA UNDURRAGA" (SIGAD, EJECUTIVO NOMBRE).
- Login `F.Gonzalez` (1 despacho) sin traducir; `Fgonzalez` sí → Fernanda Gonzalez.
- Octubre sigue sin TOTAL DESPACHOS en el Calendario → FINAL DESPACHOS negativo (Olenka −11; Judith −0,5).
- `BBDD AMPLIADA`: OLENKA → "OLENKA CAMAN" sigue con `Replacer.ReplaceText` (misma clase de bug que ADELANORMALTAR; hoy sin efecto porque SIGAD envía solo "OLENKA").
- 6 rutas fijas `C:\pruebas\pbix\Archivos KPI SAC\...` (2 archivos). En el PC de Gastón se cambian por `F:\Mi unidad\...`.
- 26 LocalDateTable (fecha/hora automática activa) siguen inflando el modelo.

**Bloque Changelog/GitHub:**
```
docs(vm-windows11): canal SSH de Claude + RCA Desktop Commander + KPI SAC .pbip
- RCA: DC en la VM sano (0 tools/call); chats amarrados al Mac Studio
- Canal: Desktop Commander (Mac) -> ssh VM-OF -> powershell -EncodedCommand
- KPI SAC guardado como .pbip (TMDL); 4 cambios manuales verificados con datos
- Hallazgos: Priscila/Priscilla, F.Gonzalez, bono octubre, OLENKA ReplaceText, rutas C:\pruebas
```

═══════════════════════════════════════════════
2026-11-28 (22:30) — Mac Studio: Pistólogo (:8600) vuelve a descargar desde YouTube (yt-dlp 2026.11.23 + EJS + node)
═══════════════════════════════════════════════
**Quién:** Miaude, por pedido de Montu (28-nov 22:26). Síntoma: fallaba la extracción del bajo en playlists de YouTube.

**RCA (log `~/pistologo/pistologo.log`):** cada tema daba `WARNING: No supported JavaScript runtime could be found. Only deno is enabled by default` seguido de `ERROR: unable to download video data: HTTP Error 403: Forbidden`. Causa raíz: YouTube exige resolver un desafío JavaScript (EJS) para entregar URLs de audio válidas; el venv tenía yt-dlp 2026.07.04 sin el componente `yt-dlp-ejs`, y el Mac no tiene deno (el único runtime que yt-dlp habilita por defecto). Sin el desafío resuelto, YouTube responde 403. `/playlist-info` sí funcionaba (solo lee metadatos), por eso la falla aparecía recién al procesar.

**Corrección:**
1. `venv/bin/pip install -U "yt-dlp[default]"` → yt-dlp 2026.11.23 + yt-dlp-ejs 0.8.0.
2. `app/main.py`: en los 3 `ydl_opts` se agregó `"js_runtimes": {"node": {"path": "/opt/homebrew/bin/node"}}` (node v26.5.0 ya instalado; ruta absoluta porque launchd no hereda el PATH de la sesión).
3. `launchctl kickstart -k gui/$UID/cl.montuschi.pistologo`.

**Verificación:** prueba previa en venv temporal (`/tmp/ytfix`); luego end-to-end por la API real: `/playlist-info` de la playlist PL5OAUs0efntYxigHpZN2PioWRWfTmgX9r (16 temas) → `/process-playlist` con 1 tema → `status: done`, `Chancho En Piedra - Popular Condimento (sin bajo).mp3`. Sin 403 en el log tras el reinicio.

**Respaldos:** `app/main.py.bak_pre_ytdlp_js_20261128_222800`, `requirements.bak_pre_ytdlp_js_20261128_222800.txt` (pip freeze previo).

**Pendiente / decisión de Montu:** el diseño original lo ubicaba en un contenedor Docker en serverX; está corriendo nativo en el Mac Studio (LaunchAgent, venv Python 3.14, demucs 4.0.1 + torch 2.13 con MPS). En serverX no existe ningún contenedor Pistólogo (45 contenedores revisados). Riesgo recurrente: YouTube cambia cada pocas semanas; yt-dlp debe actualizarse periódicamente.

**Bloque Changelog/GitHub:**
```
fix(pistologo): descarga YouTube 403 por falta de runtime JS (EJS)
- yt-dlp 2026.07.04 -> 2026.11.23 + yt-dlp-ejs 0.8.0 (pip "yt-dlp[default]")
- app/main.py: js_runtimes node (/opt/homebrew/bin/node) en los 3 ydl_opts
- Verificado end-to-end: playlist -> MP3 sin bajo
```

═══════════════════════════════════════════════
2026-11-28 (22:30) — Mac Studio: Pistólogo (:8600) vuelve a descargar desde YouTube (yt-dlp 2026.11.23 + EJS + node)
═══════════════════════════════════════════════
**Quién:** Miaude, por pedido de Montu (28-nov 22:26). Síntoma: fallaba la extracción del bajo en playlists de YouTube.

**RCA (log `~/pistologo/pistologo.log`):** cada tema daba `WARNING: No supported JavaScript runtime could be found. Only deno is enabled by default` seguido de `ERROR: unable to download video data: HTTP Error 403: Forbidden`. Causa raíz: YouTube exige resolver un desafío JavaScript (EJS) para entregar URLs de audio válidas; el venv tenía yt-dlp 2026.07.04 sin el componente `yt-dlp-ejs`, y el Mac no tiene deno (el único runtime que yt-dlp habilita por defecto). Sin el desafío resuelto, YouTube responde 403. `/playlist-info` sí funcionaba (solo lee metadatos), por eso la falla aparecía recién al procesar.

**Corrección:**
1. `venv/bin/pip install -U "yt-dlp[default]"` → yt-dlp 2026.11.23 + yt-dlp-ejs 0.8.0.
2. `app/main.py`: en los 3 `ydl_opts` se agregó `"js_runtimes": {"node": {"path": "/opt/homebrew/bin/node"}}` (node v26.5.0 ya instalado; ruta absoluta porque launchd no hereda el PATH de la sesión).
3. `launchctl kickstart -k gui/$UID/cl.montuschi.pistologo`.

**Verificación:** prueba previa en venv temporal (`/tmp/ytfix`); luego end-to-end por la API real: `/playlist-info` de la playlist PL5OAUs0efntYxigHpZN2PioWRWfTmgX9r (16 temas) → `/process-playlist` con 1 tema → `status: done`, `Chancho En Piedra - Popular Condimento (sin bajo).mp3`. Sin 403 en el log tras el reinicio.

**Respaldos:** `app/main.py.bak_pre_ytdlp_js_20261128_222800`, `requirements.bak_pre_ytdlp_js_20261128_222800.txt` (pip freeze previo).

**Pendiente / decisión de Montu:** el diseño original lo ubicaba en un contenedor Docker en serverX; está corriendo nativo en el Mac Studio (LaunchAgent, venv Python 3.14, demucs 4.0.1 + torch 2.13 con MPS). En serverX no existe ningún contenedor Pistólogo (45 contenedores revisados). Riesgo recurrente: YouTube cambia cada pocas semanas; yt-dlp debe actualizarse periódicamente.

**Bloque Changelog/GitHub:**
```
fix(pistologo): descarga YouTube 403 por falta de runtime JS (EJS)
- yt-dlp 2026.07.04 -> 2026.11.23 + yt-dlp-ejs 0.8.0 (pip "yt-dlp[default]")
- app/main.py: js_runtimes node (/opt/homebrew/bin/node) en los 3 ydl_opts
- Verificado end-to-end: playlist -> MP3 sin bajo
```

═══════════════════════════════════════════════
2026-11-26 (16:40) — Mac Studio: OBS Studio + obs-mcp y escena multicámara "Estudio Bajo" (proyecto personal)
═══════════════════════════════════════════════
**Quién:** Miaude, por pedido de Montu (26-nov). Detalle completo en `docs/GRABACION_MULTICAMARA_OBS.md`.

**Instalado:** OBS Studio 33.0.3 (`brew install --cask obs`); obs-mcp 0.2.0 vía `uv tool install obs-mcp --python 3.12 --with "mcp<2"` (→ `~/.local/bin/obs-mcp`, registrado como `obs` en `claude_desktop_config.json`); helper `~/.local/bin/obscall` (cliente stdio de obs-mcp). obs-websocket habilitado en :4455 con autenticación.

**Perfil OBS:** lienzo y salida 3840×2160 (Montu lo había dejado en 2560×1440 → salida 1920×1080), 60 fps, modo Simple, codificador HW `apple_h264`, calidad HQ, `RecTracks=15` (pistas 1–4), carpeta `~/Movies/EstudioBajo`.

**Escena "Estudio Bajo" (grilla 4K):** Cam iPhone (celda 0,0), Cam Webcam (celda 1920,0); audio: Bajo Scarlett (pistas 1+2), Mic Voz = Trust GXT 232, ex "Mic/Aux" que apuntaba al mic muerto de la webcam (1+3), GarageBand por audio de app `com.apple.garageband10` (1+4).

**Incidentes (RCA):**
1. obs-mcp no arrancaba: `ModuleNotFoundError: mcp.server.fastmcp` (SDK mcp 2.x). Corrección: pin `mcp<2` (1.30.0). Verificado: handshake stdio con 148 tools y llamadas autenticadas a OBS.
2. OBS se cerró al enumerar por WebSocket la propiedad `application` de una fuente sck_audio_capture. Regla: asignar bundle id directo. La escena sobrevivió.
3. Log: `Configured format not found on device` en ambas cámaras → formato personalizado vía WebSocket no aplicado; 60 fps sin confirmar. Se fijará vía UI y se replicará.

**Respaldos:** `basic.ini.bak_pre_4k_*`, `obs-websocket/config.json.bak_pre_ws_*`, `claude_desktop_config.json.bak_pre_obs_*`.

**Pendiente:** formato de cámaras, entrada del bajo en la Scarlett (mono), prueba con GarageBand, grabación de prueba + ffprobe.

**Bloque Changelog/GitHub:**
```
feat(mac-studio): OBS 33.0.3 + obs-mcp (pin mcp<2) y escena multicámara Estudio Bajo
- Perfil 3840x2160@60, Simple, apple_h264 HW, RecTracks=15
- Escena en grilla: Cam iPhone + Cam Webcam; audio Scarlett/Mic/GarageBand en pistas 2-4
- Helper ~/.local/bin/obscall; docs/GRABACION_MULTICAMARA_OBS.md
```

═══════════════════════════════════════════════
2026-11-25 (07:17) — oprisk.cl: portada redirige provisoriamente a /etmday2026/ (302); Publicaciones armonizada
═══════════════════════════════════════════════
**Quién:** Miaude, por pedido de Montu (25-nov 07:16), mientras los socios definen el contenido de la nueva web.

**Cambio nginx:** en `/srv/web/nginx/oprisk.cl.conf` (montado en el contenedor `web` como `/etc/nginx/conf.d`), antes de `location /`:
`location = / { return 302 https://$host/etmday2026/; }`. Solo afecta a la raíz exacta (`oprisk.cl/` y `www.oprisk.cl/`). La home real sigue en `/index.html`; calculadora, publicaciones y demás rutas no cambian. `nginx -t` OK y `nginx -s reload` sin corte. Respaldo: `/srv/web/oprisk.cl.conf.bak_pre_redir_20261125_071730`. 302 (temporal) para que buscadores mantengan la portada.

**Enlaces de "inicio" de la página ETM:** el logo y el enlace "oprisk.cl" del pie pasan de `/` a `/index.html` (si no, volvían a la misma página). Calculadora y publicaciones ya enlazaban `../index.html`. Respaldo `etmday2026/index.html.bak_pre_redir_*`.

**Publicaciones:** ya estaba armonizada (Montu aplicó el archivo del 18-nov); se reinstaló el mismo archivo, sin cambios.

**Revertir la redirección:** borrar el bloque `location = /` (o restaurar el respaldo) y `docker exec web nginx -s reload`.

**Verificación:** `/` y `www` → 302 a `https://…/etmday2026/`; `/index.html`, `/calculadora/`, `/publicaciones/` → 200.

**Bloque Changelog/GitHub:**
```
feat(oprisk-web): portada redirige provisoriamente a /etmday2026/ (302)
- nginx oprisk.cl.conf: location = / { return 302 https://$host/etmday2026/; }
- etmday2026/index.html: enlaces de inicio a /index.html
- publicaciones/index.html: identidad visual unificada (pendiente del 18-nov)
```

═══════════════════════════════════════════════
2026-11-18 (21:35) — oprisk.cl/etmday2026: ajustes de texto pedidos por Montu
═══════════════════════════════════════════════
**Cambios:** antetítulo "Estuviste en el EtMday 2026… o alguien que estuvo te mandó para acá." (puntos suspensivos); bio de Montu: "Cerca de 20 años … principalmente en telecomunicaciones y minería". Respaldo `etmday2026/index.html.bak_*`.

**Bloque Changelog/GitHub:**
```
fix(oprisk-web): etmday2026 — antetítulo con puntos suspensivos y bio de Montu
```

═══════════════════════════════════════════════
2026-11-18 (21:25) — oprisk.cl/etmday2026: v2 de la portada (encabezado, "Modo de uso", "Programa"), numeración y videos a pedido
═══════════════════════════════════════════════
**Quién:** Miaude, por pedido de Montu (18-nov 21:18).

**Cambios:** (1) se elimina el tono de "informe": el antetítulo pasa a "Estuviste en el EtMday 2026. O alguien que estuvo te mandó para acá."; (2) encabezado en azul de marca con cuadrícula de ingeniería y brillo celeste, botones "Conversemos" y "Partir por las preguntas", y una tarjeta "Modo de uso" en clave de prospecto (indicado para, dosis ½ hora, efectos secundarios, contraindicaciones: alergia a la evidencia); (3) el índice pasa a "Programa, en seis movimientos", en tarjetas de 3×2 (2 y 1 columna en pantallas chicas); (4) el número de cada sección tiene el mismo tamaño que su título, separado por una línea; (5) los videos ya no corren solos: con mouse se reproducen al pasar el cursor, en pantalla táctil al tocarlos, con teclado con Enter o espacio; botón de reproducción centrado; sin etiquetas "Fig."; notas al pie se mantienen. Portada de Indecisión regenerada en 6,8 s (la anterior caía en un fundido). Colores con transparencia pasados a variables.

**Respaldos:** `etmday2026/index.html.bak_20261118_211925`, `css/oprisk.css.bak_20261118_211925`, `js/oprisk.js.bak_20261118_211925`. CSS/JS versionados `?v=20261118g`.

**Verificación:** Hallmark CSS limpio; Impeccable en vivo sin hallazgos; capturas a 1440 y 500 px.

**Bloque Changelog/GitHub:**
```
feat(oprisk-web): etmday2026 v2 — encabezado con "Modo de uso" y "Programa", videos a pedido
- etmday2026/index.html: antetítulo nuevo, prospecto, programa en 6 movimientos, sin "Fig."
- css/oprisk.css: portada oscura con cuadrícula, numeración del tamaño del título, tokens rgba
- js/oprisk.js: video al pasar el cursor / tocar / teclado
```

═══════════════════════════════════════════════
2026-11-18 (20:45) — oprisk.cl: rediseño de /etmday2026/ ("informe de investigación") + identidad visual unificada en home y calculadora
═══════════════════════════════════════════════
**Quién:** Miaude, con aprobación de Montu (18-nov 20:32: unificar paleta, contacto@oprisk.cl, LinkedIn de empresa, dejar la web terminada hoy).

**Identidad visual nueva (única para web y pantalla ETM):** paleta tomada del logo y de las láminas del carrusel (`#0a3256`, `#1b5684`, `#1c7399` para texto azul con 4,9:1, `#22a8cc`, `#61c3db`, fondo `#f4f8fb`) y franja superior con el degradado de las láminas. Tipografías: Newsreader (títulos y texto de lectura) + IBM Plex Sans (interfaz y cifras). Salen Inter y JetBrains Mono. Sin mayúsculas espaciadas ni mono en etiquetas.

**`/etmday2026/` (misma URL del QR):** reescrita con CSS propio (sin Tailwind): portada con frase y propósito, índice, 1) preguntas con videos (Culpable, Desgaste, Indecisión + lámina de la pregunta de reportes), 2) método de 5 pasos + "Obvio, ¿cierto?" + video Datos, 3) por qué/cómo/qué + 3 conceptos, 4) "Para tu comité" (reenviable, botón de copiar/compartir el enlace), 5) calculadora, 6) equipo, cierre con el dulce ½ hora, contacto@oprisk.cl y LinkedIn de empresa. Dos notas al pie con el humor aprobado. Videos web H.264 720p sin audio (0,7 a 3,6 MB), reproducción automática solo al entrar en pantalla y nunca con movimiento reducido. Sigue con `noindex`.

**Archivos nuevos:** `oprisk/css/oprisk.css`, `oprisk/css/oprisk-tw.css` (capa para páginas en Tailwind), `oprisk/js/oprisk.js`, `oprisk/assets/logo-web.png` (42 KB; `img/` es de root), `oprisk/etmday2026/media/*`. CSS y JS versionados con `?v=` porque Cloudflare los cachea.

**Home y calculadora:** solo diseño; texto visible verificado idéntico (script de comparación). `tailwind.config` remapea `blue`/`slate`/`black` a la paleta y las fuentes; colores fijos de Chart.js reemplazados; contraste corregido en fondos claros y oscuros. Respaldos `index.html.bak_pre_armonia_20261118_203945` y `calculadora/index.html.bak_pre_armonia_20261118_203945`.

**Pendiente:** `publicaciones/index.html` es de root: el archivo armonizado quedó en `/tmp/publicaciones_index.html.new` de serverX, a la espera del `sudo` de Montu.

**Verificación:** todo responde 200 en público. Impeccable en vivo: ETM 0 hallazgos; home y calculadora solo saltos de nivel de títulos (estructura previa, para la revisión de contenido). Hallmark: CSS limpio.

**Bloque Changelog/GitHub:**
```
feat(oprisk-web): /etmday2026/ como informe + identidad visual unificada
- etmday2026/index.html reescrita; media/ con videos web y posters
- css/oprisk.css (sistema propio), css/oprisk-tw.css (capa Tailwind), js/oprisk.js, assets/logo-web.png
- index.html y calculadora/: paleta del logo + Newsreader/IBM Plex Sans, sin cambios de texto
```

═══════════════════════════════════════════════
2026-11-18 (20:14) — Mac Studio: hooks globales de Impeccable desactivados (Claude Code, Gemini, Codex)
═══════════════════════════════════════════════
**Quién:** Miaude, con aprobación de Montu (18-nov 20:14).

**Causa:** la instalación de Impeccable (entrada anterior) registró hooks globales que corrían en toda sesión (incluido OptiFierro), con un "Design deep pass" de hasta 30 s en cada Stop.

**Cambio:** script `/tmp/quitar_hooks_impeccable.py` quitó solo las entradas cuyo comando contiene `impeccable`: `~/.claude/settings.json` (3: SessionStart, PostToolUse, Stop), `~/.gemini/settings.json` (2: BeforeTool, AfterAgent), `~/.codex/hooks.json` (2: PostToolUse, Stop). Ninguno de los tres tenía otros hooks. Resto de claves intacto; JSON validado. Respaldos `*.bak_pre_hooks_off_20261118_201414`. Las skills y agentes de Impeccable siguen instalados y se invocan a mano (`/impeccable ...` o `impeccable detect <URL>`).

**Reactivar:** `/impeccable hooks on` dentro de Claude Code, o restaurar el respaldo.

**Bloque Changelog/GitHub:**
```
chore(mac-studio): desactiva hooks globales de Impeccable
- ~/.claude/settings.json, ~/.gemini/settings.json, ~/.codex/hooks.json: 7 hooks quitados
- skills impeccable/hallmark siguen disponibles para uso manual
```

═══════════════════════════════════════════════
2026-11-18 (20:09) — Mac Studio: skills de diseño Hallmark + Impeccable instaladas (Claude Code); auditoría inicial de oprisk.cl
═══════════════════════════════════════════════
**Quién:** Montu (instalación), Miaude (verificación y auditoría).

**Instalado:** `npx skills add nutlope/hallmark -g --agent claude-code` → `~/.claude/skills/hallmark` (más `find-skills` de vercel-labs, ofrecido por el instalador). `npx impeccable install` (v4.10.0, motor 0.1.27 en `~/.impeccable/bin/`) → skill en `~/.claude/skills/impeccable`, también en `.gemini`, `.agents`, `.pi`; 5 agentes `impeccable-*` en `~/.claude/agents/` (sin choque con `dev-*` ni `of-*`).

**Efecto colateral a vigilar:** Impeccable registró hooks GLOBALES en `~/.claude/settings.json` (SessionStart, PostToolUse Edit|Write, Stop "Design deep pass" con timeout 30 s), y en `~/.gemini/settings.json` y `~/.codex/hooks.json`. Corren en toda sesión de Claude Code, incluido OptiFierro. El resto de claves de settings.json se conservó.

**Auditoría (solo lectura) de `index.html` y `etmday2026/index.html`:** Hallmark `sloplint.mjs`: home 50 FAIL / 31 REFLEX / 5 WARN; ETM 11 / 8 / 2. Impeccable `detect`: estático home 13, ETM 4; en vivo (URL) ETM 1 (líneas de ~97 caracteres). Calibración: el modo estático de Impeccable no interpreta Tailwind por CDN (falsos positivos de padding y jerarquía); usar `detect <URL>`. En Hallmark, las reglas 20 (stamp) y 48 (tokens) son convenciones internas, no estéticas.

**Bloque Changelog/GitHub:**
```
chore(mac-studio): skills de diseño Hallmark + Impeccable para Claude Code
- ~/.claude/skills/{hallmark,impeccable,find-skills}; ~/.claude/agents/impeccable-*
- hooks globales de Impeccable en ~/.claude/settings.json (pendiente decidir si se limitan)
```

═══════════════════════════════════════════════
2026-11-17 (23:01) — OP Risk: nueva sección /etmday2026/ en oprisk.cl + QR para tarjetas del EtMday 2026
═══════════════════════════════════════════════
**Quién:** Miaude (Mi TI), por pedido de Montu (17-nov 23:00). Urgencia: la URL debe ir al QR de las tarjetas (entrega a Chepu el 18-nov).

**Cambio:** carpeta nueva `/srv/web/var/www/html/oprisk/etmday2026/index.html` (owner `x`, 755/644). No se tocó ningún archivo existente (sin respaldo necesario). Página inicial con textos ya decididos en la Brújula ETM2026: frase corta, propósito (redacción aún por pulir), metodología de 5 pasos con gancho, calculadora (`/calculadora/`), "¿Cuánto cobran?" y contacto (`mailto:contacto@oprisk.cl`). Mismo stack del sitio (Tailwind CDN, Inter + JetBrains Mono). Con `noindex` mientras el contenido sea provisorio.

**URL estable (no cambiar, va impresa en el QR):** `https://oprisk.cl/etmday2026/` — con barra final. Sin barra, nginx responde 301 a `http://oprisk.cl/etmday2026/` (esquema http; Cloudflare lo sube a https).

**Nota nginx:** `oprisk.cl.conf` usa `try_files $uri $uri/ /index.html`: una ruta inexistente devuelve la home con 200, no 404.

**QR:** versión 3, corrección Q, generado con `qrcode` (Python); SVG + PNG 1480 px; decodificación verificada con OpenCV.

**Verificación:** local `curl -H 'Host: oprisk.cl' 127.0.0.1:8080/etmday2026/` → título correcto; público `https://oprisk.cl/etmday2026/` → HTTP/2 200.

**Bloque Changelog/GitHub:**
```
feat(oprisk-web): sección /etmday2026/ para el EtMday 2026 + QR de tarjetas
- oprisk/etmday2026/index.html (nueva, noindex provisorio)
- URL fija impresa en QR: https://oprisk.cl/etmday2026/
```

═══════════════════════════════════════════════
2026-11-16 — SPP: tope de máquinas por operador en el adelanto (241060f) + verificación de averías
═══════════════════════════════════════════════
**Quién:** Mi TI con CCa O4-ADELANTO; aprobación de Montu 16-nov 08:19.

**Causa raíz:** primera corrida real (08:10) con Ola 1+2+Paso 0: el trabajo del día cumplía un operador = una máquina, pero la 2ª pasada del adelanto ("último recurso") repartía a un mismo operador entre varias máquinas vacías (hasta 5: Cerrillos R. Cisterna; Coronel M. Urra), con pocos presentes a las 08:10.

**Cambio:** `ADELANTO_MAX_MAQUINAS_EXTRA_POR_OPERADOR = 1` en `completar_con_adelanto`: máximo 2 máquinas por operador por turno (su máquina del día + 1 extra puntual; sin máquina del día, la 1ª del adelanto cuenta como propia). Corrección del coordinador sobre la primera versión del CCa (que limitaba a 1 al operador sin máquina del día y parcheaba los tests del RCA Coronel 14-10): ahora esos tests pasan sin cambios. Banco: máquinas por operador Calama 1,33→1,21, Cerrillos 1,68→1,32, Coronel 2,29→1,81; cambios de operador Cerrillos 6,1→0,9, Coronel 4,8→1,4; adelanto levemente menor (−0,2 a −0,6 t por planta). 503 tests con las fallas preexistentes de la base. Respaldo `/app/optifierro_v2_BACKUP_20261116_pre_o4.db`. `build --no-cache && up -d` 08:27. Graphify regenerado.

**Verificación de averías (pedido de Montu):** el SPP sincroniza avisos de Cubigest (último sync 08:00, 12 avisos; 0 errores TLS en producción). Estado efectivo: Calama 8/8 y Cerrillos 11/11 operativas; Coronel: Línea Corte Coronel operativa (coincide con Cubigest), Curvadora 2 detenida (aviso DET abierto desde 01-abr-2026, sin solución) y Dobladora 4 semioperativa — a contrastar con el informe de Cubigest.

**Bloque Changelog/GitHub:**
```
241060f (cajita-viaje-deploy) — tope de máquinas por operador en el adelanto
- motor: ADELANTO_MAX_MAQUINAS_EXTRA_POR_OPERADOR=1 (máx. 2 máquinas por operador por turno)
```

═══════════════════════════════════════════════
2026-11-15 (23:20) — Ollama dado de baja en el Mac Studio; Estudio de Video migrado a Carlitos3.6; Carlitos3.8 con thinking OFF por defecto
═══════════════════════════════════════════════
**Quién:** Miaude (bibliotecario), por decisión de Montu (15-nov 23:17).

**1. Baja de Ollama:** `brew services stop` + `brew uninstall ollama` (el autoremove de Homebrew retiró también `mlx` y `mlx-c`, huérfanos; Phosphene usa su propio MLX y sigue OK). Se borró `~/.ollama` (28 GB). Se movieron fuera de LaunchAgents los plists `sh.brew.ollama`, `cl.montuschi.ollama-env` y `cl.montuschi.ollama-warmup` y se ejecutó `launchctl unsetenv OLLAMA_HOST`. Respaldo en `~/backups/ollama_retirado_20261115/` (Modelfiles, lista de modelos, plists). Verificado: sin procesos, puerto 11434 libre, sin binario.

**2. Consumidor no detectado en la ronda anterior — Estudio de Video:** el grep del Mac se había colgado y se cortó. `estudio_estado` reveló que el estudio usaba Ollama en tres puntos: el prompt de video (MCP `nucleo.py`), el prompt de música (`post-app/prompt_en.py`) y los subtítulos (`bin/ev-traducir`). Los tres se migraron a llama-server `carlitos3-6` con `enable_thinking=false` por petición (ev-traducir: `response_format json_schema`). Identificadores renombrados `ollama_*` → `llm_*`; `estudio_estado` reporta `llm`; la validación "100% local" acepta `192.168.1.102` (IP propia del Mac). Respaldos `*.bak_pre_llamaserver_*`. Pruebas reales OK en los tres caminos. Se reinició post-app; **el MCP `estudio-video` toma el cambio al reiniciar Claude Desktop**.

**3. Carlitos3.8 sin thinking:** en Pi pensaba demasiado; el `reasoning: false` de Pi no apaga el servidor. Se agregó `--chat-template-kwargs {"enable_thinking":false}` al plist (respaldo `.bak.20261115_*`) y se recargó el servicio. Verificado: sin parámetro, 0 caracteres de razonamiento y 4 tokens; con `chat_template_kwargs.enable_thinking=true` por petición, razona (54 tokens). Procedimiento de activación (por petición o permanente): `LLM_LOCALES_COMO_ACCEDER.md` §4.1. Carlitos3.6 queda con thinking ON (default del template).

**Bloque Changelog/GitHub:**
```
chore(llm-locales): baja de Ollama; Estudio de Video a llama-server; Carlitos3.8 thinking OFF
- Mac Studio: brew uninstall ollama, ~/.ollama borrado (28 GB), LaunchAgents retirados
- estudio-video: nucleo/server/videos, prompt_en.py, ev-traducir -> carlitos3-6 (/v1, enable_thinking=false)
- carlitos38.plist: --chat-template-kwargs {"enable_thinking":false}; activación documentada en §4.1
- docs: LLM_LOCALES §1/§2/§4.1/§6/§7, INVENTARIO_MAESTRO
```

═══════════════════════════════════════════════
2026-11-15 (noche) — Miaude pasa a ser el bibliotecario de La Biblioteca; consumidores de Ollama, Flash y Lite migrados a Carlitos3.6/3.8
═══════════════════════════════════════════════
**Quién:** Miaude, por decisión de Montu (15-nov 22:53).

**Decisión de Montu:** Miaude es el bibliotecario responsable de La Biblioteca. Montu usará ocasionalmente agentes de LibreChat para consultar. Cada vez que Miaude documenta, se lo informa en pantalla, solo para que tome conocimiento (no es un paso de aprobación).

**Causa raíz del cambio colateral:** al dejar solo Carlitos3.6/3.8 con arranque automático (entrada anterior), quedaban apuntando a modelos que ya no arrancan solos: Hermes Rabín, Nacho y Risko (primario Flash :11500; Rabín con respaldo Lite :11502) y el agente Nacho de LibreChat (Mac-Flash). Con el modelo apagado, Hermes cae a OpenRouter (nube).

**Cambios:**
- Hermes (`/home/x/.hermes/config.yaml`, `profiles/nacho/config.yaml`, `profiles/risko/config.yaml`; respaldos `.bak_pre_carlitos_*`): primario `carlitos3-6` @ :11504; respaldo de Rabín `carlitos3-8` @ :11505. Reiniciados `hermes-gateway`, `hermes-gateway-nacho` y `hermes-risko` (los tres activos). Tool calling contra :11504 verificado desde serverX.
- LibreChat: agente Nacho → provider `Mac-Carlitos36`, model `carlitos3-6` (Aurora ya estaba ahí).
- `biblioteca/clasificar_directo.py` (respaldo `.bak_pre_llamaserver_*`): Ollama `/api/chat` → llama-server `/v1/chat/completions`, `carlitos3-6`, `response_format=json_object`, timeout por defecto 60 → 120 s. Prueba de `__main__` OK (24 s).
- Jan.app (Mac Studio, respaldo `settings.json.bak_pre_carlitos_*`): `ollama_local` desactivado; nuevos proveedores `llama_server_carlitos36/38`.
- Documentación: `COMO_USAR_LA_BIBLIOTECA.md` reescrito (roles, protocolo del bibliotecario en 8 pasos, `registrar_cambio` dentro del contenedor `biblioteca-mcp`, clasificador con llama-server). `LLM_LOCALES_COMO_ACCEDER.md` §6 (consumidores actuales) y §7 (migración de Ollama). Aurora marcada como solo consulta o retirada en `AGENTES_ECOSISTEMA.md`, `INVENTARIO_MAESTRO.md`, `biblioteca/README.md`, `BIBLIOTECA_LIBRECHAT.md` y `harness/aurora/HARNESS.md`. `skill_infra_serverx.md`: se elimina el contenedor Ollama inexistente.

**Pendiente (decisión de Montu):** decomisar Ollama en el Mac Studio (`sh.brew.ollama`, 23 GB en disco). Ningún consumidor activo lo usa.

**Bloque Changelog/GitHub:**
```
docs(biblioteca): Miaude bibliotecario; migración de Ollama/Flash/Lite a Carlitos3.6/3.8
- clasificar_directo.py: Ollama /api/chat -> llama-server /v1 (carlitos3-6), timeout 120s
- Hermes Rabín/Nacho/Risko + LibreChat Nacho: primario carlitos3-6 (:11504)
- COMO_USAR_LA_BIBLIOTECA.md reescrito (roles + protocolo); Aurora = solo consulta
- LLM_LOCALES_COMO_ACCEDER.md: consumidores actuales y estado de Ollama
```

═══════════════════════════════════════════════
2026-11-15 — Mac Studio: al reiniciar solo arrancan Carlitos3.6 y 3.8; Model Manager corregido; warmup de Ollama deshabilitado; nueva guía LLM_LOCALES_COMO_ACCEDER.md
═══════════════════════════════════════════════
**Quién:** Mi TI, a pedido de Montu (15-nov 22:42).

**Síntoma:** tras reiniciar el Mac Studio, el Model Manager mostraba todos los modelos cargados; Montu quiere que arranquen solo Carlitos3.6 y Carlitos3.8.

**Causa raíz (3 capas):**
1. Flash, Lite y Coder-Flash tenían `RunAtLoad=true` + `KeepAlive=true` en sus LaunchAgents → launchd los levantaba al iniciar sesión.
2. `cl.montuschi.ollama-warmup` cargaba en Ollama `qwen3.6:35b-a3b` con `keep_alive:-1` (23 GB, duplicado de Carlitos3.6 e invisible para el Model Manager), además de dos modelos que ya no existen (`carlitos`, `gemma3:27b`).
3. Model Manager: `is_loaded()` = `launchctl list <label>` con rc=0. Al iniciar sesión, launchd hace bootstrap de TODOS los plists de ~/Library/LaunchAgents (aunque tengan RunAtLoad=false) → falso "cargado", RAM comprometida inflada y el botón Cargar respondía "ya está cargado".

**Cambios (Mac Studio, 192.168.1.102):**
- `~/Library/LaunchAgents/cl.montuschi.llama-server{,-gptoss,-coderflash}.plist`: `RunAtLoad=false`, `KeepAlive=false` (respaldos `.bak.20261115_2243xx`).
- `cl.montuschi.ollama-warmup`: `bootout` + `launchctl disable`, plist renombrado a `.disabled` (respaldo `.bak.20261115_224315`).
- `/Users/montu/apps/model-manager/server.py` (respaldo `server.py.bak.20261115_224401`): nuevas `_launchctl_list()` / `is_bootstrapped()`; `is_loaded()` = hay PID vivo; `do_load` hace bootstrap solo si no está bootstrapped; `do_unload` hace bootout si está bootstrapped.

**Verificación:** simulación del estado post-reinicio (bootstrap de Flash/Pro/VL sin arrancarlos) → solo corren Carlitos3.6 y 3.8, RAM comprometida 35,9 GB, el resto en rojo. Carga y descarga de Flash por la API del Model Manager OK (bootout asíncrono, unos segundos). Reinicio físico pendiente de confirmación visual por Montu.

**Documentación:** nuevo `docs/LLM_LOCALES_COMO_ACCEDER.md` (regla única llama-server, catálogo de endpoints con `model` y puertos, ejemplos curl/Python, arranque, checklist de modelo nuevo, consumidores legados de Ollama). INVENTARIO_MAESTRO: tabla de persistencia corregida, Ollama marcado como legado, "Modos de operación" marcado como supersedido.

**Hallazgo (no corregido, decisión de Montu):** Ollama escucha solo en 127.0.0.1 → `biblioteca/clasificar_directo.py` (que apunta a 192.168.1.102:11434) no puede funcionar desde serverX; el harness de Aurora apunta a un modelo de Ollama inexistente. Migrar ambos a Carlitos3.6 (:11504) y luego decomisionar Ollama.

**Bloque Changelog/GitHub:**
```
docs(llm-locales): regla única llama-server + arranque solo Carlitos3.6/3.8
- LaunchAgents Flash/Lite/Coder-Flash: RunAtLoad=false, KeepAlive=false
- ollama-warmup deshabilitado (cargaba 23 GB duplicados al iniciar)
- model-manager: is_loaded = PID vivo (fix falso positivo tras reinicio)
- nuevo docs/LLM_LOCALES_COMO_ACCEDER.md; INVENTARIO_MAESTRO actualizado
```

═══════════════════════════════════════════════
2026-11-15 — SPP Paso 0 desplegado (4ba0b48): el avance real y las etapas hechas llegan al Motor; Vista Semanal y compromisos sin cambios; documentación en La Biblioteca
═══════════════════════════════════════════════
**Quién:** Mi TI (coordinador) con CCa O3-PASO0 (3 vueltas) y CCa DOC; aprobación de Montu 15-nov 02:34 (diff aprobado; Vista Semanal y compromisos = foto estática, no deben cambiar).

**Causa raíz previa:** `_obtener_pids_pendientes` calculaba `avance_pct` solo para filtrar <100 y no lo devolvía; la vía Cuadro/Optisteel no traía avance ni etapas; `ajustar_ruta_por_avance` del Motor estaba inerte en producción.

**Cambios:**
- `routers/programacion.py`: `_obtener_pids_pendientes(..., conocimiento, enriquecer_etapas=False)`; solo las llamadas del Motor (scheduler, POST /generar, adelanto) enriquecen con `avance_pct` y `etapas_hechas` (máquinas con producción en PIEZA_PRODUCCION, consulta acotada por lotes); si falla el enriquecimiento la generación sigue con ruta completa + `alerta_etapas_adelanto`. Vista Semanal y compromisos semanales sin cambios (test de regresión).
- `motor_v2.py`: `_ruta_pendiente` quita las etapas ya registradas; sin dato de etapas, ruta completa; heurística por % apagada (`USAR_HEURISTICA_AVANCE=False`).
- `main.py`: el scheduler pasa `conocimiento` explícito y el adelanto nocturno emite la misma alerta.
- **Corrección 4ba0b48 (detectada en prueba en vivo antes de su primera corrida):** con la matriz de rutas congelada de un paso, etiquetas al 50% (cortadas, falta doblado) quedaban con "todas las etapas hechas" y se excluían (Cerrillos 11, Calama 47). Ahora solo avance >= 100 excluye; si la ruta histórica parece completa con avance < 100 se conserva la ruta histórica y se marca `alerta_ruta="ruta_historica_incompleta"`.
- Verificación: 497 tests con las fallas preexistentes de la base; prueba en vivo: universo del Motor = foto (Calama 2457, Cerrillos 2587, Coronel 432) y etapas hechas en las etiquetas al 50% (141 / 11 / 22). PIE_AVANCE observado: solo 50 (cortado, falta un paso; solo en máquinas de corte) y 100 (terminada).
- Respaldo BD previo: `/app/optifierro_v2_BACKUP_20261115_pre_paso0.db` (+ host). Sin cambios de datos.
- Graphify regenerado en 4ba0b48.

**Documentación (CCa DOC):** nuevo `docs/SPP_REGLAS_MOTOR_Y_DATOS_2026-11.md` (reglas del Motor, presencia, cajitas/largo real, indicadores, catálogo CER 108, esquema Cubigest, procedimiento de trabajo en paralelo); `docs/MAPA_DECISIONES_SPP.md` actualizado (ASG-05 a 25 min; ASG-15..23). Catálogo de La Biblioteca 531→644 filas (respaldo `catalogo.db.bak_pre_doc_20261115`), verificado con 15 consultas `buscar_tema`.

**Pendiente:** primera corrida real del scheduler lunes 08:10 (revisar logs `[paso0]`); continuidad día/noche (diseño en `o2-motor_reporte.md`, sin implementar); rotación de la contraseña de Cubigest; hebras 8–16 Cortadora Manual Coronel (Remiz).

**Bloque Changelog/GitHub:**
```
4ba0b48 (cajita-viaje-deploy) — SPP Paso 0
- programacion: avance_pct + etapas_hechas solo para el universo del Motor (enriquecer_etapas); foto semanal intacta
- motor: _ruta_pendiente por etapas registradas; heurística por % apagada; avance<100 nunca excluye (alerta_ruta)
- main: conocimiento explícito y alerta de etapas en el adelanto nocturno
```

═══════════════════════════════════════════════
2026-11-15 — SPP Ola 2 desplegada (016f064): averías por Estado de Cubigest, Maestros sin hardcode, adelanto con mismo operador; hebras Calama; reglas de seguridad de Carlitos
═══════════════════════════════════════════════
**Quién:** Mi TI (coordinador) con CCa (O2-MOTOR, O2-PRESENCIA, O2-AVERÍAS); aprobación de Montu 15-nov 02:11.

**Causa raíz (Schnell Cerrillos excluida 09–15 nov):** el sync de avisos (`routers/averias.py::sync_averias_cubigest`) solo traía avisos con FechaRegistro de los últimos 3 días o EstadoMaq distinto de OP; un aviso antiguo que pasa de DET a OP deja de cumplir ambas condiciones y la fila local quedaba congelada en DET. Además OP sin validación de supervisor se mapeaba a "no-liberada" (afectó a las Tecmor S40 1/2). Confirmado en Cubigest: aviso 75392 EstadoMaq=OP, FechaSolucion 2026-11-09 08:37, EstadoSupervisor OK. La columna "Estado" del informe de averías = `NotificacionAveria.EstadoMaq` (procedimiento SP_Consultas_Averias).

**Cambios (merge integ/ola2 = 016f064, `build --no-cache && up -d`):**
- Averías: re-sincronización por Id de los avisos abiertos localmente; EstadoMaq OP = operativa siempre, DET = detenida (regla de Montu: manda la columna Estado). Sync manual ejecutado: 26 avisos; las 11 máquinas de Cerrillos operativas (incl. Curvadora Schnell, Tecmor S40 1 y 2, EURA 20_1).
- Cargos: retirado el override hardcodeado de Maestros de Calama (Erick Urquizu y Rafael Columba son "Operador Junior" en GeoVictoria desde el 09-nov).
- Motor: adelanto en 2 pasadas (`ADELANTO_PREFERIR_MISMO_OPERADOR=True`): primero llena cada máquina con su propio operador; segunda máquina solo como último recurso. Banco Coronel: cambios de operador por máquina 7,8→4,8; máquinas por operador 2,52→2,29; sin pérdida de kg.
- Verificación: 462 tests con las fallas preexistentes de la base (una corregida); `test_exportar_indicadores` es intermitente por orden de ejecución (preexistente, Ola 1).

**Datos:** `hebras` 8–16 mm del Carro de Corte de Calama = 1 (Calama trabaja a 1 hebra; antes 2 por posible contaminación del id 16). Respaldos `/app/optifierro_v2_BACKUP_20261115_pre_ola2.db` y `..._pre_hebras.db` (copiados a `backend/` en TO). La Cortadora Manual de Coronel queda con 2 en 8–16 (pendiente confirmar con Remiz).

**Seguridad — reglas de Carlitos (incidente bitácora 36):** su prompt (`~/.claude/carlitos-sp.md`) pedía "reutilizar las credenciales del backend", lo que llevó a reimplementar la conexión sin cifrado y escribir la contraseña en un script. Corregido: núcleo de seguridad con reglas 6–9 (credenciales, prohibición de conexiones propias, ejecutor fijo `~/spp-work/herramientas/cubigest_ro.sh` como única vía a Cubigest, resumen del Protocolo de Trabajo Seguro); prompt actualizado (identidad 3.6/3.8 y sección Cubigest). Respaldos `.bak_pre_incidente_*`. **Pendiente: rotación de la contraseña de la cuenta de Cubigest del SPP (TI de TO).**

**Graphify:** regenerado en 016f064 (2245 nodos, 3959 aristas).

**En curso:** carril O3-PASO0 (avance real y etapas hechas al Motor, aprobado por Montu).

**Bloque Changelog/GitHub:**
```
016f064 (cajita-viaje-deploy) — SPP Ola 2
- averias: re-sync por Id de avisos abiertos; EstadoMaq OP=operativa / DET=detenida
- cargos: retirado override hardcodeado de Maestros (GV regularizado)
- motor: adelanto en 2 pasadas, preferencia mismo operador en misma máquina
```

═══════════════════════════════════════════════
2026-11-15 — SPP Ola 1 desplegada (cd2de67) + purga de historial git + datos de máquinas y Maestros
═══════════════════════════════════════════════
**Quién:** Mi TI (coordinador) con CCa en paralelo (carriles A, B, C, D, E, F, H, K8) y Carlitos3.6 (datos Cubigest); revisión y aprobación de Montu (15-nov 00:56).

**Purga de historial (pedido de Montu):** se eliminaron de TODO el historial del repo RodMontu/Optifierro-V2 dos respaldos de BD versionados por error: `backend/optifierro_v2.db.TO_backup` (57 KB) y `backend/optifierro_v2.db.backup_20260330_2328` (496 KB). `git filter-repo --invert-paths` sobre un mirror; verificado 0 commits/0 objetos con esas rutas y árbol final idéntico salvo esos 2 archivos; push forzado con lease en cajita-viaje-deploy, main, master y respaldo/auditoria-tiempos-2026 (feat/ui-dashboard no los contenía). TODOS LOS HASHES ANTERIORES CAMBIARON (b8a0e97 ya no existe en el remoto). Respaldo completo previo (contiene los archivos): `~/spp-work/respaldos/repo_pre_purga_20261115.bundle` (solo Mac Studio). Los 2 archivos se apartaron en TO a `C:/Users/OptiFierro/Desktop/respaldos_bd_fuera_repo/`. TO sincronizado con `git fetch` + `git reset --hard origin/cajita-viaje-deploy` (sin cambios locales rastreados). Pendiente: GitHub puede conservar vistas en caché de commits antiguos; para purga total se requiere solicitud a GitHub Support. Clones antiguos (Graphify, otros) deben re-sincronizarse.

**Código desplegado (merge de integ/ola1 = cd2de67), `docker compose build --no-cache && up -d`:**
- Presencia (P1): GeoVictoria caído/desactualizado → respaldo (turnos_programados o matriz) con `alerta_presencia`; GeoVictoria fresco sin personas → vacío + alerta (nunca "usar todos"); turno noche solo si GeoVictoria muestra personas de noche. RCA Cerrillos 05-nov: datos de GV del 04-nov (clave caducada) + respaldo silencioso metió a operadores de noche en el día.
- Motor (P6, P8–P11): setup 25 min; diámetro estable por máquina; un operador por máquina toda la jornada (Maestro si existe, si no rotación del día hábil anterior; competencias mandan; corte primero); jerarquía atrasados→día→adelantados (con tests); corte previo de lo que se dobla. Adelanto: no duplica etiquetas ya programadas en el turno (bug K8: hasta 23,5% de carga inflada).
- Cajitas (P7): mismo diámetro y mismo largo real (`Piezas.LargoReal`, normalizado metros/mm); largo_real propagado al Gantt y a las series del Motor.
- Indicadores (N1): t terminado / t sin terminar / procesamiento en UI y Excel/PDF; banner de alerta de presencia.
- Catálogo (P22/P3): CER 108 local con `origen='manual_spp'`; edición de diámetros/hebras filtra por sucursal (antes un maquina_id compartido —id 16— modificaba 3 plantas a la vez).
- Ingesta (P2): resumen diagnóstico semanal en la importación del Cuadro. Banco de pruebas `backend/bench`.
- Verificación: 444 tests con las mismas 15 fallas preexistentes de la base (tablas ausentes en el snapshot); frontend compila; banco (5 días hábiles): cambios de Ø −33/−45/−53%, cambios de operador por máquina 33→0,6 / 30→1,9 / 31→7,8 (Calama/Cerrillos/Coronel), duplicados 0.

**Datos (BD producción, respaldos `/app/optifierro_v2_BACKUP_20261115_pre_ola1.db` y `..._pre_datos_ola1.db`, ambos copiados a `backend/` en TO):**
- Migración `migraciones/20261114_cer108.py --aplicar --diametros 8..36 --hebras 1`: CER 108 (Calama, maquina_id 801, manual_spp), columna `origen` en maquinas_info, columna "CER 108" en operadores_matriz.
- `diametros` Ø18–36 = 1 (se mantiene 8–16) en Carro de Corte (Calama) y Cortadora Manual (Coronel); `hebras` Ø18–36 = 1 donde era 0. Causa: ambas estaban 8–16 (id 16 compartido con EURA 20_3); en 5 días Calama mandó 299 tareas Ø18+ a la Cortadora Manual y 15 al Carro de Corte.
- Coronel sin Maestros (decisión de Montu: rotación diaria; Remiz puede asignar Maestros desde el Gestor): 9 máquinas con Operador_Habitual/Noche = NULL (antes: Cortadora Manual, Dobladora 2, TJK 1, TJK 2).
- `docker restart optifierro-backend` (solo recarga del catálogo de recursos tras la migración; el código ya estaba construido con --no-cache). CER 108 visible en Gestor con marca manual.
- Graphify regenerado en cd2de67 (2208 nodos, 3890 aristas).

**Pendiente:** Ola 2 en curso (adelanto con mismo operador; diseño continuidad día/noche; averías por columna Estado de Cubigest —caso Schnell Cerrillos—; retiro del override de Maestros de Calama; tótem y estaciones no registradas). Hebras 8–16 de Carro de Corte y Cortadora Manual Coronel = 2 (posible contaminación por id 16; Calama trabaja a 1 hebra): validar con jefes de planta.

**Bloque Changelog/GitHub:**
```
cd2de67 (cajita-viaje-deploy) — SPP Ola 1
- presencia: GV caído vs sin personas, guarda de fecha, noche por GeoVictoria, alerta_presencia
- motor: setup 25, diámetro estable, operador estable (Maestro/rotación), corte previo, jerarquía; adelanto sin duplicados
- cajitas por Ø + largo real; largo_real en Motor y Gantt
- indicadores terminado/sin terminar/procesamiento (UI + Excel/PDF)
- catálogo: CER 108 manual_spp + migración; diámetros/hebras por sucursal
- ingesta: resumen semanal; banco de pruebas backend/bench
- historial: purgados 2 respaldos de BD (filter-repo, push forzado)
```

═══════════════════════════════════════════════
2026-11-05 — SPP: FP-LC con unidades normalizadas (metros/mm), Maestros de Calama, diámetro en Bolsa, duración en modal (commit b8a0e97)
═══════════════════════════════════════════════
**Quién:** Mi TI; revisado y aprobado por Montu (diff y despliegue, 05-11 00:10).

**Causa raíz (#1 FP-LC Coronel y #8 largos ×1000):** `largo_a` llega con unidades mezcladas: METROS desde Cubigest (`Piezas.largo`, p. ej. 5.05 / 8.699999809265137) y MM desde el Cuadro/Optisteel (`trabajos_optisteel`, p. ej. 5050, rama «viene_de_futuro»). La UI multiplicaba siempre ×1000 (→ 5.050.000 mm) y `es_despacho_directo` comparaba contra 6000–12000 mm, por lo que con datos de Cubigest NUNCA disparaba (evidencia: análisis de tareas guardadas, no el log `[B45]`, que es nivel INFO y no se ve en `docker logs`) y había tareas Forma 1 de acero delgado de 6–12 m programadas en las 3 plantas (Cerrillos ≈26 t, Calama ≈16 t, Coronel ≈7,6 t en las últimas programaciones guardadas).

**Cambios (commit b8a0e97, rama cajita-viaje-deploy, pusheado):**
- `backend/motor_v2.py`: nuevo `largo_a_mm()` (valor ≥100 = mm; <100 = metros); `es_despacho_directo` lo usa y redondea (tolera float32); AG: Forma 1 con largo = 12000 mm = barra completa → FP-LC (fix `lc` revisado por Montu); agrupación de series usa `largo_a_mm`. Efecto: la regla FP-LC ahora aplica de verdad en Cerrillos, Calama y Coronel.
- `backend/cargos.py` + `routers/jornada.py` + `routers/operadores.py`: override TEMPORAL y HARDCODEADO de Maestros Operadores (Erick Urquizu Flores, Rafael Columba Mavrich; GV los clasifica «Ayte del Operador»). Marcado `TODO-SISTEMICO`: pendiente tabla/campo de override por colaborador y sucursal, editable en el Gestor de Operadores.
- `frontend/.../GestorProgramacion.tsx`: diámetro visible en las cajitas de la Bolsa (#6); «Duración estimada: N min» en el modal de la orden (#7); `largoAMm()` para las 3 vistas de largo (#8).
- Tests nuevos/ampliados: `test_maestros_forzados.py`, `test_despacho_directo_barra.py` (44 tests OK con test_cargos_grua y test_f4_operadores).
- Respaldos: `*.bak_pre_maestros_20261105`, `*.bak_pre_unidades_20261105`, `GestorProgramacion.tsx.bak_pre_bolsa_largo_20261105`.
- Despliegue: `docker compose build --no-cache && up -d`; verificado dentro del contenedor (FP-LC AD 12 m = True; AG 12 m = True; AG 9,1 m = False; Maestros = operador) y 0 errores en logs.
- Graphify regenerado en b8a0e97 (1799 nodos, 3102 aristas); respaldo previo en ~/graphify-backups.

**Pendiente:**
- Renovar la clave de GeoVictoria (scraper bloqueado; el log sigue mostrando datos del 11-03). Verificar corrida de las 08:06 y «Geovictoria: N/14 presentes».
- Hacer sistémico el override de Maestros (TODO-SISTEMICO).
- Reportes que mencionen «largo» deben tener en cuenta que `largo_a` es mixto hasta unificar la fuente (hoy se normaliza en `largo_a_mm`).
- Validado 2026-11-14: desde el 06-nov hay 0 tareas Forma 1 AD 6–12 m en las 3 plantas (antes decenas).

**Bloque Changelog/GitHub:**
```
b8a0e97 fix(spp): FP-LC con unidades normalizadas, Maestros Calama, Bolsa con diametro, duracion en modal
- motor_v2: largo_a_mm (metros/mm); FP-LC dispara con datos de Cubigest; AG forma 1 de 12000 mm = despacho directo
- cargos/jornada/operadores: override temporal Maestros Calama (TODO-SISTEMICO)
- GestorProgramacion: diametro en Bolsa, duracion estimada en modal, largo normalizado
```

═══════════════════════════════════════════════
2026-11-04 — SPP Calama: depuración de dotación (matriz) y compatibilidad COIL 14 M — solo datos, sin cambio de código ni despliegue
═══════════════════════════════════════════════
**Quién:** Mi TI; instrucción de Montu tras minuta Calama (Francisco Ramos), puntos 3, 4, 5 y 9.

**Causa raíz / hallazgos:**
- Widget de presencia «N/M»: M = filas de `operadores_matriz` de la sucursal (no es dotación real). Calama tenía 17 (incluía a Miguel Columba, desvinculado, y a Jhomar Rodríguez, mecánico).
- Sincronización GeoVictoria: el scraper (geovictoria_scheduler → geovictoria_api) quedó bloqueado desde la corrida de las 21:15 locales por «Your password has expired» en la cuenta de GV (evidencia: captura de pantalla del scraper y logs). Las corridas de la mañana fueron OK; el «0/17» no se explica por la caducidad. Requiere que Montu/admin de GV renueve la clave (Mi TI no toca credenciales).
- Hallazgos laterales sin resolver: job nocturno de Calama usó fallback de la matriz (fecha de datos 11-03 vs esperada 11-04); Coronel sin mapeo de usuarios GV (usa todos los presentes); Cerrillos Cuadro/Optisteel con HTTP 500 desde 192.168.1.195 (snapshot desactualizado).
- COIL 14 M (Calama) tenía formas compatibles con diámetros que la máquina no procesa (Ø22). El Motor ya bloquea por `diametros_x_maquina`, por lo que el cambio es informativo (pantalla Gestor de Piezas).

**Cambios (BD `/app/optifierro_v2.db` en `optifierro-backend`, vía `docker exec -i ... python -`, con respaldo por backup API y `wal_checkpoint(TRUNCATE)`):**
- `operadores_matriz` sucursal 1: DELETE ids 59 (`jrodriguez`) y 64 (`mcolumba`). 17 → 15 filas.
- `compatibilidad_formas` COIL 14 M sucursal 1: UPDATE compatible=0 en formas 7, 11, 20, 32, 34, 43, 82, 120, 154, 274 (10 filas; quedan 85 compatibles, 11 en 0).
- Respaldo: `/app/optifierro_v2_BACKUP_20261104_pre_depuracion_calama.db` (contenedor) copiado a `backend/` en TO (95 MB, integrity_check ok, 62 filas operadores_matriz = estado previo).
- Sin deploy: efecto en la próxima generación / Reprogramar.

**Pendiente (decisión de Montu):**
- Llegar a «14» exacto exigiría sacar de la matriz a los 2 Supervisores (ids 61 Castillo Cisternas, 62 Herrera Guerra) y agregar a Ronald Quispe Machaca (Ayte en GV, no está en matriz). No hecho.
- COIL 14 (sin «M») tiene la misma contaminación en formas 7, 11, 20, 34, 82, 154; formas 10 (Ø16) y 147 (Ø25) fuera de alcance; la forma 274 quedó sin máquina compatible; formas 120 y 154 solo Carro de Corte.
- Renovar clave GeoVictoria y verificar el log «Geovictoria: N/14 operadores presentes» en la corrida de las 08:06 locales.

**Bloque Changelog/GitHub:** sin commit (solo datos). Referencia: `LOG_CAMBIOS_2026.md` 2026-11-04 «depuración dotación Calama + COIL 14 M».

═══════════════════════════════════════════════
2026-11-04 — SPP Motor: especificación de ruteo de formas sin historia por geometría (solo documentación, sin cambio de código)
═══════════════════════════════════════════════
**Quién:** Mi TI; decisiones y dato de Montu (radios k,l,m,n = radios de curvatura, según Roberto).

**Qué:** nuevos `docs/SPEC_MOTOR_RUTA_FORMAS_NUEVAS.md` y `docs/agentes/CCa_ruta_geometria_MASTER_PROMPT.md`. Fuente de geometría elegida: `DetalleForma` (a..j tramos, k..n radios); `DetalleFormas` (X,Y) descartada como geometría (son posiciones de etiquetas). Regla v1 validada contra 930 rutas históricas (acero grueso: tramos>1 o radio≠0 detectan dobladora/curvadora en 271/288). Sin cambios en el Motor ni despliegue. Accesos a Cubigest (solo lectura): bitácora 30.
Actualización 23:50: añadidos al SPEC §2b (matriz_rutas.json congelado 2026-03-19, ventana 12 meses, NroPasos=1 por agrupar por dp.id; validación es aproximada), §2c (jerarquía de objetivos: fechas con clientes > producción; alerta de elemento nuevo), decisión D7 (regenerar historia de rutas) y tarea F0b.

═══════════════════════════════════════════════
2026-11-04 — SPP Gestor de Piezas: el guardado de compatibilidad forma-máquina ya no se pierde (commit e44357c)
═══════════════════════════════════════════════
**Quién:** Mi TI; detectado por Montu con Remiz Rivano (jefe de planta Coronel), forma 58.

**Causa raíz:** `PUT /api/piezas/formas/{id}` solo hacía `UPDATE`. En Coronel `compatibilidad_formas` es dispersa (forma 58 solo tenía `Curvadora 1`=0); al activar una máquina sin fila el UPDATE afectaba 0 filas y respondía «success». La UI hacía merge optimista y el cambio desaparecía al recargar. El Motor NO lee esta tabla (por eso Reprogramar no cambió nada).

**Cambios:**
- `backend/routers/piezas.py`: UPSERT (UPDATE; si rowcount=0 → INSERT); respuesta con `updated`/`inserted`/`ignored`; valores no booleanos se ignoran e informan.
- `frontend/src/components/domain/GestorPiezas.tsx`: `handleSaveEdit` valida la respuesta y muestra error si no es success o hay `ignored`.
- `backend/test_piezas_upsert.py` (nuevo, 4 casos, OK).
- Respaldos: `piezas.py.bak_pre_piezas_20261104`, `GestorPiezas.tsx.bak_pre_piezas_20261104`.
- Despliegue: `docker compose build --no-cache && up -d` (motor_v2.py sin revisar stasheado durante el build y restaurado). Sin cambios de esquema.

**Pendiente (decisión de Montu):** conectar compatibilidad_formas/rutas editables al Motor; forma 58 Coronel sin historial de ruta (ruteo por diámetro).

═══════════════════════════════════════════════
2026-11-04 — SPP Calama: competencias de operadores por máquina (dictado de Montu) — datos, sin cambio de código
═══════════════════════════════════════════════
**Quién:** Mi TI (cruce con GeoVictoria, respaldo y escritura en `operadores_matriz`); Montu (dictó operadores y máquinas).

**Qué se hizo (sucursal 1, Calama):**
1. Respaldo previo: `backend/optifierro_v2_BACKUP_20261104_pre_calama_ops.db` (`integrity_check` ok, 60 filas en `operadores_matriz`).
2. `eurquizu` (Erick Urquizu): + Robomaster 60.
3. Filas nuevas (turno día; cargo GeoVictoria «Operador Junior/Senior»): `jmilla` (Jeferson Alejandro Milla Ayabire): Robomaster 60; `ltraslavina` (Luis Mateo Traslaviña Cisterna): Dobladoras.
4. El resto del dictado ya coincidía con la base (Ochoa, Quispe, Ramírez, Paco, López, Columba). Sin cambios en `maquinas_info` (habituales).
5. Mapeo de máquinas: «Tecmor 1/2» → `Dobladoras` (única dobladora de Calama en el SPP); «Eura 20» → `EURA 20_2`; «RoboMaster» → `Robomaster 60`.

**No aplicado (pendiente de Montu):** (a) ayudantes según GeoVictoria («Ayte del Operador»): Luis Ayabire, Joan Ignacio Castillo, Ronaldo Takana («R. Catana»); (b) «Curvadora» (Paco, Milla): no existe en las 8 máquinas SPP de Calama; (c) Urquizu y Columba figuran como ayudantes en GeoVictoria.

**Verificación:** `GET /api/operadores?sucursal=1` devuelve 7 operadores con las competencias esperadas; `integrity_check` ok; checkpoint WAL ejecutado (el cambio ya está en el archivo `.db` del host). No requiere despliegue; vale desde la próxima generación o «Reprogramar».

**Rollback:** restaurar el respaldo, o `UPDATE operadores_matriz SET "Robomaster 60"=0 WHERE Operador='eurquizu'` y `DELETE FROM operadores_matriz WHERE sucursal_id=1 AND Operador IN ('jmilla','ltraslavina')` (vía `docker exec` en el backend en ejecución).

═══════════════════════════════════════════════
2026-11-04 — SPP Programación: popovers de operadores (tramos y lápiz) no se veían — commit 53317d8
═══════════════════════════════════════════════
**Quién:** Mi TI (diagnóstico, implementación, commit, push y despliegue de frontend); Montu (reportó y autorizó).

**Síntoma:** en la lista de máquinas, al hacer clic en «N operadores» (p. ej. PRIMA 3D «4 operadores») no se desplegaba el listado de operadores por tramo.

**Causa probable (no reproducida en pantalla):** la celda de cada máquina usa `relative z-10`, que crea un contexto de apilamiento; el popover `fixed z-[9999]` quedaba atrapado y las celdas de las filas siguientes (mismo z-10, posteriores en el DOM) lo tapaban. Afectaba también al popover del lápiz.

**Qué se hizo:** `frontend/src/components/domain/GestorProgramacion.tsx`: ambos popovers se dibujan con `createPortal(..., document.body)` (+7/−4 líneas, sin cambios de lógica). tsc limpio; eslint igual que la base (44).

**Despliegue:** 04-11 ≈08:50, solo `optifierro-frontend` (build --no-cache + up -d); backend no se tocó. El cambio sin revisar de CCa en `motor_v2.py` se apartó con `git stash` durante el build y se restauró.

**Verificación:** pendiente de confirmación visual por Montu (recarga forzada). Si no se abre, capturar consola del navegador.

**Rollback:** `git revert 53317d8` + `docker compose build --no-cache frontend && docker compose up -d frontend`.

═══════════════════════════════════════════════
2026-11-04 — SPP Programación: descarga de la Gantt en Excel y PDF — commit 715b3b5
═══════════════════════════════════════════════
**Quién:** Mi TI (diseño, implementación, pruebas, commit, push y despliegue; sin CCa, por instrucción de Montu); Montu (pidió la función, revisó y autorizó commit, push y despliegue).

**Contexto:** reuniones del 04-11 con los jefes de planta de Calama y Coronel: necesitaban un descargable de la programación del turno con máquina, operador, «cajita», duración estimada y peso (t).

**Qué se hizo:**
1. `backend/exportar_programacion.py` (nuevo): genera XLSX (openpyxl; hojas Programación, Resumen por máquina con operadores en orden A→B→A y t/h implícito, Resumen por operador, Notas) y PDF (fpdf2, A4 apaisado, encabezado por máquina con totales, página de resumen). Texto forzado como texto en Excel (anti inyección de fórmulas). Tope 5000 filas.
2. `backend/routers/exportacion.py` (nuevo): `POST /api/programacion/exportar` (formato xlsx|pdf; 400 sin filas, 413 sobre el tope, 503 si falta la librería). `main.py` registra el router.
3. `backend/requirements.txt`: `fpdf2==2.9.0`.
4. Frontend: `utils/exportarProgramacion.ts` (arma las filas tal como se ven en la Gantt) y botón «Descargar» (menú Excel/PDF) en `GestorProgramacion.tsx`.
5. Nombre de la columna: «Viaje (cajita)» (en el SPP una cajita es un viaje con etiquetas agrupadas).
6. Pruebas: `backend/test_exportar_programacion.py` (20) y `frontend/tests/exportar_programacion.test.mjs` (8).

**Verificación:** 20/20 backend y 8/8 frontend; tsc y eslint sin errores nuevos. Post-despliegue: fpdf2 2.9.0 en el contenedor; POST al endpoint desde el contenedor devuelve 200 para xlsx (cabecera PK) y pdf (%PDF) con `Content-Disposition` correcto. Pendiente: prueba visual con el botón en el navegador.

**Despliegue:** 04-11 ≈08:03, solo `optifierro-backend` y `optifierro-frontend` (build --no-cache + up -d). El cambio sin revisar de CCa en `motor_v2.py` (despacho directo FP-LC) se apartó con `git stash` durante el build y se restauró después: NO está desplegado (sigue pendiente de revisión y commit).

**Rollback:** `git revert 715b3b5` + `docker compose build --no-cache && docker compose up -d`. Sin datos que revertir.

═══════════════════════════════════════════════
2026-11-04 — Adelanto automático: ventana de 5 a 12 días corridos
═══════════════════════════════════════════════
**Quién:** CCa (implementación), por instrucción de Mi TI/Montu; Mi TI (verificación independiente, commit b83b803, push y despliegue); Montu (decidió y autorizó).

**Contexto:** el 03-11 el adelanto llegaba hasta el 08-11 (`dias_max=5`); las 532 etiquetas (15,5 t) con ruta que parte en FORMULA 12 estaban fechadas el 09-11 (+6) y quedaban fuera. Decisión de Montu: 12 días para abarcar todo lo del Cuadro de Programación.

**Qué se hizo:**
1. `backend/motor_v2.py::completar_con_adelanto`: default `dias_max` 5 → 12 y docstring. El orden fecha+1, fecha+2, … no cambia (lo más cercano se adelanta primero). `main.py` y `routers/programacion.py` no pasan `dias_max`: sin cambios.
2. `backend/test_adelanto_dias.py`: 4 pruebas herméticas (AST).
3. Efecto: más candidatas por turno (Cerrillos: de 1330 a 2128 etiquetas pendientes dentro de la ventana, medido el 04-11) y más lecturas por generación (12 en vez de 5 llamadas a `_obtener_pids_pendientes_optisteel` por planta; medido ≈0,03–0,05 s en total por planta).
4. Sin otros lugares con «5 días» en el código; documentación a actualizar: ver nota de entrega (INFORME_CCa44/45).

**Verificación:** 72 pruebas OK antes del despliegue (con el default en 5 la prueba nueva falla) y 62 OK en el contenedor nuevo; medición de rendimiento ≈0,03–0,05 s por planta para las 12 fechas. Despliegue 04-11 00:28:52 (junto con 3dc2816). **Pendiente de validar en vivo:** tras la primera generación con holgura, línea `[adelanto] … +N tareas` con etiquetas de fecha_despacho > +5 días (ribete negro punteado). Nota: la función filtra y devuelve menos etiquetas que el conteo crudo (p. ej. 11-09: 837 de 941), así que el efecto real será algo menor que las cifras de contexto..

**Rollback:** `git revert <commit>` + `docker compose build --no-cache && docker compose up -d`. Sin datos que revertir (los planes generados se pueden regenerar con «Generar»).

═══════════════════════════════════════════════
2026-11-03 — Turno noche: segunda generación definitiva a las 20:55 con los operadores ya presentes
═══════════════════════════════════════════════
**Quién:** CCa (implementación), por instrucción de Mi TI/Montu; Mi TI (verificación independiente, commit 3dc2816, push y despliegue); Montu (decidió y autorizó).

**Contexto:** el turno noche de Cerrillos quedó con 1 operador y 2 máquinas (03-11) y con `lmillan` solo (28-10). RCA de Mi TI: el Motor generaba la noche a las 20:10 y los operadores marcan entrada entre 20:07 y 20:37; nada regeneraba después. Decisión de Montu: mantener la corrida de las 20:10 (preliminar) y agregar una definitiva.

**Qué se hizo:**
1. `backend/main.py`: dos jobs nuevos (L-V, America/Santiago, `replace_existing=True`): `scraper_geo_noche_tardio` (`_ejecutar_scraper_geovictoria`, 20:53) y `job_noche_tardio` (`_job_noche`, 20:55). Los jobs de las 20:08/20:10 no cambian.
2. `backend/test_jobs_noche_tardio.py`: 10 pruebas herméticas (lectura AST de `main.py`).
3. Efecto funcional: a las 20:55 se SOBRESCRIBE el plan guardado de la noche de las 3 plantas (upsert); `historial_asignaciones` se borra y reinserta (idempotente); `log_planificacion_auto` suma una segunda fila 'ok' por planta (la pantalla de Administración lee la última por planta/turno). Calama/Coronel (sin turno noche activo) vuelven a guardar `[]`. Ediciones manuales del plan noche hechas entre 20:10 y 20:55 se pierden en esa regeneración (el guard solo evita reemplazar un plan con tareas por uno vacío).

**Márgenes medidos hoy (UTC-3, `docker logs -t`):** `importar_optisteel` 20:45:00→20:45:11 (11 s; margen 9 min 49 s hasta 20:55); scraper GeoVictoria 20:08:00→20:08:47 (47 s; 20:53→20:53:47, 73 s antes de la generación); `job_noche` 20:10:00→20:10:02 (≈2 s, 3 plantas); `tardios_noche` 21:21 queda 26 min después; cluster :00 (etapas/averías/sync horario) 5 min después del inicio. El `geovictoria_scheduler` también dispara el scraper a :06 y :36 (sin choque).

**Verificación:** diff revisado de forma independiente (idéntico al de CCa); 69 pruebas OK antes del despliegue y 62 OK en el contenedor nuevo. Despliegue 04-11 00:28:52 (junto con b83b803) con `docker compose build --no-cache && up -d` (solo backend y frontend); sin errores de arranque; el cierre ordenado checkpointeó el WAL (mtime de la `.db` 00:28:52). La línea de arranque «Scheduler — 08:08/20:08 …» (main.py ~851) no menciona los jobs nuevos: es solo texto de log. **Pendiente de validar en vivo:** el miércoles 04-11 a las 20:53 debe verse el scraper en `geovictoria_api` y a las 20:55 «Geovictoria: N/14 operadores presentes en sucursal 10» con N mayor que a las 20:10 (guardado_en ≈ 23:55 UTC)..

**Rollback:** `git revert <commit>` + `docker compose build --no-cache && docker compose up -d`. Sin datos que revertir (el plan de las 20:10 queda sobrescrito; se puede regenerar con «Generar»).

═══════════════════════════════════════════════
2026-11-03 (noche) — SPP Programación: operador por tramos en la fila de la máquina y en el detalle de la cajita — commit efb02db
═══════════════════════════════════════════════
**Quién:** Mi TI (análisis, verificación, commit/push, despliegue); CCa (implementación y pruebas); Montu (definió el comportamiento, revisó y autorizó commit, push y despliegue).

1. **Consulta de Montu.** ¿El nombre bajo cada máquina lo asigna el Motor o es un campo manual? Respuesta: prioridad 1) asignación manual de jornada (`jornada_asignacion_manual`, popover «Asignar personal»), 2) operadores de las tareas que asignó el Motor, 3) habitual del Maestro solo si la máquina no tiene tareas. Hoy no había asignaciones manuales en ninguna planta: lo mostrado lo asigna el Motor.
2. **Causa raíz del error visual.** `DroppableMachine` aplicaba `nombreCorto()` al texto unido con « / » de los operadores de la máquina, produciendo nombres inexistentes («Jorge Millan», «Roberto Rogers», «Carlos Millan», «Bastian Ramirez»). El Motor rota varios operadores por máquina y turno (Cerrillos PRIMA 3D 4, EURA 16 y FORMULA 12 3; Coronel casi todas; Calama Carro de Corte y Cortadora Manual). El tooltip mostraba además el habitual de la máquina y no el operador de la tarea.
3. **Cambio (commit efb02db, rama cajita-viaje-deploy; solo frontend).** (a) `frontend/src/utils/secuenciaOperadores.ts` (nuevo): ordena por fecha/hora completa, fusiona tareas consecutivas del mismo operador en tramos y cuenta personas distintas; `rangoHHMM()` toma HH:MM del texto ISO sin zona horaria. (b) `GestorProgramacion.tsx`, fila de máquina: 1 operador => su nombre; 2+ personas => botón «N operadores» con popover por tramos («N operadores · M tramos», p. ej. A, B, A = 3 tramos, cada tramo con nombre y rango HH:MM–HH:MM); la asignación manual conserva prioridad. (c) Modal de la cajita: franja «Operador: …» bajo el header («Sin asignar» si no hay; por parte si hay reparto). (d) Tooltip: usa el operador de la tarea. (e) `frontend/tests/secuencia_operadores.test.mjs` (12 casos). Aplica a las tres plantas (mismo componente).
4. **Verificación.** Diff revisado de forma independiente (idéntico al de CCa); test 12/12 (Node 24 en TO); `tsc --noEmit` sin errores; eslint sin errores nuevos; referencia con datos reales del 03-11 (turno día) generada en la sesión. Despliegue 19:49 con `docker compose build --no-cache && up -d` (solo backend y frontend); 48 pruebas de backend OK en el contenedor nuevo; sin errores de arranque; el bundle del frontend contiene la cadena nueva.
5. **Por validar en pantalla (Montu).** Programación de cada planta, turno día: Cerrillos PRIMA 3D («4 operadores», 6 tramos), EURA 16 («3», 5), FORMULA 12 («3», 5), EURA 20_3 («2», 4); Calama Carro de Corte («2», 3 tramos: Quispe 08:15–09:37, Ramirez 09:37–10:03, Quispe 10:03–17:35); Coronel ESTRIBADORA TJK 1 («4», 20 tramos).
6. **Límites conocidos.** En Coronel la rotación es muy fragmentada (hasta 20 tramos, varios de 0 a 5 minutos): se respetó la regla A, B, A = 3 tramos y no se agrupan tramos cortos. No hay prueba visual en navegador previa al despliegue.
7. **Rollback.** `git revert efb02db` y reconstruir (`docker compose build --no-cache && up -d`), o restaurar `GestorProgramacion.tsx` desde `GestorProgramacion.tsx.bak_pre_uiops_20261103` y borrar los dos archivos nuevos.

═══════════════════════════════════════════════
2026-11-03 (tarde) — SPP Cerrillos: Operador Puente Grúa deja de ser operador; Rogers duplicado; Lescano ayudante — commit ca97641
═══════════════════════════════════════════════
**Quién:** Mi TI (RCA, verificación, commit/push, despliegue y migración de datos); CCa (implementación y pruebas); Montu (decidió cada punto, revisó el diff y autorizó commit, push, migración y despliegue).

1. **Síntoma.** El Gestor de Operadores de Cerrillos mostraba 3 operadores «sin competencias» (Caris, Llacas, Rogers).
2. **Causa raíz.** (a) `cargos.es_operador()` aceptaba todo cargo con «operador»: «Operador Puente Grúa» (Caris, Llacas) se trataba como operador de máquina en el Gestor y en presentes/capacidad (`programacion.py:2561` y `:2691`, `jornada.py:105`, `operadores.py:104`). (b) Carlos Rogers (Operador Junior) tenía 2 filas en `operadores_matriz`: `ctrujillo` (id 18, 9 competencias, usuario legado) y `crogers` (id 69, 0 competencias); el Motor deriva el username desde el nombre de GeoVictoria (`crogers`), así que Rogers presente quedaba sin máquinas (el plan del día de las 11:10 usó 5 operadores y lo dejó fuera). (c) Lescano (Ayte del Operador) conservaba 2 competencias y figuraba como habitual de «Dobladora Tecmor S40 1».
3. **Fix código (commit ca97641, rama cajita-viaje-deploy).** `es_operador()` devuelve False si el cargo contiene «grua»; `test_cargos_grua.py`; script de migración y su test (6 casos).
4. **Datos (base real, con respaldo previo `backend/optifierro_v2_BACKUP_20261103_pre_ops.db`).** Baja de `mcaris` y `rllacas`; `ctrujillo` (con sus 9 competencias) renombrado a `crogers`/turno `dia` y borrada la fila vacía `crogers`; `mlescano` con 0 competencias (fila conservada: «Sincronizar» re-inserta al personal de GeoVictoria); `Operador_Habitual` de «Dobladora Tecmor S40 1» puesto en NULL (Lescano). `operadores_matriz` 63→60 filas. Las alertas históricas (`alertas_operador`) no se tocaron.
5. **Verificación.** 74 pruebas OK antes del despliegue y 48 OK en el contenedor nuevo. Ensayo del script contra la base real en solo lectura coincidió con el plan. Tras la migración y el reinicio: re-ensayo = 0 acciones pendientes; `GET /api/operadores?sucursal=10` devuelve 15 filas, ninguna sin competencias, Rogers una sola vez con 9 competencias, sin Caris, Llacas ni Lescano (los 15 de la lista de GeoVictoria de Montu).
6. **Incidente y lección (WAL).** La `.db` está montada como archivo único (`backend/optifierro_v2.db` → `/app/optifierro_v2.db`) y usa `journal_mode=wal`, con `-wal`/`-shm` dentro del contenedor. El primer intento de migración con `docker compose run` (contenedor temporal) NO persistió. Se reaplicó con `docker exec` dentro del backend en ejecución y se reinició con `docker restart optifierro-backend` para recargar la matriz de operadores (el Motor la lee al arrancar) y checkpointear el WAL al archivo del host. **Regla para migraciones de datos futuras:** respaldo → `docker exec` en el backend en ejecución → reinicio ordenado; nunca contenedores temporales sobre esta base. Los despliegues previos (`up -d` con cierre ordenado) no perdieron datos: el `mtime` de la `.db` coincide con el momento de cada parada.
7. **A vigilar.** Si «Sincronizar» reinserta a Caris, Llacas o Lescano como filas con 0 competencias, no aparecen en el Gestor ni cuentan como operadores (cargo Puente Grúa / ayudante). Reprogramar Cerrillos una vez, con FORMULA 12, Rogers y la capacidad corregida, y comparar con el plan de las 11:10.
8. **Rollback.** Código: `git revert ca97641` y reconstruir. Datos: detener el backend, restaurar `backend/optifierro_v2_BACKUP_20261103_pre_ops.db` sobre `backend/optifierro_v2.db` y levantar de nuevo (perdería lo escrito en la base después de las 15:47).

═══════════════════════════════════════════════
2026-11-03 (tarde) — SPP: FORMULA 12 (Cerrillos) activada en el Motor y desplegada en TO — commit ced97c8
═══════════════════════════════════════════════
**Quién:** Mi TI (RCA, verificación, commit/push, despliegue); CCa (implementación y pruebas); Montu (confirmó con el Jefe de Planta de Cerrillos, revisó y autorizó commit, push y despliegue).

1. **Síntoma.** El Jefe de Planta de Cerrillos reportó que la máquina FORMULA 12 no recibe trabajos.
2. **Causa raíz.** `MAQUINAS_ACTIVAS["Cerrillos"]` (`motor_v2.py`) no incluía FORMULA 12 (maquina_id 24, MAQ_NRO 14 de Cubigest). `programar_turno` y el adelanto sustituyen los pasos de ruta por máquinas no activas: 0 asignaciones suyas en `historial_asignaciones` desde 2026-05-13. La máquina ya estaba lista en los datos (maquinas_info, 10 operadores autorizados, diámetros 8/10/12, 31 combinaciones de tiempos históricos). Al 03-11 había 515 etiquetas pendientes con ruta que parte en el paso 14 (13.146 kg: Ø8 416 / 11.573 kg; Ø10 99 / 1.573 kg); unas 495 quedan en FORMULA 12 y 20 son despacho directo (FP-LC).
3. **Fix (commit ced97c8, rama cajita-viaje-deploy).** `"FORMULA 12"` agregada a `MAQUINAS_ACTIVAS["Cerrillos"]` en `backend/motor_v2.py`; `(4,14):24` agregado a `_CUB_MAQ_MAP` en `backend/main.py`; `backend/test_f12_activa.py` (10 pruebas, sin BD ni red).
4. **Verificación y despliegue.** Diff revisado de forma independiente; 93 pruebas OK (10 nuevas + regresión f8, cajita_viaje, cuadro_resumen, f4, b16, fecha_turno) antes del despliegue y 35 OK dentro del contenedor nuevo. Despliegue 15:19 con `docker compose build --no-cache && up -d` (solo backend y frontend). Sin errores en el arranque.
5. **Pendiente de validar.** Al reprogramar Cerrillos, FORMULA 12 debe recibir tareas de ruta 14 (Ø8/10) sin dejar otras máquinas vacías. Plan guardado de hoy antes del cambio (turno día, 11:10): 378 tareas en 7 máquinas, sin FORMULA 12.
6. **A vigilar.** FORMULA 12 también es ahora candidata de sustitución y del reparto en paralelo para otras rutas con máquinas no activas; consume uno de los 10 operadores autorizados. Revisar la carga de operadores en Cerrillos tras el primer turno.
7. **Rollback.** `git revert ced97c8` y reconstruir (`docker compose build --no-cache && up -d`), o restaurar `backend/motor_v2.py` y `backend/main.py` desde `*.bak_pre_f12_20261103` y borrar `backend/test_f12_activa.py`.

═══════════════════════════════════════════════
2026-11-02 (tarde) — SPP: fix de la fecha del turno noche («Carga 0.0 Ton») desplegado en TO — commit e334d68
═══════════════════════════════════════════════
**Quién:** Mi TI (RCA, verificación, commit/push, despliegue); CCa (implementación); Montu (revisó el diff y autorizó commit, push y despliegue).

1. **Síntoma.** Correo de Gustavo Godoy del 02-11 (captura del 28-10 a las 22:10): turno noche de Cerrillos sin carga (0.0 Ton), sin poder sincronizar ni reprogramar.
2. **Causa raíz.** El frontend calculaba la fecha con `new Date().toISOString()` (UTC). Entre 21:00 y 23:59 hora Chile la fecha UTC ya es la de mañana: `GET /api/programacion` filtra por fecha exacta y el plan de la noche está guardado bajo la fecha local de inicio del turno (noche 2026-10-28 con 85 tareas), así que la respuesta salía vacía; `POST /generar` con esa fecha futura generaba una noche para el día siguiente, sin operadores presentes (0 piezas). Evidencia: log 2026-10-29T01:08Z con `fecha=2026-10-29`. Entre 00:00 y el fin de turno la noche también pertenece al día anterior.
3. **Fix (commit e334d68, rama cajita-viaje-deploy).** `backend/fecha_turno.py` (zoneinfo America/Santiago), corrección conservadora en `GET /api/programacion` y `POST /generar` (solo la firma del bug: turno noche, fecha = fecha UTC actual y posterior a la local), `frontend/src/utils/fechaTurno.ts`, `GestorProgramacion.tsx` (fecha por defecto según turno, recalculada al cambiar de turno) y `GestorMatPrima.tsx`. 25 pruebas nuevas.
4. **Verificación y despliegue.** Diff revisado de forma independiente, 25/25 pruebas (también dentro del contenedor nuevo) y `tsc` sin errores. Despliegue ~19:04 con `docker compose build --no-cache && up -d` (solo backend y frontend). Sin errores en el arranque; el backend ya atendía solicitudes con la fecha correcta. El cambio de `started_at` hace que `VersionWatcher` recargue los navegadores abiertos. Graphify regenerado y marcado en `e334d68`.
5. **Pendiente de validar (esta noche, después de las 21:05).** La fecha del selector debe ser la de hoy, la carga debe coincidir con el plan guardado y no debe aparecer `[fecha_turno] ... corregida` en los logs (si aparece, hay un navegador con caché vieja).
6. **Sincronización (causa externa).** `CuadroProgramacionPr.aspx` de Cerrillos respondió 500 desde el 28-10 ~16:00 hasta el 29-10 (45 fallos), sin fallos del 30-10 al 01-11 y uno el 02-11 a las 11:30. Importación OptiSteel de Calama falla de forma persistente (`DescargarOptistel.aspx`, rango 30-10 al 12-11). Cerrillos devuelve exactamente 3000 filas (posible truncamiento). A escalar con TI de TO. Bloque B (error de sync persistente con hora del último éxito y reintento con backoff) quedó solo como propuesta, sin implementar.
7. **Límites conocidos.** Fin de noche fijo en 05:45 en el frontend (los viernes el turno termina 04:45); al alternar Día↔Noche se pierde una fecha de historial elegida a mano; la ruta `obtener_programacion` no tiene prueba de extremo a extremo con datos reales; entre 00:00 y el fin de turno la corrección depende solo del frontend. Adelanto automático con 0 piezas en las corridas revisadas del 26 al 30-10: hilo de RCA aparte.
8. **Versión.** Pendiente de decisión. El repo de entrega `RodMontu/SPP` (v3.1.0, commit a89cd41) no incluye este fix ni los commits posteriores a la entrega (8c4ea0c, afe9220, 3e037e8, 4ec0fe3), que ya corrían en TO.
9. **Rollback.** `git revert e334d68` y reconstruir (`docker compose build --no-cache && up -d`), o restaurar los `*.bak_pre_fecha_noche_20261102`.

═══════════════════════════════════════════════
2026-10-23 (noche) — Reportes Automáticos SIGAD 0.2.0: reporte Tracking portado y validado contra producción
═══════════════════════════════════════════════
**Quién:** Mi TI; Montu (eligió la opción A: portar Tracking antes de entregar a la Agencia).

1. **Qué se portó.** `reportes_sigad/tracking.py` (620 líneas) más los 5 scrapers de naviera, `aduana_manifiesto` y `normalizar_fecha`, extraídos de `/srv/eta-tracking/app.py` con un análisis sintáctico (AST), no copiados a mano. Los puntos de contacto con el servidor web, la base de datos de trabajos y el correo se parchearon: las fallas ahora se propagan como excepciones y el ejecutor decide reintentos y avisos.
2. **Un solo login por horario.** `ejecutar todos` corre ParaFM, Tracking y Operaciones en ese orden; Tracking reutiliza la base que descargó ParaFM (de 3 logins a 2 por horario). Si ParaFM falló, Tracking falla de inmediato y avisa, sin volver a entrar a SIGAD. Integrado en CLI, panel (destinatarios y botón), asistente de instalación (campo de destinatarios de Tracking) y construcción (Chromium incluido y comprobado en la prueba de humo). Comando nuevo `tracking-ejemplo` para probar el flujo en Windows sin SIGAD.
3. **Validación.** (a) Las 12 funciones de negocio son textualmente idénticas a las de producción. (b) El código de producción y el portado, ejecutados sobre la misma base (parafm del 21-10), arrojan la misma cascada: 3.173 filas a 2.833, 367 pendientes, 299 marítimos, 230 a Aduana y 69 a scrapers, 36 rescatados por nave. (c) Ejecución real con scrapers y Aduana (20 minutos): salida con las mismas 16 columnas, los mismos 299 despachos y el mismo orden que la salida real de producción del 21-10; columnas fijas entre 98 % y 100 % de coincidencia; ETA ACTUALIZADA 90 %, con diferencias atribuibles a datos vivos (el manifiesto de Aduana trae dos días más de información: 205 ETA encontradas contra 188). (d) 65 pruebas automáticas aprobadas, con datos sintéticos que ejercitan ambos caminos de la cascada.
4. **Limpieza.** Los archivos temporales con datos reales de la Agencia (copias para validar) y los contenedores de prueba se eliminaron. Producción no se tocó.
5. **Pendiente antes de entregar.** Reconstruir el instalador 0.2.0 en la VM (ahora incluye Chromium: más pesado) y verificar en Windows con `tracking-ejemplo`; probar con un usuario real de SIGAD en ventana supervisada; ajuste opcional del filtro de Cartera SAC; resumen diario; guía para Gastón; usuario exclusivo de SIGAD para el robot; y el corte con rollback desde serverX.

═══════════════════════════════════════════════
2026-10-23 (noche) — Reportes Automáticos SIGAD (Windows 11): versión 0.1.0 verificada en la VM, defectos hallados y corregidos
═══════════════════════════════════════════════
**Quién:** Mi TI; Montu (ejecutó las pruebas en la VM Windows 11 Pro de serverX y reportó cada resultado).

1. **Verificado en Windows 11.** Construcción completa (Python 3.12.8, dependencias, programa y Firefox); 58 pruebas automáticas aprobadas en Windows, incluida la exclusión mutua del candado con `msvcrt`; almacén de claves real (`WinVaultKeyring`) y Firefox con la prueba de humo; compilación del instalador con Inno Setup (143,7 MB); asistente en español; 5 tareas programadas bien armadas con `schtasks`; panel (estado, destinatarios, cuentas, herramientas); `config.json` sin claves; correo real por Gmail con contraseña de aplicación guardada en Windows (probar conexión y correo de prueba OK); fallo real de punta a punta (Firefox hasta la página de login de SIGAD, aviso de falla por correo sin palabras reservadas y semáforo en rojo); desinstalación con «Sí» sin restos (carpetas, tareas, credenciales ni procesos).
2. **Defectos hallados por las pruebas y corregidos.** `secretos.py` omitido del zip por un filtro mío demasiado amplio; una prueba que creaba tareas reales en el equipo (ahora simula `schtasks`); descarga de Inno Setup desde una URL de redirección (ahora winget y descarga validada); el panel no arrancaba bajo `pythonw` porque `uvicorn` falla con `sys.stdout` en `None` (reproducido y corregido, con prueba); el mensaje de correo atribuía a falta de internet un cierre de conexión de Google al autenticar; el desinstalador no cerraba el panel ni recordaba la respuesta del usuario entre sus dos fases (rediseñado en un solo paso, y limpia el Administrador de credenciales); cada acceso directo abría un panel nuevo (ahora de instancia única).
3. **Proceso.** `empaquetar.py` verifica el contenido del zip; las pruebas corren antes de empaquetar y la cadena se detiene si falla alguna. Un zip con pruebas fallando se publicó por error durante unos minutos y se corrigió.
4. **Google Workspace.** La verificación en dos pasos puede estar inhabilitada por el administrador: en la consola hay dos ajustes distintos (permitir a los usuarios activarla, e implementación obligatoria) y elegir la segunda sin tener activa la propia falla. La ayuda del panel ya trae los pasos exactos.
5. **Pendiente para reemplazar a serverX.** Reporte Tracking (el trozo más grande: vive en `app.py` junto a ~700 líneas de ayudantes), un solo login por horario, ajuste opcional del filtro de Cartera SAC, resumen diario, reintento rápido con registro de evidencia, y guía para Gastón. Prueba con el flujo «No» a borrar la configuración y con un usuario real de SIGAD en ventana supervisada.
6. **Producción (serverX).** Sin cambios por este trabajo. SIGAD sigue degradado (el menú carga en ~8 % de los logins desde el 22-10).

═══════════════════════════════════════════════
2026-10-23 (tarde) — Reportes Automáticos SIGAD (Windows): versión mínima 0.1.0 lista para la prueba en la VM
═══════════════════════════════════════════════
**Quién:** Mi TI; Montu (pidió la versión mínima para probar, con entrega a Gastón lo antes posible).

1. **Qué incluye (`/home/x/MontuMS/reportes-sigad-win/`).** Extractores de ParaFM y Operaciones portados desde una copia (parches mínimos: sin dotenv, candado portable, rutas en la carpeta del usuario; el original de producción no se tocó); ejecutor con reintentos, envío según el contrato y registro de estado; avisos de falla con guardia contra las palabras de Cartera SAC; comandos `run`, `configurar`, `programar`, `probar-correo`, `panel`, `olvidar` y `autodiagnostico`; panel local (estado con semáforo, destinatarios, cuentas, herramientas y paquete de soporte sin claves); `windows/build_windows.ps1`, `windows/instalador.iss` (asistente en español con páginas de correo, SIGAD y destinatarios) y `windows/humo.py`.
2. **Pruebas.** 50 pruebas automáticas aprobadas en un contenedor efímero (configuración, secretos, candado entre procesos, correo contra SMTP simulado, ejecución de punta a punta con asunto idéntico a producción, aviso sin palabras reservadas, panel con token y sin filtrar claves, semáforo y comandos).
3. **Sin verificar (requiere la VM).** La construcción en Windows (Python, dependencias y navegador), la rama `msvcrt` del candado, el almacén de credenciales de Windows, la compilación de Inno Setup, las tareas programadas con `schtasks` y la experiencia del asistente. El script de construcción ejecuta las pruebas y una prueba de humo en Windows antes de compilar.
4. **Publicación para la VM.** `entrega/reportes-sigad-win.zip` (53 KB, sin secretos; revisado) servido de forma temporal con `python3 -m http.server 8099` atado a 192.168.1.111 y con raíz solo en `entrega/`. Detener: `pkill -f "http.server 8099"`. Guía: `entrega/LEEME_PRUEBA_VM.txt`.
5. **Política de reintentos de la versión 0.** 8 intentos por reporte con 60 s de espera, frente a 5 con 10 min de serverX; no incluye todavía registro de evidencia ni un solo login por horario.
6. **Pendiente.** Reporte Tracking, resumen diario, ajuste opcional del filtro de Cartera SAC, un login por horario, evidencia de fallas y guía para Gastón. Producción (serverX) sin cambios por este trabajo.

═══════════════════════════════════════════════
2026-10-23 (tarde) — eta-tracking: SIGAD pasa al usuario de Gastón (gpk) y se detiene una corrida redundante
═══════════════════════════════════════════════
**Quién:** Mi TI (diagnóstico, pruebas y documentación); Montu (ejecutó el cambio en serverX con los comandos entregados).

1. **Cambio aplicado (15:08 a 15:09).** `SIGAD_USER` y `SIGAD_PASS` en `/srv/eta-tracking/.env` se reemplazaron por los de Gastón (`gpk`), copiados desde la bóveda `/home/x/.vault/sigad-gaston/sigad.env` sin imprimir la clave (mismo inodo, modo 600). Luego `docker restart eta-tracking`, que cortó los bucles de reintento que llevaban horas con `A.Rivera`, y arranque inmediato de los 3 servicios. Sin cambios de código.
2. **Evidencia previa.** Prueba aislada con `test_usuario_sigad.py` (carpeta temporal, sin correos): ParaFM OK en 285 s con 3.279 filas y 95 columnas (el ParaFM de `A.Rivera` de las 06:17 tenía 3.240 filas y 95 columnas). Operaciones inconcluso: falló 4 de 4 intentos por frames que no cargan; con `A.Rivera` en producción falló 0 de 10 intentos hoy (06:05, 11:05, 13:05 y 15:06), por lo que es la plataforma y no el usuario.
3. **Resultado inmediato.** ParaFM salió a las 15:09:33 con `gpk` al primer intento. Una segunda corrida de ParaFM, redundante (efecto del reinicio y del arranque manual), se detuvo a mano con `kill` del pid 41 para evitar un correo duplicado y liberar el candado de SIGAD. El proceso del contenedor reiniciado muestra `init=true` y 0 zombis.
4. **Respaldos y rollback.** `/home/x/backups/eta-tracking-20261022/env.bak_pre_gaston` (contiene la clave anterior; eliminar con `shred -u` cuando el sistema esté estable). Rollback: `cp -p /home/x/backups/eta-tracking-20261022/env.bak_pre_gaston /srv/eta-tracking/.env && docker restart eta-tracking`.
5. **Riesgo transitorio.** SIGAD permite una sola sesión por usuario: si Gastón entra a SIGAD con `gpk` durante una corrida (06:05, 11:05, 13:05, 15:05, 17:05 y sus reintentos), uno de los dos queda fuera. Se solicitó a Gastón un usuario exclusivo para el robot. El usuario `A.Rivera` sigue activo hasta que Gastón decida desactivarlo.
6. **Pendiente.** Resultado de Operaciones x Estado y Tracking de esta corrida; usuario exclusivo en SIGAD.
7. **Mejora (15:30).** `run_operaciones.py`: `MAX_INTENTOS` 3 → 8 (espera de 2 min sin cambios). Desde el 22-10 el menú de SIGAD carga en ~8 % de los logins (21-oct: ParaFM 77 % y Operaciones 62 %; 22-oct: 7 % y 0 %; 23-oct: 10 % y 0 %), con ambos usuarios y ambos extractores; los dos `_login` son idénticos. Con 3 intentos Operaciones terminaba sin reporte casi siempre (0 de 22 logins). Probabilidad de éxito por horario estimada de ~22 % a ~49 %. Costo: más tiempo reteniendo el candado; es un parche hasta la versión nueva con reintento rápido. Autorizado por Montu. Respaldo en `/home/x/backups/eta-tracking-20261023/run_operaciones.py.20261023_1527`; rollback: copiarlo de vuelta sobre `/srv/eta-tracking/run_operaciones.py`. Rige desde las 17:05, sin reinicio. La bitácora `CAMBIOS_PECAS.md` es de pecas (no escribible por x): el registro para su agente quedó en `docs/pecas/CAMBIOS_MI_TI.md`.

═══════════════════════════════════════════════
2026-10-23 — Reportes Automáticos SIGAD (Windows): Hito A, núcleo portable creado y probado
═══════════════════════════════════════════════
**Quién:** Mi TI; Montu (aprobó la especificación y las decisiones de diseño en dictados del 23-10-2026).

1. **Qué se creó.** Proyecto nuevo en `/home/x/MontuMS/reportes-sigad-win/` (fuera de `/srv/eta-tracking`, sin tocar producción): `paths`, `config` (destinatarios, horarios y remitente validados, escritura atómica), `secretos` (Administrador de credenciales vía keyring; modo archivo solo para pruebas), `sigad_lock` (candado de sesión portable: fcntl en POSIX y msvcrt en Windows), `mailer` (SMTP Gmail con contraseña de aplicación, reintentos y mensajes claros), `estado` (SQLite para el semáforo del panel) y `contrato` (asuntos, cuerpos y rangos de fechas idénticos a serverX).
2. **Pruebas.** 20 pruebas pasan en un contenedor efímero basado en la imagen existente (`docker run --rm`, sin puertos): configuración, secretos y permisos, exclusión mutua del candado entre procesos, correo contra un servidor SMTP de prueba (adjunto xlsx, tipos MIME, CRLF, clave rechazada, sin conexión, login sin enviar) y contrato de salida. Sin verificar todavía: la rama Windows del candado y el almacén de credenciales (se prueban en la VM).
3. **Hallazgo de diseño.** Cartera SAC filtra por remitente y busca ParaFM y Operaciones x Estado en asunto o cuerpo. Avisos de falla y resumen diario salen de la misma cuenta hacia Gastón: se redactan sin esas palabras (`contrato.neutralizar`), con una prueba automática que lo exige.
4. **Producción sin cambios.** `eta-tracking` no se recreó. Registro: ningún archivo de `/srv/eta-tracking` modificado hoy por este trabajo, salvo `test_usuario_sigad.py` y `test_smtp_descargasigad.py`, que son archivos nuevos de prueba.
5. **Rollback.** Es un directorio nuevo: basta eliminarlo. Respaldos de documentación en `/home/x/backups/docs-20261023/`.
6. **Siguiente (Hito B).** Runners de ParaFM, Operaciones y Tracking con reintento rápido y registro de evidencia, un solo login por horario, y el panel local de estado y destinatarios. Pendiente en serverX: cambiar el usuario SIGAD a uno de Gastón.
7. **Ajuste posterior (13:50).** Por indicación de Montu, los avisos de falla van solo a la dirección que indique Gastón; la copia a soporte pasa a ser opcional y viene desactivada. Se agrega una guardia en tiempo de ejecución (`contrato.armar_aviso` y `armar_resumen`) que impide enviar un aviso con las palabras que usa Cartera SAC; se amplían las pruebas.

═══════════════════════════════════════════════
2026-10-22 (noche) — La Biblioteca: 16 filas huérfanas del catálogo migradas a docs/, guard en registrar_cambio y clave de Portainer retirada del inventario
═══════════════════════════════════════════════
**Quién:** Mi TI (diagnóstico, cambios, pruebas y documentación); Montu (autorización explícita: resolver según propuesta y criterio de Mi TI).

1. **Filas huérfanas del catálogo.** `limpiar_huerfanos` borra las filas cuyo `archivo` no exista bajo `MontuMS/`. Había 16 filas registradas con el nombre suelto (LOG_CAMBIOS_2026: 9, INVENTARIO_MAESTRO: 3, pendientes_sistema_planificador: 3, bitacora_accesos_torres_ocaranza: 1), incluidas las entradas del 5 al 9 de octubre, que se habrían perdido en el próximo reindexado. Migradas a `docs/<nombre>` en una transacción dentro de `biblioteca-mcp` (0 conflictos; total de filas 517 antes y después; `integrity_check` del respaldo: ok). Quedan 2 filas huérfanas por diseño, de archivos que no existen en serverX: `docs/incidente_cubigestpruebas_20260914.md` y `docs/mapeo_sucursal_cubigest.md` (decidir si se copian a `docs/` o se descartan).
2. **Guard en `registrar_cambio`.** `mcp_tools/registrar_cambio.py`: si `archivo` no contiene `/`, no existe tal cual en el catálogo y sí existe bajo `docs/`, se normaliza a `docs/<nombre>`; la respuesta ahora incluye el `archivo` usado. Probado sobre una copia del catálogo (3 casos: nombre suelto normalizado, ruta correcta intacta, archivo nuevo respetado) sin dejar filas de prueba en el catálogo real. `biblioteca-mcp` reiniciado: `/healthz` 200 y clientes reconectados.
3. **Documentación.** `COMO_USAR_LA_BIBLIOTECA.md`: nueva subsección Convención del campo `archivo` (obligatoria). `INVENTARIO_MAESTRO.md`, sección 2.3: retirada la contraseña de administración de Portainer que estaba en texto plano; queda una referencia a la bóveda `/home/x/.vault/portainer/`. Ninguna fila del catálogo contenía la clave.
4. **Exposición de la clave.** Aparecía en 36 archivos de texto: 1 documento activo (el inventario), 7 respaldos y 28 volcados de sesiones de Hermes (`~/.hermes/sessions`). Ningún script, `.env` ni `.yml` la usa, así que rotarla no rompe integraciones. Como pasó por logs de agentes, retirarla de los archivos no basta: la rotación en Portainer es una acción de seguridad que ejecuta Montu (queda pendiente).
5. **Respaldos y rollback.** `biblioteca/catalogo.db.bak_20261022_233908`; `/home/x/backups/docs-20261022/` (`registrar_cambio.py.bak`); `/home/x/backups/docs-20261022b/` (COMO_USAR, INVENTARIO y LOG previos; el de INVENTARIO contiene la clave antigua: eliminar con `shred -u` tras rotar). Rollback del guard: `cp -p /home/x/backups/docs-20261022/registrar_cambio.py.bak /home/x/MontuMS/biblioteca/mcp_tools/registrar_cambio.py && docker restart biblioteca-mcp`. Rollback de la migración: restaurar el respaldo del catálogo con `biblioteca-mcp` detenido.
6. **Pendiente.** Rotación de la clave de Portainer (Montu, bloque entregado en el chat); destino de las 2 filas huérfanas restantes.

═══════════════════════════════════════════════
2026-10-22 — eta-tracking: eliminación de procesos zombi (init: true) y limpieza de .env; auditoría del estado de los reportes SIGAD
═══════════════════════════════════════════════
**Quién:** Mi TI (auditoría, cambio, pruebas y documentación); Montu (autorización explícita del arreglo).

1. **Cambio aplicado.** `/srv/eta-tracking/docker-compose.yml`: agregado `init: true` (tini como PID 1) y contenedor `eta-tracking` recreado con `docker compose up -d` (corte de la web `eta.montuschi.cl` por unos segundos, ~23:30 CL, sin corridas en curso). `.env`: eliminadas las variables `SMTP_*` duplicadas (escritura en el mismo inodo, modo 600, hash del contenido efectivo idéntico antes y después). Sin cambios de código.
2. **Causa raíz.** El contenedor acumuló 14.314 procesos zombi de Chromium (tope de pids del contenedor: 38.087). El PID 1 era `uvicorn`, que no reapea huérfanos: cada `docker exec` de los timers dejaba hijos de Chromium que nadie recogía. No era la causa de las fallas de SIGAD del mismo día.
3. **Verificación (evidencia real).** PID 1 = `docker-init`, zombis 0 y ningún navegador huérfano tras: 3 ejecuciones separadas Chromium+Firefox (como los timers), una falla simulada sin `close()` y un proceso muerto sin `close()`. App `HTTP 200`; montajes y `.env` en solo lectura intactos; 14 variables efectivas del `.env` iguales.
4. **Respaldos y rollback.** `/home/x/backups/eta-tracking-20261022/` (`docker-compose.yml.bak`, `env.bak` modo 600; borrar `env.bak` con `shred -u` cuando el sistema esté estable). Rollback: `cp -p /home/x/backups/eta-tracking-20261022/docker-compose.yml.bak /srv/eta-tracking/docker-compose.yml && cd /srv/eta-tracking && docker compose up -d`.
5. **Hallazgos de la auditoría (sin cambios aplicados).** (a) El cambio de remitente a `descargasigad@agenciapizarro.cl` NO está aplicado: `mail_gmail.py` sigue enviando por Gmail API desde `rodrigo@montuschi.cl`; las variables `SMTP_*` ya están cargadas pero sin uso. (b) Desde las 11:05 del 22-10 SIGAD falla de forma sostenida (login OK, el frame `frmMenuLateral` no carga); el 20 y 21 sin errores y a las 06:28 del 22 sin errores; causa no confirmada (hipótesis: sesión simultánea con el usuario `A.Rivera` o lentitud de SIGAD). El candado de sesión SIGAD se libera entre reintentos: descartado como causa. (c) `SIGAD_USER` es el usuario personal de Pecas: se desactivará al dejar ella la Agencia (último día 23-10-2026) y los tres reportes se caerían; se solicitó a Gastón un usuario exclusivo para el robot. (d) La automatización Cartera SAC (PC de Gastón, Windows) consume los correos por remitente y asunto (acepta `rodrigo@montuschi.cl` o `descargasigad@agenciapizarro.cl`): no cambiar remitente, asuntos ni adjuntos. (e) Gastón contratará a Montuschi Consultores SpA por lo desarrollado: se prepara un paquete portable sin Docker (Windows o macOS) con SMTP, usuario SIGAD propio y guía para no técnicos.
6. **Pendiente de este cambio.** Verificar zombis = 0 tras las corridas reales de las 06:05 del 23-10. Respuestas de Pecas (uso manual de SIGAD de 11:00 a 18:00 del 22-10) y de Gastón (equipo Windows/Mac, usuario SIGAD exclusivo, remitente, destinatarios, red).

═══════════════════════════════════════════════
2026-10-09 — PLATAFORMA IA (Dify) operativa con modelos locales; qwen3-vl movido de :11504 a :11506
═══════════════════════════════════════════════
**Quién:** Miaude (diagnóstico, script de aprovisionamiento, cambio de puerto, verificación); Montu (decisión y OK explícito del cambio de puerto). Detalle y pendientes en `docs/PLATAFORMA_IA_MONTUSCHI.md`.

1. **Dify CE 1.17.1 (serverX) queda usable con los modelos locales.** Estaba desplegado pero vacío (0 modelos, 0 apps). Se instaló el plugin `langgenius/openai_api_compatible` 0.0.68, se registraron `carlitos3-6` (http://192.168.1.102:11504/v1) y `carlitos3-8` (:11505/v1) como llama-server OpenAI-compatible (NO por Ollama: Ollama escucha solo en 127.0.0.1:11434), default LLM = carlitos3-6 y se crearon dos apps de chat. Script idempotente: `~/Projects/plataforma_ia_montuschi/provision_dify.py` (Mac Studio). Hallazgo: el marketplace de Dify (Cloudflare) bloquea el User-Agent por defecto de Python (error 1010); el script envía UA de curl.
2. **qwen3-vl movido de :11504 a :11506.** Causa raíz: Model Manager modelaba VL y Carlitos3.6 en el mismo puerto 11504 con `grupo_puerto` (exclusión mutua), por lo que no podían correr a la vez. Cambios: plist `cl.montuschi.llama-server-vl.plist` (`--port 11506`) y `/Users/montu/apps/model-manager/server.py` (VL `puerto` 11506; `grupo_puerto` None en VL y Carlitos3.6); reinicio solo del proceso `cl.montuschi.model-manager` (los llama-server no se interrumpieron). Sin consumidores del VL: LibreChat en :11504 es Carlitos3.6 y Dify tampoco usa el VL.
3. **Verificación (22:4x CL):** `/api/status` de Model Manager muestra VL=11506, sin grupo. Prueba real: VL cargado con Carlitos3.6 y 3.8 ya corriendo → :11504 `carlitos3-6`, :11505 `carlitos3-8`, :11506 `qwen3-vl-30b-a3b`, los tres respondiendo `/v1/models` en simultáneo; luego VL descargado (estado final = el de antes: VL apagado). Chat de ambas apps de Dify probado de punta a punta (respuesta del modelo en ~4 s).
4. **Rollback del puerto:** `cp ~/Library/LaunchAgents/cl.montuschi.llama-server-vl.plist.bak.20261009_224137 ~/Library/LaunchAgents/cl.montuschi.llama-server-vl.plist`; `cp /Users/montu/apps/model-manager/server.py.bak.20261009_224137 /Users/montu/apps/model-manager/server.py`; `launchctl kickstart -k gui/$(id -u)/cl.montuschi.model-manager`.
5. **Pendiente de este cambio:** nada (puertos 11500–11506 ocupados; siguiente libre :11507). Pendientes de la plataforma, en `PLATAFORMA_IA_MONTUSCHI.md` sección Pendientes.

═══════════════════════════════════════════════
2026-10-09 — DEPLOY CCa-43: credenciales web de Cubigest fuera del código (variables de entorno); HEAD f61b08c
═══════════════════════════════════════════════
**Quién:** CCa-43 (código, informe en el repo: `docs/agentes/CCa43_credenciales_scrapers_20261009.md`), Miaude (revisión, `.env`, deploy, push, Graphify). Motivo: preparar la entrega del código fuente del SPP al cliente sin credenciales en texto plano.

1. **Cambio.** `scraper_optisteel.py`, `scraper_cuadroprogramacion.py` y `scraper_cuadre_inet.py` dejan de llevar usuario y clave de Cubigest escritos en el código; los leen con `obtener_credenciales_web()` (nuevo `backend/cubigest_credenciales.py`) desde `CUBIGEST_WEB_USER` y `CUBIGEST_WEB_PASS`, **al llamar y no al importar** (la app arranca aunque falten; el error nombra solo las variables). `backend/.env.example` documenta ambas. Commit `f61b08c` (merge fast-forward a `cajita-viaje-deploy`, rama y worktrees temporales eliminados).
2. **Revisión de Miaude (no se aceptó el autoreporte):** diff correcto; 8 tests relevantes OK (5 nuevos + regresión Coronel); módulos importan sin variables; 0 apariciones de la clave previa en el worktree (el usuario previo solo en un snapshot de `.playwright-mcp`, en el backup de BD de marzo y en el informe de CCa: nada entregable). **Corrección al reporte de CCa:** dijo que solo `test_sync_unificado` fallaba (5 errores); la suite completa da **1 falla + 41 errores en 9 módulos, idénticos y con los mismos nombres en la base `116b3fb`** (154 tests antes, 159 ahora). Causas por tipo: 19 `no such table: maquinas_info` (worktree limpio sin BD), 14 `FileNotFoundError`, 8 `PermissionError` (bloqueo de archivos temporales en Windows). Coherente con un problema del entorno de pruebas, **NO confirmado** corriéndolas con una copia de la BD. Pendiente antes de entregar: clasificar y dejar la suite en verde o documentar cómo correrla.
3. **Deploy (OK explícito de Montu, 14:09–14:10 CL):** imágenes `-rollback:pre_cred_20261009` (backend y frontend); `backend/.env` respaldado **fuera del repo** en `C:/Users/OptiFierro/optifierro_env_backups/.env.bak_pre_cred_20261009`; las dos variables se escribieron desde el servidor leyendo el commit anterior (las 3 copias eran idénticas), sin mostrar valores, entre comillas simples; `docker compose build --no-cache backend` + `up -d --force-recreate backend` (frontend sin cambios). Build `2026-10-09T17:09:36Z`, integridad SQLite ok antes y después, sin errores en logs.
4. **Verificación:** usuario y clave dentro del contenedor **idénticos por hash** a los anteriores; login real de solo lectura contra el portal de Cubigest con las variables nuevas, sin excepción. **Primer ciclo automático (14:30 CL, verificado 14:33):** el sync del Cuadro de Programación y del resumen semanal cargó las 3 plantas (Calama 17:30:06/:25, Cerrillos 17:30:13/:32, Coronel 17:30:19/:38 UTC) usando `scraper_cuadroprogramacion` con las variables nuevas; 0 apariciones de 'Faltan credenciales' o Traceback desde el deploy. **Importación OptiSteel de las 14:45 CL (verificada 14:48): OK** con `scraper_optisteel` y las variables nuevas: Calama 1.849 filas y Cerrillos 4.231 cargadas (17:45:07 y 17:45:16 UTC), 0 'Faltan credenciales' ni Traceback. Único error: Coronel, el bug conocido de Cubigest (`DescargarOptistel.aspx` sin adjunto), sin relación con este deploy. **Deploy CCa-43 verificado de punta a punta (los 3 scrapers).**
5. **Rollback:** `docker tag optifierro-backend-rollback:pre_cred_20261009 optifierro-backend`, restaurar el `.env` desde el respaldo y `docker compose up -d --force-recreate --no-build backend`.
6. **GitHub:** `f61b08c` empujado a `origin/cajita-viaje-deploy` (verificado remoto = local).
7. **Graphify** regenerado a `f61b08c` (reset del espejo a esa rama + `graphify update .`): **1.340 nodos, 2.335 aristas, 96 comunidades**. Respaldo del grafo previo en `~/graphify-backups/graphify-out.bak_pre_cca43_20261009`. Comprobado: 0 nodos de `venv`/`.playwright-mcp`, sin respaldos dentro del workspace. Variación vs. el grafo anterior (1.212): backend +15 (helper y tests); frontend +111 **sin cambio de código frontend entre ambos commits: NO explicado** (el grafo actual sale de un checkout limpio del commit exacto).
8. **Riesgos abiertos:** (a) la clave de Cubigest sigue en el historial git del repo privado `Optifierro-V2` y CCa la mostró una vez en pantalla (puede estar en su transcripción local del Mac) → **rotar**, idealmente con una cuenta de servicio dedicada (trámite del cliente con Cubigest); (b) el usuario sigue siendo la cuenta personal de un colaborador; (c) `backend/venv/` versionado en git y basura de herramientas (ver auditoría de entrega).
9. **Entrega:** repo `RodMontu/SPP` creado (privado, vacío). Versión propuesta **v3.1.0** (último publicado por el cliente: v3.0.2 del 28-09), tag `v3.1.0` (no `v2.0.0`). Publicar en la plataforma del cliente después de este deploy.

═══════════════════════════════════════════════
2026-10-08 — DEPLOY: barrido final de etapas en el rollover (historial gris) + antigüedad de averías manuales; push a GitHub (HEAD 116b3fb)
═══════════════════════════════════════════════
**Quién:** CCa-41 (historial gris, informe `docs/agentes/CCa41_historial_gris_20261008.md`), CCa-42 (averías, informe `docs/agentes/CCa42_averias_antiguedad_20261008.md`), Miaude (revisión, integración, deploy, push).

1. **Historial gris — brecha cerrada (CCa-41).** `_ejecutar_generacion` (rollover automático 08:10/20:10, `backend/main.py`) borraba de `global_eventos` todos los eventos de la sucursal sin una pasada final. Una etapa que Cubigest confirmaba entre el último ciclo de 30 min y el rollover nunca se marcaba en `etapa_congelada`, y esa cajita quedaba sin gris para siempre en el día pasado. Fix: una llamada extra a `_job_verificar_etapas_completadas()` justo antes del borrado (dentro de try/except). Verificación en vivo previa: 0 faltantes contra Cubigest en 3 plantas × hoy y 2-3 días pasados. 4 tests nuevos (`test_historial_gris_rollover.py`). **Limitación conocida:** no cubre confirmaciones que Cubigest registre DESPUÉS del borrado (el evento ya no está en memoria); el muestreo no encontró casos. La verificación de punta a punta ocurrirá en el primer rollover tras este deploy (buscar `[etapa_congelada]` en los logs a las 08:10/20:10).
2. **Antigüedad de averías manuales (CCa-42).** `GestorAverias.tsx`: muestra "hace N días/horas" en las averías manuales activas y marca con ámbar + ícono las que superan `AVERIA_MANUAL_ANTIGUA_DIAS = 7` (valor por defecto a confirmar con Montu). La fecha de inicio ya venía en `GET /api/averias` (`timestamp`), sin cambios de backend. No cierra ni caduca nada. Propuesta no implementada: mismo indicador en la pantalla de Programación.
3. **Diagnóstico scraper Coronel (CCa-40, 07-10):** bug del propio Cubigest, ver entrada 2026-10-08 anterior.

**Deploy:** primer intento (anoche, ~00:00) no llegó a ejecutarse (las herramientas locales de Claude Desktop se colgaron; sin efecto en producción). Ejecutado hoy 06:34–06:36, antes del turno: backup de integridad (`integrity_check` = ok antes y después), `docker compose build --no-cache backend frontend` (29 s), `up -d` (≈20 s de indisponibilidad). `/api/version` nuevo build `2026-10-08T09:34:41Z`; sin errores en logs; planes de las 3 plantas restaurados desde la BD.

**Respaldo en GitHub:** rama `cajita-viaje-deploy` empujada a `origin` (RodMontu/Optifierro-V2), HEAD `116b3fb`, 43 commits sobre `origin/master` (`5072159`), sin force. `origin/master` NO se modificó (el avance rápido es posible; pendiente de decisión de Montu). Revisión previa al push: ningún archivo sensible (db/env/csv/bak) en el diff y ninguna credencial nueva; las líneas `Tx_Pass` de `scraper_optisteel.py`, `scraper_cuadroprogramacion.py` y `scraper_cuadre_inet.py` ya estaban en `origin/master` (idénticas). **Riesgo conocido, sin resolver:** esas credenciales de Cubigest están en texto plano en el repositorio y ya están en GitHub; debe pasarse a una cuenta de servicio con variables de entorno (ver `principles-and-rules`). Además `backend/venv/` está versionado en git (≈ site-packages completo), lo que infla el repo; conviene sacarlo con `git rm -r --cached` y añadirlo al `.gitignore`.

**Corrección sobre Graphify (error mío del 08-10):** el crecimiento del grafo (3.745 → 14.238 nodos) NO era real ni "estable". Cada `cp -R graphify-out graphify-out.bak_*` dejado dentro de `~/graphify-workspace/optifierro` sumaba ~4.000 nodos basura (los `manifest.json` de los respaldos entraban como nodos; 91% del grafo). Mi verificación con `--force` fue inválida: el log decía "outputs left untouched". Corregido: respaldos movidos a `~/graphify-backups/` y reconstruido: **1.212 nodos, 2.147 aristas, 86 comunidades** (grafo real, commit `116b3fb`). Los análisis de impacto previos siguen siendo válidos (los nodos basura no tenían aristas con código). **Regla:** nunca guardar respaldos dentro del workspace de Graphify.

═══════════════════════════════════════════════
2026-10-08 — Clave SQL de Cubigest expirada (renovada) + diagnostico scraper Coronel (bug de Cubigest, no nuestro)
═══════════════════════════════════════════════
**Quién:** Montu (renovación de la clave en Cubigest), Miaude (reinicio/verificación), CCa-40 (diagnóstico del scraper, informe `docs/agentes/CCa40_coronel_scraper_20261008.md`).

**Contexto:** tras una caída de la VPN de Torres Ocaranza (06 al 08-10), al reconectar se detectó que la conexión SQL directa a Cubigest fallaba con error 18487 ("la contraseña de la cuenta expiró"). Montu renovó la clave del lado de Cubigest y la dejó en el `.env`; Miaude reinició el backend y verificó con una consulta real (`SELECT 1`) y con una corrida completa de `ejecutar_importacion()` (Calama y Cerrillos cargaron bien de inmediato). Esto resuelve la sincronización de "universo"/compromisos futuros, que llevaba horas fallando en casi cada ciclo.

**Hallazgo separado, sin relación con la clave:** el scraper de detalle por etiqueta de Coronel (`scraper_optisteel.py` / `importar_optisteel.py`) seguía fallando igual después de renovar la clave. CCa-40 investigó con bisección sistemática de rangos de fecha (sin workarounds a ciegas) y confirmó: es un **bug del propio Cubigest**, específico de Coronel — el servidor no ejecuta la descarga cuando la fecha inicial del rango es desde ayer en adelante, sin importar la fecha final, y el mismo rango funciona sin problema en Calama y Cerrillos. No hay ningún desplazamiento de fecha que evite el bug sin perder el propósito (traer trabajo futuro). Se descartó con evidencia que fuera un problema de nuestro scraper (formulario, VIEWSTATE, valor de sucursal — todo idéntico a las plantas que sí funcionan). Se corrigió un docstring desactualizado y se agregó un test de regresión con un fixture HTML redactado (sin datos reales de clientes/obras). El Cuadro de Programación de Coronel (la pantalla principal) no se ve afectado — solo el detalle usado por Producción por Máquina y el camino de adelanto vía SQL directo.

**Pendiente:** escalar la evidencia (tabla de fechas en el informe de CCa-40) a quien administra Cubigest en Torres Ocaranza, para que revisen el handler de descarga de Coronel.

═══════════════════════════════════════════════
2026-10-06 — FIX URGENTES: colisión jcastillo, avería manual sin cerrar (COIL 14), gris/candado en fallback histórico, VersionWatcher frontend, 7 bajas (commit 47c72c7)
═══════════════════════════════════════════════
**Quién:** CCa-37 (jcastillo + averías, informe `docs/agentes/CCa37_urgentes_20261006.md`), CCa-38/39 (iniciaron, Miaude terminó y commiteó), Miaude (migraciones, merge, deploy).

**Contexto:** QA en vivo de Montu el 06-10 ~08:00, con jornada a carga completa en las 3 plantas (incluido adelanto). Ola previa: Ola 1 (05-10).

1. **Colisión de usuario "jcastillo" (Calama).** Causa raíz: `sincronizar_operadores_desde_gv` (`routers/admin.py`) deriva el username sin chequear colisión entre candidatos nuevos del mismo lote; dos personas con el mismo apellido paterno (Joan Ignacio Castillo Valderrama, Ayte; Joan Manuel Castillo Cisternas, Supervisor) quedaron con `Operador='jcastillo'` ambas, afectando también `PUT /api/operadores/{id}` (editaba las dos filas a la vez). Fix: desambiguación en el sync (`_desambiguar_username`). Decisión de Montu: el Supervisor conserva `jcastillo`; el Ayudante pasa a `jcastillov`. Migración `migrate_fix_jcastillo_20261006.py` ejecutada contra producción.
2. **Avería manual sin cerrar — COIL 14 (Calama).** Las 3 hipótesis del ticket (tests de ayer contaminando la BD, scheduler caído, bug de fusión) quedaron descartadas con evidencia: el sync corre cada 30 min y está al día. La causa real: una avería MANUAL de COIL 14 del 2026-03-23 nunca se cerró, y `estado_maquinas.py` no caduca la fuente manual por diseño (para que el jefe de planta la vea). Migración `migrate_levantar_coil14_20261006.py` ejecutada. Recomendación pendiente (no implementada): alertar en el frontend cuando una avería manual supere cierta antigüedad.
3. **Gris/candado no sobrevivía al fallback histórico.** Al leer un día sin eventos en memoria (p. ej. un día pasado, cayendo a `programacion_guardada`), `obtener_programacion` no reaplicaba `_marcar_etapas_congeladas` sobre el snapshot guardado — una cajita ya confirmada en Cubigest podía perder el gris al verla como historial. Fix: una llamada adicional a la función existente (`routers/programacion.py`). Gap documentado, no implementado: no existe una "vista de día completo en gris" como modo explícito — el mecanismo sigue siendo cajita por cajita.
4. **VersionWatcher no detectaba despliegues de solo-frontend** (como el fix del 05-10 de noche). Ahora compara también el bundle de Vite servido en `/` (por hash) contra el cargado en el documento, sin endpoint nuevo.
5. **7 bajas aplicadas** (regla: desaparecer del roster completo de Geovictoria, re-verificado contra el roster de HOY, no solo 30 días de asistencia): Aníbal García (Coronel), Héctor Acuña y Giovanni Acuña (Coronel, habituales de Dobladora 3/Línea Corte Coronel y Dobladora 4 respectivamente — limpiados también esos campos, que guardan NOMBRE completo, no username), Fabián Quezada, Jofran Medina, Miguel Gutiérrez, Gabriel Sepúlveda (Cerrillos). Migración `migrate_baja_desvinculados_20261006.py`. `operadores_matriz`: 70 → 63 filas.

**Proceso — Graphify no se consultó antes de estas 3 tareas** (miss de Miaude en los prompts de hoy, a diferencia del preludio de la Ola 1). Se consultó retroactivamente antes de integrar: sin colisiones de riesgo detectadas entre los archivos tocados. Regenerado tras el deploy (commit `47c72c7`): 6.801 nodos / 7.747 enlaces — **casi duplicó el conteo de ayer (3.745/4.680) sin una razón clara**; posible acumulación del workspace de Graphify entre regeneraciones sucesivas (modo "watch", no limpieza previa). Pendiente investigar antes de confiar en el conteo absoluto; las consultas de impacto por archivo (no afectadas por esto) siguen siendo confiables.

**Verificado en vivo (06-10, ~15:10):** `/api/version` responde; Calama (`sucursal_id=1`) Carro de Corte y COIL 14 operativas; operadores de Coronel = kgallegos, elara, rneira, dneira (los 7 de baja ya no aparecen); `integrity_check` = ok antes y después de las 3 migraciones.

**Pendiente:** prompt de prueba de SSH para Antigravity (agy) pendiente de que Montu confirme si pudo correrlo interactivamente (headless vía MCP quedó bloqueado); registro de hoy en La Biblioteca.
═══════════════════════════════════════════════
2026-10-05 — FIX GAN2: tras pulsar "Generar" el Gantt volvía a dibujar 1 cajita por etiqueta (commit 46f91fa)
═══════════════════════════════════════════════
**Quién:** Miaude (directo).

**Síntoma (reportado por Montu, ≈17:44):** en Coronel el Gantt mostraba 1 cajita por etiqueta (47 cajitas, tooltip "Etiqueta 19 de 29") en vez de 1 por viaje.

**Causa raíz (con evidencia):** el backend respondía bien: `GET /api/programacion` devolvía 4 eventos agrupados (`cantidad_etiquetas` 15/2/10/20, `rango_etiquetas`). La agrupación GAN2 (`_agrupar_cajitas_por_viaje`, commit `19c2148`) se aplica solo al LEER (`GET`). Pero `handleGenerar` (`GestorProgramacion.tsx`, botón "Generar") reemplaza el estado del Gantt con las tareas crudas, por etiqueta, de la respuesta de `POST /api/programacion/generar`, y no vuelve a leer. El log del backend registra un `POST /generar` de Coronel a las ≈17:43. Es un defecto latente de GAN2 desde el 29-09 (no lo causó el deploy de la Ola 1, aunque el reinicio del backend y el nuevo pool de operadores llevaron a regenerar Coronel). Los demás flujos (reprogramar, deshacer, aplicar reparto) sí releen el GET.

**Fix:** `await fetchData(true)` al final de la rama de éxito de `handleGenerar` (4 líneas, frontend). Solo se reconstruyó y reinició el frontend (el backend no se tocó, no se perdieron planes en memoria). `tsc` limpio. Verificado en el navegador de Montu tras recargar: cajitas agrupadas ("Etiquetas 8-15 de 19 — Viaje ASR-277/1"), bundle `index--lYF-0dZ.js`.

**Pendiente derivado:** el vigilante de versión (F9) solo compara la versión del BACKEND: un despliegue solo de frontend no dispara la recarga automática (las pestañas abiertas necesitan F5 esta vez). Hay que agregar un identificador de build del frontend a la comparación.

═══════════════════════════════════════════════
2026-10-05 — DEPLOY Ola 1 del QA SPP: operadores por cargo, ribetes desde el Cuadro, Vista Semanal = Cuadro, recarga por versión + reparación de índices SQLite
═══════════════════════════════════════════════
**Quién:** Miaude (coordinación, F4 y despliegue directo), CCa-33/34/35 (F9/F5/F8, informes en `docs/agentes/CCa33…CCa35_*_20261005.md`). CCa-36 no corrió (límite de sesión de CCa).

**Contexto:** QA general de Montu del 05-10-2026 (decisiones aprobadas en el chat de coordinación). Rama `ola1-int`, desplegada con avance rápido sobre `cajita-viaje-deploy`: HEAD `2550d3a` (base `c818ff6`). Respaldo previo de la BD: `backend/optifierro_v2_BACKUP_20261005_pre_ola1.db` y `backend/optifierro_v2.db.PRE_REPARACION_INDICE_20261005`.

**Qué se hizo (commits en `c818ff6..2550d3a`):**
1. **F9 — versión y caché** (`879f13e`, `dc14f8f`, `f1a4f81`): `GET /api/version` sin autenticación; `VersionWatcher.tsx` consulta al cargar, cada 60 s y al recuperar el foco, y recarga solo (aviso de 10 s) cuando cambia la versión; nginx: `index.html` sin caché, `/assets/` inmutable, `/api/` sin almacenar. La sesión de 8 h no se tocó.
2. **F5 — Vista Semanal = Cuadro de Cubigest** (`7635967`, `fa26c87`, `6c6402d`, `86aed96`, `1fde992`): módulo nuevo `cuadro_resumen.py` + tabla `cuadro_resumen_semanal` (bloques "Fierro Preparado" y "Largo Comercial" del Cuadro; una semana por consulta porque Cubigest agrega por nombre de día); Largo Comercial fuera de los totales; "Fuera de ventana" pasó a nota; sync de 3 semanas en la corrida de :00 y de la semana actual en :30.
3. **F8 — ribetes** (`9befb40`, `fbfd969`, `55b821c`): `viene_de_futuro` se calcula desde la fecha del IT en el Cuadro en todas las rutas; ribete negro segmentado (adelantado), naranja segmentado (acero ≠ A630), ambos apilados; se eliminó "inminente" y el naranja de avería; ribetes también en eventos que cruzan la colación; leyenda y manuales v2 actualizados.
4. **F4 — operador vs ayudante por cargo de Geovictoria** (`db67895`, `08f6513`, `fbf2632`, `2550d3a`): nuevo `cargos.py` (fuente única); el pool de asignación y la capacidad B16 cuentan solo operadores por cargo; máquina detenida no muestra operador; Gestor de Operadores/Maestros sin ayudantes presentes y con operadores presentes aunque no tengan máquinas autorizadas; nombre de operador resuelto por (sucursal, usuario) (colisión `curra` Cerrillos/Coronel) y el adelanto usa nombre completo.

**Verificación (05-10, ~17:40):** `/api/version` y cabeceras de caché correctas; Vista Semanal de Coronel coincide con el Cuadro de Cubigest (lun 10.468, mar 4.732, mié 96; el viernes cambió durante el día en el propio Cubigest); cajitas con IT de fecha futura en el Cuadro con flag: Calama 31/31, Cerrillos 83/83, Coronel 7/7 (antes 0/0/1); Gestor de Operadores de Coronel: Kurt, Enzo, Rafael, Damian. Tests: 17 de F4, F8 (9), resumen del Cuadro (7), versión (3), cajita (16), B16 (9) y demás suites relevantes OK; suites que ya fallaban en el checkout principal (`sync_unificado`, `averias_cubigest`, `b44b`, `gantt_etapa_gris`) siguen igual por rutas del contenedor.

**Incidente descubierto durante el deploy — BD con índices corruptos:** `PRAGMA integrity_check` desde el contenedor reportó corrupción en `idx_hist_fecha_suc` (página inválida 12075 fuera de rango, páginas "never used") y, tras reconstruirlo, `idx_hist_pit` incompleto. Los datos de `historial_asignaciones` (97.100 filas) estaban íntegros. Reparación con el backend detenido (17:35–17:37): respaldo, `DROP` del índice desde `sqlite_master` con `writable_schema`, `CREATE INDEX` desde los datos, `VACUUM` y reconstrucción de `idx_hist_pit`; `integrity_check` final = `ok`, sin pérdida de filas (historial 97.100, matriz 70, `trabajos_optisteel` 6.450, `programacion_guardada` 669). **Causa NO determinada**; hipótesis: escrituras desde un proceso del host Windows sobre una BD en modo WAL que usa el contenedor Linux (archivos `-shm`/`-wal` compartidos por bind mount). Se encontraron filas de prueba (`sucursal_id=4`, obra "Obra Test", fecha 2026-09-24, `created_at` 2026-10-01) en `historial_asignaciones` creadas por pruebas ejecutadas contra la BD real; no se borraron. Ojo: `sucursal_id=4` también tiene 35 filas legítimas antiguas en `programacion_guardada` (SANTIAGO, marzo-abril 2026).

**Pendiente:** ejecutar las pruebas SIEMPRE contra una copia de la BD (no contra `backend/optifierro_v2.db` del checkout principal); F2 (completar saldo_mh con el adelanto) sigue abierto; el plan guardado de hoy conserva las tareas asignadas antes del deploy hasta la próxima generación (20:10) o un "Reprogramar"; candidatos a baja en `docs/agentes/QA5_bajas_candidatas_20261005.csv` (sin aplicar); colisión de usuario dentro de Calama (`jcastillo`, dos personas).

═══════════════════════════════════════════════
2026-10-02 — Pecas: autonomía 100%, bloqueo técnico de SPP/OptiFierro, log de auditoría y LLM local
═══════════════════════════════════════════════
**Quién:** Miaude (directo vía Desktop Commander, sin CCa — cambio mecánico de permisos, sin
decisiones de diseño que requirieran un agente aparte).

**Contexto:** Montu decidió que Pecas (y su Claude, proyecto "Desarrollos (serverX)") pasan a ser
100% autónomos — ya no necesita avisar ni pedir autorización antes de cada desarrollo nuevo. A
cambio, se excluye explícitamente todo lo relacionado al SPP (ex OptiFierro) y se agrega una capa
de auditoría objetiva, dado que ya no hay supervisión previa por desarrollo.

**Qué se hizo:**
1. **Bloqueo técnico de SPP/OptiFierro** (`chmod o-rwx`, usuario `pecas` no pertenece a grupo `x`):
   `/home/x/stack/{Optifierro-V2,optifierro_v2,optifierro_v2_frontend,optifierro_UI_estable_backup.tar.gz}`,
   `/home/x/stack/scrap_geovictoria/optifierro_v2.db`, `/home/x/optifierro/` (completa),
   `/home/x/MontuMS/harness/optifierro/` + `aurora_task_optifferro_20260713.md`,
   `/home/x/Documents/Montu_Office_Agent/Reporte_Auditoria_OptiFierro.docx`,
   y en `/home/x/MontuMS/docs/`: `MAPA_DECISIONES_SPP.md`, `analisis_optisteel_export.md`,
   `pendientes_sistema_planificador.md`, `spec_motor_asignacion_optisteel.md`,
   `tablero_coordinacion_spp.md` (+ sus sombras `.` de macOS).
   Verificado como `pecas`: Permission denied en las 4 rutas probadas; `/srv/eta-tracking`,
   `/srv/pecas` y `/srv/op-risk` sin cambios (siguen accesibles, como ya estaba decidido).
   **Hallazgo pendiente, no resuelto hoy:** `INVENTARIO_MAESTRO.md`, `LOG_CAMBIOS_2026.md` y
   `handoff_actual.md` son docs compartidos entre proyectos y pueden mencionar SPP de pasada —
   redactarlos por completo rompería su función para el resto de los proyectos. Queda como
   exposición residual conocida, no como omisión.
2. **Documentación — `/home/x/MontuMS/docs/pecas/`** (dentro del árbol que indexa La Biblioteca),
   ACL `u:pecas:rwx` + default ACL (dueño sigue siendo `x:x`). Ahí vive `CAMBIOS_PECAS.md` y
   `bitacora_pecas.md` de Pecas, mas `ver_actividad_pecas.sh` (ver punto 3).
3. **Auditoría objetiva (auditd):** instalado (`auditd`, `audispd-plugins`), regla persistente
   `/etc/audit/rules.d/pecas.rules` (`-a always,exit -F arch=b64 -S execve -F auid=1001 -k pecas_cmds`,
   UID real de `pecas`). Captura todo execve de la sesión de `pecas` — shell interactiva y Claude
   Code por igual, al ser el mismo usuario Linux. Script de consulta:
   `/home/x/MontuMS/docs/pecas/ver_actividad_pecas.sh [YYYY-MM-DD]`.
4. **LLM local del Mac Studio expuesto a la LAN:** Ollama pasó de `localhost:11434` a `*:11434`
   (`launchctl setenv OLLAMA_HOST 0.0.0.0:11434`, persistido en LaunchAgent nuevo
   `cl.montuschi.ollama-env.plist` porque Homebrew regenera su propio plist en cada restart y
   pisa ediciones directas). Verificado `curl http://192.168.1.102:11434/api/tags` desde serverX:
   200 OK. **Riesgo abierto:** expone el puerto a toda la LAN 192.168.1.0/24, no solo a serverX;
   y comparte el cupo de un solo modelo cargado a la vez con `ccl`/`ccgemma` (contención si
   coinciden en uso).
5. **`LEEME_PECAS.md`** reescrito (v2) en `/srv/eta-tracking/` y `/srv/pecas/`: quita el paso de
   "avisar antes de un desarrollo nuevo", documenta el bloqueo de SPP, la carpeta de
   documentación, el acceso a Ollama y la existencia del log de auditoría (declarado
   explícitamente a su Claude, no oculto).
6. Grupo `docker` y shell real de `pecas` ya estaban concedidos desde el 2026-09-17 — sin cambios.

**Sin cambios de código ni de infraestructura de producción de ningún otro cliente.**

═══════════════════════════════════════════════
2026-10-01 — fix: reintento 3x en CubigestDB.connect() (SSL intermitente a Cubigest)
═══════════════════════════════════════════════
**Commit:** `c818ff6` (rama `cajita-viaje-deploy`, HEAD de esa rama a la fecha de este log).

**Contexto:** la SSL intermitente a Cubigest (documentada desde el 27-09, investigada a fondo el 30-09 — ver
entrada siguiente de este log) bloqueaba ese mismo día también la asignación real de operador para Coronel,
no solo el adelanto de trabajos.

**Qué se hizo:** `fix: reintento (3x, 1.5s) en CubigestDB.connect() - la SSL intermitente a Cubigest bloqueaba
hoy la asignación real de Coronel, no solo el adelanto` — `backend/database_cubigest.py`, 18 líneas agregadas /
6 eliminadas.

**Verificación:** NO VERIFICADO — no se encontró informe, fila de tablero ni confirmación de deploy
(build/up en TO) para este commit puntual, más allá del mensaje del propio commit.

**Informe:** no encontrado en `docs/agentes/` ni en `pendientes_sistema_planificador.md` para este commit
específico.

═══════════════════════════════════════════════
2026-10-01 — INCIDENTE: login caído por "database is locked" + fix WAL/busy_timeout y reanclaje del scheduler
═══════════════════════════════════════════════
**Commit:** `8cc136a`, `93e4a3b` (rama `cajita-viaje-deploy`).

**Contexto:** incidente del 01-10, 08:28-08:31 (hora de TO): login caído para todos los usuarios ("Unexpected
token... is not valid JSON" en el front = el backend devolvía 500 en vez de JSON). Causa: `sqlite3.OperationalError:
database is locked` — la base nunca había estado en modo WAL (modo por defecto "delete": una escritura bloquea
todo el archivo, no solo la fila). El job `_job_importar_optisteel` (cada 20 min, agregado el 30-09 — ver
entrada de ese día) escribe bastante más que los jobs previos y coincidió con el sync de universo/horario/averías
de las 08:08-08:10-08:30, saturando la base. Fuente: `pendientes_sistema_planificador.md`, fila "INCIDENTE 01-10".

**Qué se hizo:**
1. Mitigación en caliente, sin deploy, ~08:31: `PRAGMA journal_mode=WAL` aplicado directamente sobre
   `optifierro_v2.db` (persiste en el archivo, sobrevive reinicios).
2. `8cc136a` (2026-10-01 08:44:59) — `fix: reanclar job_importar_optisteel + endurecer WAL/busy_timeout tras
   lock storm 01-10`: `job_importar_optisteel` reanclado de `CronTrigger(minute=*/20)` a
   `CronTrigger(hour=0-7,9-23, minute=45)` (excluye la hora 8: el único margen real <10 min era 08:45 vs
   `tardios_dia` 08:51). Nuevo helper `backend/db_conn.py` fuerza `PRAGMA journal_mode=WAL` + `busy_timeout=5000`
   en cada conexión nueva, migrado en `main.py` e `init_db.py`; `motor_v2.py` y el resto de `routers/*.py`
   quedan fuera de alcance de este fix, documentados como deuda técnica. Nota agregada a `HARNESS.md` (TO y
   copia MontuMS) sobre verificar margen contra todos los jobs del scheduler antes de mergear cambios futuros.
3. `93e4a3b` (2026-10-01 09:30:24) — `fix: migración defensiva de columnas en trabajos_optisteel - CREATE
   TABLE IF NOT EXISTS no altera tabla ya existente, causaba fallo silencioso de todo insert desde el deploy
   de ayer` (es decir, desde el commit `04e6bbf` del 30-09, ver entrada siguiente).

**Verificación:** la mitigación en caliente quedó "sin más bloqueos en los minutos siguientes" según
`pendientes_sistema_planificador.md`. Esa misma fuente señala como pendiente real, al momento del incidente,
agregar `PRAGMA`+`busy_timeout` explícitos en el código (no solo aplicados manualmente una vez) — cubierto por
`8cc136a`. NO VERIFICADO si `8cc136a` y `93e4a3b` llegaron a desplegarse en producción (build/up) tras
commitearse, ni el resultado de la verificación de la corrida de las 08:10 del día siguiente.

**Informe:** `docs/agentes/CCa_investigacion_lock_horario_scraper_20261001.md` — **vive en el repo de TO
(agregado en el commit `8cc136a`); no está copiado en `MontuMS/docs/agentes/`**, no se encontró localmente.
`docs/pendientes_sistema_planificador.md`, fila "INCIDENTE 01-10".

═══════════════════════════════════════════════
2026-09-30 — Investigación SSL intermitente a Cubigest + migración de adelanto y Bolsa OptiSteel a scraper HTTP
═══════════════════════════════════════════════
**Commit:** `04e6bbf`, `69690ab` (rama `cajita-viaje-deploy`); decisión documentada en
`entrega/v2/MANUAL_TECNICO_SPP.md` v2.2 (30-09-2026).

**Contexto:** la conexión SQL directa a Cubigest usada por el adelanto de trabajos resultó intermitente de
verdad (confirmado: 15/15 éxitos en una prueba, 4/5 fallos silenciados en otra, misma ventana de tiempo) — no
una falla dura como se creyó por un rato durante la investigación. Se encontró además un bug real y separado:
`CubigestDB.execute_query` traga la excepción SSL y devuelve `[]`, indistinguible de "sin datos" — afecta a
los 9 consumidores de SQL directo a Cubigest, no solo al adelanto. Torres Ocaranza no interviene la
configuración TLS de su servidor (descartado por Montu). Fuente: `pendientes_sistema_planificador.md`, fila
"CUBIGEST-SQL"; `MANUAL_TECNICO_SPP.md` secciones 2.2-bis y 2.5.

**Qué se hizo:**
1. Decisión de Montu (30-09-2026): para el adelanto de trabajos específicamente, migrar la fuente de datos de
   SQL directo a `scraper_optisteel.py` + `importar_optisteel.py` (HTTP plano sobre `DescargarOptistel.aspx`,
   puerto 80, sin TLS — ya construidos pero no conectados antes de este cambio).
2. `04e6bbf` (2026-09-30 18:59:59) — `feat: migrar adelanto de trabajos y Bolsa OptiSteel de SQL directo a
   scraper HTTP`: reemplaza la fuente de `_obtener_pids_pendientes_optisteel` y
   `_obtener_pendientes_bolsa_optisteel` (`routers/programacion.py`) por la tabla local `trabajos_optisteel`,
   cargada por `importar_optisteel.py`. Extiende `trabajos_optisteel` con
   `largo`/`calidad_acero`/`nr_piezas`/`numero_etiqueta`/`total_etiquetas` (antes no se persistían). Programa
   la importación cada 20 min en el scheduler de `main.py`. No toca `motor_v2.py` ni los otros 9 consumidores
   de SQL directo a Cubigest.
3. `69690ab` (2026-09-30 19:57:38) — `fix: cerrar explícitamente la conexión sqlite en
   _piezas_optisteel_desde_trabajos (with de sqlite3.Connection no cierra, solo commitea) - causaba
   PermissionError de Windows al limpiar tests`.

**Verificación:** NO VERIFICADO en producción — no se encontró confirmación de deploy/build de estos dos
commits (a diferencia de otras entradas de este log, no hay mensaje de "push a origin/master confirmado" ni
resultado de tests citado más allá del archivo `backend/test_migracion_scraper_optisteel.py` mencionado en el
propio commit `04e6bbf`).

**Informe:** `docs/agentes/CCa_migracion_scraper_optisteel_20260930.md`, según el propio commit `04e6bbf` —
**vive en el repo de TO y no está copiado en `MontuMS/docs/agentes/`**, no se encontró localmente.
`entrega/v2/MANUAL_TECNICO_SPP.md` sección 2.2-bis.

═══════════════════════════════════════════════
2026-09-29 — fix: sesión 8h, filtro estado_maq de averías y zoom/columna sticky del Gantt
═══════════════════════════════════════════════
**Commit:** `deba479`, `12a439a`, `ee4a667` (rama `cajita-viaje-deploy`).

**Contexto:** tres fixes operativos independientes el 29-09, en paralelo al trabajo de GAN2 y del adelanto
automático (ver entradas de este log).

**Qué se hizo:**
1. `deba479` (2026-09-29 07:57:25) — `fix(gantt-zoom): callback ref en vez de useRef+efecto de deps vacías -
   el zoom nunca ensanchaba porque el div se mide antes de existir (detrás del spinner de carga)`.
2. `12a439a` (2026-09-29 10:01:46) — `fix: sesión 24h->8h (VPN cliente); averías activas filtraba por columna
   equivocada (estado, no estado_maq) dejando resueltas como activas para siempre; hipótesis de fix para zoom
   sticky en scroll largo` — toca `backend/routers/auth.py`, `backend/routers/averias.py`,
   `frontend/src/components/domain/GestorProgramacion.tsx`.
3. `ee4a667` (2026-09-29 11:23:35) — `fix(gantt-zoom): reemplazar position:sticky nativo (se rompe pasado
   cierto scroll en áreas muy anchas, confirmado en vivo) por position:relative + translateX(scrollLeft) manual
   vía scroll listener`.

**Verificación:** NO VERIFICADO — no se encontró informe ni entrada de tablero/pendientes para estos tres
commits puntuales, más allá del mensaje de cada commit.

**Informe:** no encontrado en `docs/agentes/` con fecha 29-09 para estos tres cambios puntuales.

═══════════════════════════════════════════════
2026-09-29 — DESPLEGADO: adelanto automático de trabajos (ADEL) + operador real mostrado en el Gantt
═══════════════════════════════════════════════
**Commit:** `33175ac`, `9564fca`, `d6fc4a9`, `5f1c354` (rama `cajita-viaje-deploy`).

**Contexto:** máquinas activas con tiempo ocioso antes de fin de turno quedaban sin llenar; se construye un
adelanto automático que completa esa capacidad con trabajo de días futuros del Cuadro OptiSteel. Fuente: fila
"ADEL" de `pendientes_sistema_planificador.md`.

**Qué se hizo:**
1. `33175ac` (2026-09-29 05:48:49) — `feat(motor): adelanto automático de trabajos - llena capacidad ociosa con
   días futuros del Cuadro OptiSteel (v1, sin reparto entre 2 máquinas)`: nueva `completar_con_adelanto()` en
   `motor_v2.py`, conectada solo en `_ejecutar_generacion` (corrida automática, no el botón manual). Según
   `pendientes_sistema_planificador.md`: máquinas activas con ≥30 min libres antes de fin de turno se completan
   con trabajo de día+1 a día+5; desplegado 07:39 el mismo 29-09; v1 sin chequeo de conflicto de operador entre
   máquinas; escrito directamente por Miaude (dos corridas independientes de CCa se negaron a implementarlo por
   no poder verificar el origen de la tarea); 5 tests nuevos + 21 de regresión, todo verde.
2. `9564fca` (2026-09-29 09:03:36) — `fix(motor): retry con backoff en consulta a Cubigest dentro de
   completar_con_adelanto - fallas SSL intermitentes al llamar varias veces seguidas`.
3. `d6fc4a9` (2026-09-29 10:49:25) — `feat(motor): adelanto reutiliza operador real
   (habitual+autorizado+anti-solape vía _operadores_candidatos/intervalos_operador) en vez de lógica propia;
   conectado también a Reprogramar (generar_programacion), no solo a la corrida automática`.
4. `5f1c354` (2026-09-29 10:59:30) — `feat(gantt): mostrar operador real asignado por el Motor (derivado de las
   tareas), no el habitual estático de Maestros -- ese solo de respaldo si la máquina no tiene tareas hoy`.

**Verificación:** para `33175ac`, "5 tests nuevos + 21 de regresión, todo verde" según
`pendientes_sistema_planificador.md` (fila ADEL), que marca como pendiente real "confirmar en la corrida de las
08:10 que efectivamente adelantó trabajo donde correspondía" — NO VERIFICADO si se confirmó. Para
`9564fca`/`d6fc4a9`/`5f1c354`: NO VERIFICADO — no se encontró informe ni fila de tablero con resultado de tests
más allá del mensaje de cada commit.

**Informe:** no se encontró informe dedicado en `docs/agentes/` para esta funcionalidad (nota explícita en
`pendientes_sistema_planificador.md`, fila ADEL: "informe formal de CCa no existe para esta feature, quedó
documentado solo en el commit y en el chat"). Fuente: `docs/pendientes_sistema_planificador.md`, fila ADEL.

═══════════════════════════════════════════════
2026-09-29 — DESPLEGADO: GAN2, cajita = viaje (agrupación de etiquetas en Gantt y Bolsa de Trabajo)
═══════════════════════════════════════════════
**Commit:** `19c2148` (rama aislada `cajita-viaje-deploy`, cherry-pick de `31d63a9` sobre `master` limpio,
deliberadamente sin CCa-24), más `349e27f` y `de6e582` la misma noche. NO VERIFICADO si esta rama llegó a
mergearse a `master`.

**Contexto:** decisión de Gustavo (TO) vía Montu, 29-09-2026, que revierte lo pedido antes por José Auger: la
cajita del Gantt y de la Bolsa vuelve a representar el viaje/IT completo (agrupación de etiquetas), no una
etiqueta suelta. Reemplaza las reglas GAN-01, GAN-03, GAN-04 y GAN-09 (`MAPA_DECISIONES_SPP.md` sección 3b-2,
GAN2-01..08).

**Qué se hizo:**
1. `19c2148` (fecha de commit en el log de la rama: 2026-09-28 23:02:03) — `feat(programacion): cajita=viaje,
   agrupación de etiquetas por IT+máquina (Gantt y Bolsa) - CCa-29`: nueva función `_agrupar_cajitas_por_viaje`
   en `backend/routers/programacion.py`, criterio jerárquico calidad de acero → diámetro → forma (`id_forma`) →
   largo, con degradación a "Forma n°: varios" si no comparte los 4 criterios (GAN2-01/02). La agrupación nunca
   cruza viaje/IT (GAN2-03). La carátula usa el rango de etiquetas en vez de "Etiqueta N de M" (GAN2-04); el
   detalle agrega Diámetro, Forma, Cantidad, Peso total y la lista de etiquetas del grupo (GAN2-05, revierte
   explícitamente GAN-04). El ajuste manual de duración pasa a aplicar sobre el total del grupo (GAN2-07). El
   badge de la Bolsa pasa de "N ITs" a "N cajitas" (GAN2-08). Gate `CAJITA_VIAJE_VIGENTE_DESDE=2026-09-29` en
   `backend/.env`: no retroactivo, rige desde la corrida de las 08:10 del 29-09 en adelante (GAN2-06).
2. `349e27f` (2026-09-28 23:49:14) — `fix(programacion): viene_de_futuro por grupo = any(), no solo la primera
   etiqueta (B43 tras cajita-viaje)`.
3. `de6e582` (2026-09-29 00:11:06) — `fix(gantt): ribete de adelantada a negro 4px (celeste 2px no se
   apreciaba)`.
4. Manuales (MontuMS): `a2a3a4c` (2026-09-28 23:36:20) y `05388f8` (2026-09-28 23:41:49) —
   `MANUAL_USUARIO_SPP.md` → v2.1, `GUIA_RAPIDA_JEFE_PLANTA.md`, `MANUAL_TECNICO_SPP.md` (sección 4.9 nueva),
   `CAPTURAS_PENDIENTES.md`, y copia de `agentes/CCa_cajita_viaje_20260929.md` desde el repo de TO.

**Verificación:** según `pendientes_sistema_planificador.md` (fila CCa-29 del tablero): build+recreate
backend/frontend, logs limpios, HTTP 200; 16/16 tests nuevos (`test_cajita_viaje.py`) + 5/5 regresión B42v2,
verificados independientemente por Miaude además de por CCa. La investigación en código confirmó que la alerta
de "serie ≥80% del turno" del Motor es independiente de esta agrupación y no cambia. Pendiente real, no cerrado
a esa fecha: verificación visual de Montu de la corrida del martes 08:10. NO VERIFICADO si esa verificación
visual llegó a hacerse.

**Informe:** `docs/agentes/CCa_cajita_viaje_20260929.md`, `docs/agentes/CCa_manuales_cajita_viaje_20260929.md`,
`docs/MAPA_DECISIONES_SPP.md` sección 3b-2 (GAN2-01..08).

═══════════════════════════════════════════════
2026-09-28 (mañana) — DESPLEGADO: estado efectivo unificado de máquinas (Motor + Gestor de Averías + Gantt)
═══════════════════════════════════════════════
**Commit:** `5072159` (fast-forward `f0a35fe..5072159`), push a `origin/master` confirmado.

**Contexto:** con la sincronización de Cubigest ya funcionando (13 filas el lunes 28-09), la pantalla Gestor de
Averías seguía mostrando todo operativo (Coronel: 9/0/0) mientras el Motor excluía Línea Corte Coronel y
Curvadora 2 y marcaba Dobladora 3 como semi: los contadores y la tabla "Estado de Maquinaria" leían solo el
gestor manual. Además había un desajuste de nombres ('Eura 16' vs 'EURA 16') y nombres de máquinas inactivas de
Cubigest ajenas al SPP ('Prima 12 ', etc.) contaminaban `maquinas_detenidas`.

**Qué se hizo (CCa):** módulo nuevo `backend/estado_maquinas.py` con `obtener_estado_efectivo_maquinas`
(fusión gestor manual + `averias_cubigest` + `MAQ_ACTIVA='N'`, gana la más restrictiva, nombres normalizados,
solo máquinas activas del SPP). Lo usan el Motor, `GET /api/averias/contadores`, `/estado-maquinas` y
`GET /api/averias` (una fila vigente por máquina). `GestorAverias.tsx` muestra el estado real, badge "Cubigest"
y antigüedad ("registrada hace N días"). Constante `AVERIA_CUBIGEST_CADUCIDAD_DIAS = None` (sin caducidad, decisión
de Montu: la notificación de Curvadora 2 Coronel abierta desde el 01-04 está efectivamente detenida).

**Verificación:** 73 tests OK (contenedor efímero), `tsc`/build limpios, la función real contra copia de la BD
coincide con el Motor en las 3 sucursales. En producción tras el deploy: contadores Calama 4/2/2, Cerrillos
9/0/1, Coronel 6/1/2; Coronel muestra Curvadora 2 y Línea Corte Coronel detenidas y Dobladora 3 semi. Se
observaron averías reales registradas en Cubigest a las 09:03–09:23 del 28-09 (COIL 14 M y Dobladoras en Calama,
EURA 16 en Cerrillos): ya aparecen en Averías, pero el plan de las 08:10 ya tenía cajitas asignadas a esas máquinas
(el Motor solo excluye al generar; ver pendiente de decisión en el tablero).

**Informe:** `docs/agentes/CCa_averias_estado_unificado_20260928.md`.

═══════════════════════════════════════════════
2026-09-27 (madrugada) — DESPLEGADO: fix ventana de averías (excluía notificaciones abiertas viejas) + bug de formato de fecha vs Cubigest
═══════════════════════════════════════════════
**Commit:** `f298721`, push a `origin/master` confirmado.

**Contexto:** Montu detectó con capturas reales de Cubigest que "Dobladora 3" (Coronel) figura `SEMI` desde
el 23-09 y no aparecía ni en la sección Averías ni afectaba al Gantt.

**2 bugs encontrados y corregidos (CCa, investigando el reporte de Montu):**
1. `sync_averias_cubigest()` filtraba por `FechaRegistro >= hoy-3d` — excluía notificaciones que siguen sin
   resolver pero son más viejas que la ventana. Corregido: `EstadoMaq != 'OP'` se trae SIEMPRE sin importar
   antigüedad (mismo criterio que "PRUEBAS DE TI" de CCa-9); la ventana de 3 días solo limita el histórico ya
   resuelto. Nota: `FechaSolucion` no sirve para detectar si sigue abierta — Cubigest la puebla igual a
   `FechaRegistro` incluso sin resolver (confirmado con el caso real, Id 74214).
2. **Más grave, no reportado, encontrado al verificar el fix anterior contra Cubigest en vivo**: el parámetro
   de fecha se mandaba como `YYYY-MM-DD`; la sesión SQL Server de Cubigest usa `@@LANGUAGE='Español'` (DMY),
   interpretaba el string como día=2026 → error `22007`, la query fallaba en silencio → **`averias_cubigest`
   nunca tuvo una sola fila desde el deploy de anoche**. Corregido: formato `YYYYMMDD` (sin separadores, no
   ambiguo). Esto significa que todo lo desplegado anoche (sección Averías + fusión del Motor) estuvo
   funcionalmente inactivo (sin datos que fusionar) hasta este fix.

**Verificación — PARCIAL, bloqueada por un problema externo:** el deploy (`build --no-cache && up -d
--force-recreate backend`) salió limpio, sin errores de arranque. Pero la verificación en vivo contra
Cubigest real (confirmar que el Id 74214 real se sincroniza) **no se pudo completar**: la conexión a Cubigest
falla intermitentemente con error SSL (`SSL routines::unsupported protocol`) — mismo síntoma que ya había
documentado `CCa9_ola3_averias_20260923.md` hace días, no algo introducido por este fix. Confirmado con
múltiples intentos (uno de ellos con una conexión simple exitosa, luego varios fallidos) — parece
intermitente/dependiente del momento, no permanente. El job automático (cada 30 min) va a reintentar solo;
no hace falta acción manual salvo que Montu quiera forzar una verificación cuando la conexión esté estable.

**Hallazgo operativo aparte, no resuelto ahora:** `sync_averias_cubigest` no tiene ningún registro de
error/staleness visible (a diferencia de `sync_estado` del otro job, que sí trackea `ultimo_error_ts`) — si
Cubigest falla seguido, hoy no hay forma de notarlo salvo mirando logs. Candidato a mejora futura, no
bloqueante.

**Informe completo:** `docs/agentes/CCa_fix_ventana_averias_20260927.md`.

═══════════════════════════════════════════════
2026-09-27 (madrugada) — DESPLEGADO: zoom horizontal + pan en la línea de tiempo del Gantt (B47)
═══════════════════════════════════════════════
**Commit:** `bd11c3f` (merge fast-forward `e635f6a..bd11c3f`), push a `origin/master` confirmado.

**Qué se construyó:** 4 niveles de zoom (jornada completa/media jornada/2h/1h, según duración real del turno
— no un número fijo), botones +/-, centrado automático en la hora actual al cambiar de nivel, y pan por
arrastre con el mouse cuando el zoom está activo. `getEventStyle` (posicionamiento de las cajitas en % de la
jornada) **no se tocó** — el ensanche sale gratis de ampliar en píxeles el contenedor de timeline compartido
entre el header (regla de horas) y todas las filas de máquina. La columna "Máquina/Operador" queda fija con
`position: sticky` en vez de un árbol DOM separado (evita desincronización de alturas entre filas).

**Riesgo verificado:** interacción con el drag-and-drop de cajitas (`@dnd-kit`) — resuelto excluyendo la
cajita y la columna fija del handler de pan vía atributos `data-gantt-draggable`/`data-gantt-label`.

**Limitación honesta, no oculta:** no hay Playwright ni navegador real disponible en el entorno de ejecución
de CCa — la verificación fue `tsc`/`vite build` limpios + inspección de código, no una prueba visual en vivo.
**Pendiente: que Montu haga una pasada visual real** (sensación del arrastre, suavidad del centrado al
cambiar de zoom) antes de dar el ajuste por completamente cerrado — no bloqueante para el deploy, pero sí
para el cierre fino de la UX.

Un punto menor dejado documentado por CCa: el centrado en "hora actual" se dispara en cualquier cambio de
nivel (subir o bajar), no solo al subir como decía el pedido original — ajustable si Montu prefiere que bajar
zoom no recentre.

**Verificación de deploy:** `docker compose build --no-cache frontend && up -d --force-recreate frontend` sin
errores, `GET /` responde 200. Graphify regenerado a `bd11c3f` (1143 nodos, 1888 edges).

**Informe completo:** `docs/agentes/CCa_gantt_zoom_20260926.md`.

═══════════════════════════════════════════════
2026-09-26 (noche) — DESPLEGADO: averías de Cubigest visibles en la sección Averías + el Motor las considera para excluir máquinas
═══════════════════════════════════════════════
**Commit:** `e635f6a` (merge fast-forward `0ad166a..e635f6a`), push a `origin/master` confirmado.

**Contexto:** resuelve B39 (leer averías desde Cubigest, no solo gestor manual). Montu tomó capturas reales
de `VerAverias.aspx` (Coronel/Calama/Santiago) que contradecían la conclusión de `CCa9_ola3_averias_20260923.md`
("feed de Cubigest muerto para Cerrillos/Coronel") — Miaude cruzó los IDs reales de las capturas contra la
base y encontró la causa real: **bug de join**, `NotificacionAveria.IdMaquina` se unía contra `MAQUINA.MAQ_ID`
en vez de `MAQUINA.MAQ_NRO`. El feed nunca estuvo muerto — el join nunca matcheaba nada, para ninguna planta.

**Qué se construyó (CCa, 2 vueltas, mismo día):**
- Fix del join (`database_cubigest.py`, 2 ocurrencias) — verificado en vivo cruzando los 7 IDs reales de las
  capturas de Montu contra `MAQUINA`, coincidencia exacta.
- Job nuevo cada 30 min (`main.py`) — consulta **directa** a Cubigest (sin scraper, a diferencia del Cuadro de
  Programación), persiste en tabla local `averias_cubigest`.
- `GET /api/averias` mezcla manual + Cubigest, marcado por `fuente`. Solo expone el nivel de detalle que ya
  tiene la fuente manual (Montu: "solo completando los datos que tenemos, sin más detalle salvo que el
  Cliente lo pida") — `estado_supervisor`/`fecha_supervisor`/`operador_id` quedan guardados pero no expuestos.
- **`motor_v2.py`: la fusión pasa de "Cubigest solo como fallback en vivo" a "SIEMPRE fusionado"** — decisión
  explícita de Montu que reemplaza a propósito la de CCa-9 (que había rechazado "cualquiera excluye" por el
  riesgo de notificaciones Cubigest abiertas indefinidamente — caso real "PRUEBAS DE TI"). Argumento de Montu:
  "hoy nadie usa el sistema, podemos hacer lo que necesitemos" — riesgo aceptado a propósito, documentado, no
  pasado por alto. El fallback en vivo se mantiene como red de seguridad residual (por decisión de Montu),
  disparándose solo si tanto el SQLite manual como el caché local fallan a la vez.

**Verificación:** 64/64 tests (suite completa + 5 nuevos: recorte de campos, fusión por Cubigest solo,
conflicto entre fuentes en ambos sentidos, trazabilidad de 3 fuentes), en contenedor efímero sin tocar
producción. `docker compose build --no-cache backend frontend && up -d` sin errores, `GET /api/averias` y
`GET /api/programacion` responden 200 en producción. Graphify regenerado a `e635f6a` (1134 nodos, 1871 edges).

**Informe completo:** `docs/agentes/CCa_averias_cubigest_20260926.md` (2 secciones, con la segunda vuelta).

═══════════════════════════════════════════════
2026-09-26 (noche) — DESPLEGADO: job sync horario A4 sube de 1h a 30 min; CCa-17 cerrado (sin retirar el scraper)
═══════════════════════════════════════════════
**Commit:** `0ad166a`.

**Contexto:** sesión de diseño corta sobre los 3 puntos pendientes de CCa-17. Punto #3 (blindar fallo
silencioso de `_obtener_pids_pendientes`) resultó ya resuelto, efecto colateral del fix QA-A-01 de hoy mismo
(propaga `RuntimeError` en vez de `[]`). Para los puntos #4/#6, Miaude propuso retirar
`scraper_cuadroprogramacion.py` y usar SQL directo (misma fuente que ya usa el Motor) como único origen de
verdad para ITs/Etiquetas del Cuadro de Programación. **Montu evaluó y decidió NO hacerlo**: el scraper trae
prioridad/status/observación que la consulta directa no tiene — se queda con el scraper, solo sube la
cadencia del job de sync horario de una vez por hora a **cada 30 minutos** (`CronTrigger(minute="*/30")`,
mismo intervalo que el job de `etapa_completada`).

**Desplegado y verificado:** `docker compose build --no-cache backend && up -d --force-recreate backend`, sin
errores de arranque, `GET /api/sync/estado` responde 200. Graphify resincronizado a `0ad166a` (sin cambios de
topología, era solo un valor de cron).

═══════════════════════════════════════════════
2026-09-26 (noche) — DESPLEGADO: cajita gris e inamovible por etapa confirmada en Cubigest (etapa_completada)
═══════════════════════════════════════════════
**Contexto:** requisito nuevo salido de A4 (job horario de sincronizacion) — Montu pidio que una cajita del
Gantt quede gris y NUNCA reasignable en cuanto Cubigest confirme que esa etapa especifica (etiqueta + maquina
asignada) ya se ejecuto fisicamente, como registro historico permanente de lo hecho en la jornada. Diseñado
con Miaude (granularidad a nivel etiqueta, confirmado con capturas reales de Cubigest — Cuadro de
Programacion + detalle de avance por Tag), implementado y verificado por CCa (rama `gantt-etapa-gris`),
revisado por Montu via dictado, y desplegado por Miaude.

**Commit:** `619ea32` (merge fast-forward `52568d1..619ea32`), push a `origin/master` confirmado.

**Que se construyo:**
- Tabla nueva `etapa_congelada` (`sucursal_id, etiqueta_id, nombre_maquina`), **sin fecha/turno a proposito**
  — asi sobrevive cualquier regeneracion del dia. Se confirmo con evidencia real que HAY DOS lugares que
  reemplazan `global_eventos`/`programacion_guardada` por completo (`generar_programacion` manual y
  `_ejecutar_generacion` automatico 08:10/20:10), no uno — el diseño de tabla separada esquiva el problema
  en vez de parchar cada uno.
- Job `_job_verificar_etapas_completadas` (`main.py`), **cada 30 min** (ajustado por Montu desde 15 min por
  precaucion de saturacion de Cubigest — confirmado que consulta DIRECTO a SQL Server via `cubigest_db`
  contra `PIEZA_PRODUCCION JOIN MAQUINA`, sin scraper de por medio).
- `_marcar_etapas_congeladas` reaplica el estado en cada regeneracion. Guardas 409 en `/reprogramar`: no se
  puede mover una cajita congelada ni soltar otra encima.
- Frontend (`GestorProgramacion.tsx`): estilo gris + icono candado, `useDraggable` deshabilitado, drop
  bloqueado en `handleDragEnd`. Distinto y coexiste con el `completado` verde existente (ese es a nivel de
  IT/viaje completo cerrado, cada 30 min via `_job_verificar_its_cerradas` — no se toco).

**Decisiones de Montu al revisar (confirmadas, sin cambios de diseno salvo la frecuencia):**
1. Reprogramar una etiqueta ya confirmada a otro turno/dia en la MISMA maquina: sigue gris igual — correcto.
2. Gap angosto post-reinicio del backend (compartido con B44a, preexistente): no se corrige — premisa de
   Montu es que el sistema corre 24/7 sin reinicios, no complicar el diseño por esto.
3. Reparto en paralelo (2 maquinas para la misma tarea): todo-o-nada confirmado como correcto — Cubigest no
   discrimina entre las dos, asi que ninguna se marca gris hasta que ambas se confirmen.

**Verificacion:** 7 tests nuevos (`test_gantt_etapa_gris.py`) + 23 existentes sin regresion, `tsc`/`vite build`
limpios, `docker compose build --no-cache backend frontend && up -d` sin errores de arranque, `GET
/api/programacion` responde 200 en produccion post-deploy. Graphify regenerado a `619ea32` (1104 nodos, 1818
edges).

**Informe completo:** `docs/agentes/CCa_gantt_etapa_gris_20260926.md` (con addendum de la revision de Montu).

═══════════════════════════════════════════════
2026-09-24 (noche) — Revision visual de Montu (B42 v2): confirmado sin bloqueo. Fix de formato Largo. Nueva idea backlog (zoom timeline)
═══════════════════════════════════════════════
**Contexto:** Montu revisó B42 v2 ya desplegado (capturas + dictado VisualVoice). Reporta: "quedó como lo pedí, no tengo mayores comentarios" en lo estructural. Dos puntos a verificar con evidencia real, uno idea nueva.

**1. Largo con decimales excesivos (1.9600000381469727 m) — investigado y CERRADO, NO bloqueante.**
Trazado con evidencia: `largo_a` viene de `p.largo` (Cubigest, tabla `piezas`) SIN ningún cálculo (`routers/programacion.py:1433,1566`); el Motor solo lo usa para derivar `largo_mm = round(largo_a*1000)` como clave de agrupación (`motor_v2.py:984-985`), ya con manejo explícito de este mismo artefacto de precisión (test `D1`, `test_b42v2_etiquetas.py:178-182`, con el caso literal `8.699999809265137`). **SELECT directo a Cubigest** (viaje RESA-40/1, Ø18, IdForma 102) confirma el caso exacto de Montu: id 3604416, Tag #: 66 of 81, `largo=1.9600000381469727` — idéntico a lo mostrado en pantalla. Es un artefacto de precisión float32 del propio SQL Server (columna `real`), presente en el dato crudo de Cubigest, no introducido por nuestro código. **Único cambio aplicado:** formato de presentación, de metros crudos a milímetros redondeados (`Math.round(largo_a*1000)}mm`), en tooltip y modal — commit `f430b75`.

**2. Peso 71 kg (etiqueta 66 de 81) — investigado y CERRADO, dato correcto.**
Mismo SELECT: `KgsPaquete=71.0` exacto para esa etiqueta (18 piezas, Ø18mm, ~1.96m). La duda de Montu (paquetes de ~1000 kg según Francisco Ramos) no aplica a este caso — son paquetes pequeños de esta IT en particular; el campo se extrae directo (`ROUND(dp.KgsPaquete,1) AS kgs`), sin cálculo adicional.

**3. "Código Etiqueta: FCalc FCalc FCalc..." — NO reproducido, no hay campo así en el modal.**
El modal (`GestorProgramacion.tsx` ~1841-1866) solo tiene 6 campos: Diámetro, Largo, IdForma, Cantidad, Paquete, Peso — ningún "Código Etiqueta". Sin match de "FCalc" en todo el repo (backend + frontend). El SELECT real muestra `dp.Etiqueta = ' Tag #:  66  of  81'`, consistente con lo ya mostrado correctamente en el header ("ETIQUETA: 66 DE 81") y en el tooltip ("Etiqueta 5 de 81", ver imagen 4 de Montu). Hipótesis de la Coordinadora: artefacto del dictado VisualVoice (la misma transcripción tiene corridas repetidas de "es que" ~50 veces y "las" ~150 veces sin que Montu las dijera esa cantidad de veces) — **pendiente de que Montu confirme si lo vio realmente en pantalla o fue un glitch de transcripción.**

**4. Tooltip al pasar el mouse — YA muestra la etiqueta correctamente, sin acción.**
Montu dudaba (imagen muy pequeña para leerla bien); la imagen 4 que adjuntó de hecho muestra "Etiqueta 5 de 81 — Ø18 — Viaje RESA-40/1" con claridad. Confirmado, sin cambios.

**5. Idea nueva (NO bloqueante, no estaba en el plan original): zoom horizontal de la línea de tiempo del Gantt.**
Al acercar el zoom, aumenta la distancia entre horas y por ende el ancho de las cajitas — soluciona el caso de cajitas muy angostas e ilegibles con muchas etiquetas por turno (350-500 cajitas observadas). Registrada en `pendientes_sistema_planificador.md` como B47, post-entrega.

**Deploy:** solo frontend (`docker compose build/up frontend`), commit `f430b75`, push OK. Reversión: `optifierro-frontend-rollback:pre_largomm_20260924`. Sin cambios de backend, DB ni Cubigest en esta entrada.

## 09-10-2026 — Entrega SPP v3.1.0 a Torres Ocaranza (repo GitHub)
- Repo privado `RodMontu/SPP`, rama `main`, commit único `a89cd41`, tag anotado `v3.1.0`. Remoto = local verificado. 124 archivos.
- Contenido: backend/, frontend/, integraciones/geovictoria/, docs/ (Manual Técnico, Manual de Usuario, Guía Rápida Jefe de Planta, Ficha Técnica; limpios de notas internas, versión 3.1.0), docker-compose(.override).yml, README, CHANGELOG, .env.example.
- Manuales reescritos por CCa-44 (técnico) y CCa-45 (usuario/guía/ficha); verificados con grep de términos internos (vacío) y 7 contrastes contra código. Informes: ~/spp-manuales/{tecnico/INFORME_CCa44.md,usuario/INFORME_CCa45.md}.
- Comentarios de código con nombres internos neutralizados (Miaude, Gustavo, usuario de prueba).
- `scrap-geovictoria` respaldado en GitHub (commit fd59a55).
- Pendientes: rotar clave Cubigest; clasificar 42 tests fallidos; publicar v3.1.0 en plataforma del cliente; alta de Gustavo en el repo; referencias "CCa-NN" aún en comentarios de 22 archivos.

## 23-10-2026 (noche) — Instalador Windows 0.2.0 final: ejecución automática con interruptor, resumen diario y verificación de Cartera SAC
- El instalador YA NO programa los horarios al terminar: la ejecución automática queda DESACTIVADA hasta que se active desde el panel (pestaña Herramientas) o con `reportes_sigad programar`. Motivo: evitar dos robots con el mismo usuario de SIGAD durante el traspaso (serverX sigue activo hasta el corte). Con la ejecución desactivada, el semáforo del panel muestra gris «DESACTIVADA» en lugar de rojo.
- Módulos nuevos: `tareas.py` (crear, quitar y contar tareas del Programador de Windows) y `cartera_sac.py` (verifica y, con respaldo previo, patrón exacto y sintaxis validada, agrega el remitente nuevo a los filtros FROM de Cartera SAC; si no reconoce el formato exacto no toca nada). Comandos: `programar [--quitar]`, `resumen`, `cartera-sac [--ajustar]`.
- Resumen diario (18:30, opcional, apagado por defecto): `runner.enviar_resumen`, configurable desde el panel (Destinatarios); redacción sin las palabras reservadas del contrato.
- 80 pruebas automáticas pasan en Linux. Zip 0.2.0 y guía para Gastón (`Guia_Reportes_Automaticos_SIGAD.docx`) en `reportes-sigad-win/entrega/`. Producción (serverX) sin cambios. Respaldo del código previo: `/home/x/backups/docs-20261023/v4/`.

## 23-10-2026 (noche) — Instalador Windows 0.2.1: ejecución con batería y recuperación de horarios perdidos
- Causa: `schtasks /Create` con banderas no permite «ejecutar con batería» ni «recuperar si el equipo estaba apagado» (por defecto un notebook desenchufado se salta la tarea sin avisar). Las tareas ahora se crean desde una definición XML (`tareas.xml_tarea`): sin restricción de batería, `StartWhenAvailable` en los 5 horarios (no en el resumen diario), límite de 2 h, una instancia por tarea.
- Regla anti-estampida (`runner.decidir_horario`): al encender, Windows dispara juntas las tareas perdidas; cada tarea recibe `--horario HH:MM` y solo corre la del horario vencido más reciente (hasta las 19:00). Se omiten los disparos de fines de semana y los atrasados de otro día. Tolerancia «a tiempo»: 20 min.
- `reportes_sigad actualizar-tareas`: el instalador lo ejecuta al terminar; si la ejecución automática ya estaba activa, vuelve a crear las tareas con la definición nueva (actualización sobre 0.2.0 sin pasos manuales).
- Corrección previa de la misma noche: las consultas del panel a `schtasks` abrían una consola visible cada 15 s (se ejecutan con `pythonw`); ahora `CREATE_NO_WINDOW`. Cubierto por prueba.
- 97 pruebas automáticas pasan. Producción (serverX) sin cambios. Respaldos del código previo: `/home/x/backups/docs-20261023/v4/` y `v5/`.
- Corrección del instalador (misma 0.2.1): al instalar sobre una versión en uso fallaba con «DeleteFile falló; código 5» en `python3.dll` porque el panel (`pythonw.exe`) mantenía los archivos abiertos. Se agregó `PrepareToInstall`, que cierra los procesos que corren desde la carpeta de instalación (mismo método ya probado en la desinstalación). Pendiente de verificar en la VM instalando sobre una instalación con el panel abierto.
- Corrección del build (misma noche): `windows/build_windows.ps1` tenía `$Version = "0.2.0"` fijo y se lo pasaba a Inno Setup (`/DAppVersion`), por lo que el instalador de la 0.2.1 salió rotulado y nombrado «0.2.0» aunque el código era 0.2.1. Ahora la versión se lee de `reportes_sigad/__init__.py` (única fuente de verdad); sigue pudiéndose forzar con `-Version`.

## 29-10-2026 - Traspaso de reportes SIGAD a la Agencia: serverX pausado y contenedor eta-tracking detenido
- Los reportes los genera ahora el equipo de la Agencia con el instalador Windows 0.2.1 (la Agencia confirmó que funciona).
- 16:01 se deshabilitaron y detuvieron los 3 timers (sigad-extraccion-diaria, sigad-operaciones-estado, sigad-parafm); último disparo en serverX a las 15:05. 16:02 docker stop eta-tracking sin ejecución en curso (salida 143 = SIGTERM normal). Imágenes y /srv/eta-tracking intactos; política unless-stopped.
- Rollback: docker start eta-tracking y luego sudo systemctl enable --now de los 3 timers sigad-*. ANTES desactivar la ejecución automática del equipo de la Agencia (SIGAD admite una sola sesión por usuario).
- Restaurar: el código y el compose NO están en la imagen (montajes /srv/eta-tracking, /srv/eta-tracking/.env y /srv/mail-service). Archivo en /home/x/backups/eta-tracking-archivo-20261029/ (imagen, código sin .env, unidades systemd, SHA256SUMS); secretos en /home/x/.vault/sigad-gaston/ (eta-tracking.env.20261029 y mail-service.20261029.tar.gz).

## 30-10-2026 - Instalador Windows 0.2.2: se quita Cartera SAC del panel
- Los botones Verificar/Corregir Cartera SAC (pestana Herramientas) y el endpoint /api/cartera se eliminan: solo funcionan si Cartera SAC esta en el mismo PC, y no lo esta (vive en el PC de oficina de Gaston), por lo que siempre mostraban No se encontro y confundian al personal. El modulo cartera_sac.py y el comando cartera-sac se conservan (uso manual). La guia deja de mencionar los botones.
- Sigue pendiente, fuera del instalador: agregar el remitente gpizarro@agenciapizarro.com a los filtros FROM del config.py de Cartera SAC en el PC de oficina de Gaston; los reportes ahora salen desde y hacia ese mismo correo.
- 97 pruebas pasan (se reemplaza la prueba del endpoint por una de regresion que verifica que el panel ya no ofrece Cartera SAC). Respaldo previo: /home/x/backups/docs-20261023/v6/.

## 30-10-2026 - Instalador Windows 0.2.2: modo preconfigurado (credenciales cifradas dentro del .exe)
- Nuevo windows/build_cliente.ps1: pide por pantalla (sin eco, sin historial) correo emisor, clave de aplicacion, usuario y clave de SIGAD, destinatarios y un codigo de instalacion; escribe un perfil temporal (se sobreescribe con ceros y se borra al terminar); lo pasa a Inno Setup por variables de entorno (PERFIL_CLIENTE, CLAVE_INSTALADOR) para que no aparezcan en la linea de comandos ni en build.log.
- instalador.iss (ramas #if Perfil): Password + Encryption=yes (cifrado nativo de Inno 6.4 o superior; si la version no lo soporta, la compilacion falla en lugar de generar un instalador en claro), el perfil viaja como archivo cifrado, se omiten las paginas de correo, SIGAD y destinatarios, se pide solo el codigo, se aplica configurar con el perfil, se ACTIVAN las tareas (programar) y se ofrece ejecutar los reportes al terminar. Salida: ReportesAutomaticosSIGAD-Setup-<version>-preconfigurado.exe. El instalador generico no cambia.
- build_cliente.ps1 verifica al final que las credenciales (clave de aplicacion, clave y usuario de SIGAD de 6 o mas caracteres) no esten en claro dentro del .exe; si estan, borra el instalador y aborta.
- PENDIENTE de verificar en la VM (no se puede probar en Linux): compilacion con Encryption, pagina de codigo, omision de paginas y activacion de tareas. Primera prueba con datos de prueba, no con credenciales reales. Respaldo previo: /home/x/backups/docs-20261023/v7/.

## 15-11-2026 - Estudio-Video (Mac Studio): caidas de Phosphene por watchdog de GPU en arranque en frio
- Sintoma: 2 de 7 renders del dia murieron a los ~6 s, en la codificacion del prompt, con SIGABRT. Crashlogs `~/Library/Logs/DiagnosticReports/python3.11-2026-11-15-134225.ips` y `-135556.ips`: `mlx::core::gpu::check_error` -> `kIOGPUCommandBufferCallbackErrorTimeout` (el watchdog de Metal mato un command buffer).
- Patron (log `~/apps/estudio-video/mcp/logs/server.log`): fallan solo los renders lanzados tras ~10 min sin uso (13:30->13:42 y 13:45->13:55); el reintento inmediato funciona (13:43 y 13:56). Contexto: el compresor de memoria tenia ~31 GB y 1,1 M de swapouts acumulados; el panel `mlx_ltx_panel.py` corria sin reiniciar desde el 02-11.
- Causa raiz (hipotesis respaldada por el patron): tras inactividad, macOS comprime o desaloja paginas del modelo; el primer trabajo en GPU tiene que traerlas de vuelta y supera el limite del watchdog. Se descarto QuickTime abierto (fallo tambien con QuickTime cerrado).
- Comportamiento de Phosphene: si un mismo tamano (duracion + calidad + formato) falla 2 veces, lo bloquea 15 min; los demas tamanos siguen disponibles.
- Procedimiento operativo: si un render muere al codificar el prompt, reintentar de inmediato (en caliente), con otro tamano si el original quedo bloqueado. Pendiente evaluar: reinicio periodico del panel de Phosphene, o un render de calentamiento corto (quick, 3 s) antes de uno estandar tras inactividad.
- Sin cambios de codigo ni de configuracion.

## 17-11-2026 - Estudio-Video: herramienta de retoque de video real (cambio de fondo y piel)
- Nueva carpeta `~/apps/estudio-video/retoque/` en el Mac Studio, con venv propio (opencv-python-headless, numpy, pyobjc-framework-Vision, pyobjc-framework-Quartz) sobre `/opt/homebrew/bin/python3.14`. El python3 del sistema (3.9) no tiene estas librerias y no se toco.
- `segmentar.py`: mascaras de persona con Apple Vision (nativo de macOS, sin modelos descargados). `componer.py`: composicion sobre fondo, retoque de piel y luz.
- Leccion: promediar mascaras entre cuadros vecinos genera caras semitransparentes en movimiento rapido; se usa la mascara de cada cuadro sola.
- Primer uso: video "Indecision" grabado por Montu para ETM2026 (`salidas/indecision_montu/`).

## 25-11-2026 - Reportes Automaticos SIGAD (Windows) v0.3.0: horarios 06:00 y 14:00 + instalador preconfigurado desde instalacion existente
- Motivo: acuerdo con Gaston Pizarro (minuta 16-11-2026): bajar de 5 a 2 envios diarios para aliviar la red de la Agencia.
- config.py: horarios L-V [06:00, 14:00] (antes 06:05, 11:05, 13:05, 15:05, 17:05). Fijos segun la version: validar() ignora los horarios guardados, asi una actualizacion sobre la v0.2.x reemplaza las tareas antiguas.
- instalador.iss: version 0.3.0 y textos de horarios (generico y preconfigurado). Guia Word: horarios y respuesta sobre PC apagado (recupera el pendiente hasta las 19:00).
- build_cliente.ps1 -DesdeInstalacion: arma el instalador preconfigurado leyendo correo, claves (Administrador de credenciales) y destinatarios de una instalacion existente en el mismo usuario de Windows; solo pide el codigo de instalacion. Nadie ve ni escribe credenciales.
- Pruebas: 98 OK en Linux + ida y vuelta del perfil. VM Windows: 0.2.2 preconfigurado instalado y desactivado, build -DesdeInstalacion OK, 0.3.0-preconfigurado instalado encima (tareas 06-00 y 14-00), desinstalado. Todo OK (Montu).
- Respaldo: /home/x/backups/reportes-sigad-win-20261125_v030/. Pendiente: instalar en el PC que defina Gaston y desinstalar del PC anterior (sesion unica SIGAD).

## 23-11 a 27-11-2026 - SPP OptiFierro (Torres Ocaranza): cierre de Fase 1
- 23-11: tras reinicio de Windows en TO y vencimiento de la contrasena de la cuenta Cubigest del SPP (cambiada por Montu en SSMS + backend/.env), recreado el backend (env_file solo se relee al recrear) y regenerada la programacion de las 3 plantas.
- 919b0b6 (24-11): resiliencia (arranque_frio.py, fuentes_estado.py, GET /api/sync/estado-fuentes, banner AlertaFuentes con mensajes neutros); grupos de estribadoras equivalentes por planta; `_canonizar_ruta` (Eura 16 = EURA 16); RUTEO_GEOMETRIA_ACTIVO=False.
- 68368ef (24-11): migracion 20261124_curvadora2.py: Curvadora 2 (802, MAQ_NRO 24) Cerrillos, todos los diametros.
- 6ba7708 (24-11): migracion 20261124_maquinas_cerrillos.py: Dobladora Manual 3 (803), VRP 2 Schnell (804), COIL 14 (805).
- 696bde1 (26-11): dia vacio (atrasados en ventana 30 dias + adelanto sin despacho); login obligatorio (ExigirSesionMiddleware, SESION_HORAS=8, corte 06:30, INTERNAL_API_TOKEN / X-Internal-Token para el scheduler); cajitas semioperativas de alto fijo 43 px; orden estable de cajitas. scrap-geovictoria 81f1514: scheduler envia X-Internal-Token.
- c7e1ce1 (27-11): cajitas por obra/viaje + diametro; CAJITA_CRITERIO = obra_diametro | obra_diametro_forma | estricto_largo; rango de largos en UI.
- 0b04530 (27-11): pata en U (forma 3, base campo b > 2500 mm -> corte + dobladora manual, alerta pata_mayor_2500); continuidad dia/noche (CONTINUIDAD_DIA_NOCHE_ACTIVA, hoy sin efecto); autoaprendizaje de duracion (tabla aprendizaje_duracion, min/pieza, clave sucursal+maquina+forma+AD/AG, mediana de las ultimas 5, GET /api/programacion/aprendizaje-duracion).
- 50145b5 (27-11 12:26): rutas del jefe de planta: tabla aprendizaje_ruta (historial, gana la ultima por sucursal+forma+AD/AG), GET /api/programacion/ruta-opciones y /rutas-aprendidas, POST /ruta-jefe (permiso editar_programacion); motor: fisica > ruta del jefe > historica, sustitucion de pasos no viables con alerta; aplicacion inmediata solo al trabajo corregido; flag RUTA_APRENDIDA_ACTIVA; UI RutaJefe.tsx en el modal de la cajita. 30 tests nuevos; banco vs 0b04530 delta 0.
- Datos (27-11): homologacion de operadores/diametros (COIL 14 / COIL 14 M Calama, CER 108, COIL 14 Cerrillos); descartados 3 ajustes de prueba.
- Respaldos BD en TO: optifierro_v2_BACKUP_2026112{3,4,6,7}_*.db (contenedor y backend/). Graphify en 50145b5 (3066 nodos).
- Informe de cierre de Fase 1 para Gustavo Godoy: Google Doc 1tCNPGU9_4yZjiWpIuoQq0I3VjNDSQ9yRQfNJW0VEMts.
- Bitacora de accesos: entradas 45 a 57.

## 30-11-2026 - Agencia Pizarro: KPI Comercial (VM windows11, .pbip) - tratos sin RUT, CSV historicos y rutas
- Hallazgo verificado con datos: Pipedrive 2024-2026 y Nuevos Prospectos 2024-2026 hacian Table.Distinct por Trato - RUT; los tratos sin RUT (641 y 751) colapsaban en 1 fila -> conteos y tasa de ganados subestimados ~40 % (5 ganados perdidos en Pipedrive).
- Cambio: paso Clave sin RUT (RUT vacio -> SIN RUT <Trato - ID>) + Table.Distinct(Table.Buffer(...)). Resultado verificado por Montu: Pipedrive 2024-2026 926 -> 1.565 filas; Nuevos Prospectos 2024-2026 1.116 -> 1.866.
- Cambio: QuoteStyle.None -> QuoteStyle.Csv en Pipedrive/Llamadas/Reuniones/Nuevos Prospectos 2024-2025 (105 filas con comas dentro de comillas se desalineaban).
- Cambio (solo VM): 11 rutas F:\Mi unidad\... -> C:\pruebas\pbix\Archivos KPI Comercial\. En el PC de Gaston se mantienen F:.
- Metodo: edicion TMDL por SSH (VM-OF) con Power BI cerrado; respaldo C:\pruebas\pbix_respaldos\KPI_Comercial_20261130_0804. Replica para Gaston: Notion seccion 7.

## 2026-11-30 16:46 — Agencia Pizarro · KPI Comercial (VM): RUT normalizado
- Tablas: Pipedrive 2024-2026, Nuevos Prospectos 2024 - 2026, Llamadas 2024 - 2026, Reuniones 2024 - 2026.
- Cambio: Origen = Table.TransformColumns(Combinado, "Trato - RUT" -> sin puntos/espacios/tab, sin guion ni digito verificador). Paso antes de "Clave sin RUT" y del Table.Distinct.
- Motivo: Pipedrive trae el RUT en 5 formatos; solo 99999999 cruza con Base Prospeccion[RUT]. Simulacion (CSV 23-10): cruces Pipedrive 2026 234 -> 275, 2024-25 15 -> 70, Llamadas 22 -> 35, Reuniones 5 -> 12. Filas esperadas: Pipedrive 2024-2026 1.565 -> 1.527; Nuevos Prospectos 1.866 -> 1.824 (fusion de duplicados por formato).
- Metodo: TMDL por SSH (VM-OF) con Power BI cerrado; respaldo C:\pruebas\pbix_respaldos\KPI_Comercial_SM_20261130_1645. Replica para Gaston: Notion seccion 7, item E.

## 2026-11-30 17:55 — Agencia Pizarro · Videos tutoriales (punto 4 de la cotización) — ENTREGABLES FINALES
- KPI SAC - Video tutorial.mp4 (13:05, 9 capítulos, 63 MB) = edicion/KPI_SAC_video_v4.mp4
- KPI Comercial - Video tutorial.mp4 (7:16, 7 capítulos, 29 MB) = edicion/KPI_Comercial_video_v1.mp4
- Ubicación: Mac Studio ~/Movies/Tutoriales/entrega_agencia_pizarro/ (aprobados por Montu).
- Pipeline (Mac): transcripción mlx-whisper large-v3-turbo (edicion/transcribir.py) → plan por capítulo con la mejor toma (plan_v2.py / plan_kc.py) → montar2.py / montar_kc.py (cortes ajustados a palabra, tarjetas de capítulo, láminas superpuestas con cámara encima, audio retrasado AV_OFFSET) → concat por filtro (sin deriva) → loudnorm −16 LUFS 2 pasadas → capítulos MP4.
- Sincronía: cámara llega ~200–224 ms tarde (efecto de fondo macOS + OBS). Se corrige en edición (AV_OFFSET 0,20–0,22 s). Medición: edicion/sync_check2.py (correlación movimiento boca vs envolvente de audio).

## 2026-11-30 17:55 — OBS: se revierte retraso de audio
- «Mic Kenwood» Sincronización: 220 ms → 0 ms. El ajuste no se aplicaba a la grabación (tomas 17:07–17:33 siguieron con −203 ms; estimador validado con retraso artificial de 300 ms).
- Corrección vigente: en la edición. Montu confirmó que KPI_SAC_video_v4 calza boca/voz.
- Fondo de cámara: macOS Efectos de video → imagen fondo_logo_claro (logo Montuschi al 38 %).
