# DOCUMENTO TÉCNICO MAESTRO


## LibreChat + RAG OP Risk + Google Workspace — serverX (act. 2026-08-25, noche)

**Qué es:** chat web (reemplazo del concepto Risko/Hermes Agent) con rol de asistente personal — Gmail/Calendar/Drive/Docs/Sheets/Slides/Tasks por persona vía OAuth, más el RAG de OP Risk. Elegido sobre AnythingLLM por ser la única de las dos con OAuth por usuario nativo. **`ia.montuschi.cl` ahora apunta a LibreChat** (antes AnythingLLM) — Pecas fue migrada también a LibreChat, tiene cuenta propia creada (`rivera.melgarejo@gmail.com`, usuario `pecas`). AnythingLLM no se eliminó, sigue corriendo solo por LAN como red de contención. `ALLOW_REGISTRATION=false` desde que el dominio quedó público.

**Dónde:** `/srv/librechat/` en serverX. 6 contenedores docker compose: `api` (LibreChat), `admin-panel`, `chat-mongodb`, `chat-meilisearch`, `vectordb`, `rag_api`, más `google-workspace-mcp` (build propio de `taylorwilsdon/google_workspace_mcp`).

**Puertos:** `192.168.1.111:3080` (chat, ahora también público en `ia.montuschi.cl` vía Cloudflare Tunnel), `:3000` (admin panel), `:8815` (google-workspace-mcp). Modelos vía llama-server Mac Studio (`:11500` Flash, `:11501` Pro).

**MCP conectados:** `risko-rag-mcp` (ya existente, `:8814`, verificado — herramienta `consultar_rag_op_risk`). `google-workspace-mcp` para rodrigo@montuschi.cl (Client ID `650446401695-f3vsnjrj73m2565c7b057qk07t4p36gi.apps.googleusercontent.com`, secret en `.env` de serverX y en `/Users/montu/Documents/OAuth_montuschi_LibreChat.md`) — registrado, **directorio de credenciales confirmado vacío, nadie completó el consentimiento real con Google todavía**. Jan (Mac Studio) también conectado al mismo servidor MCP vía `mcp-remote` (`mcp_config.json`) — comparte credenciales con LibreChat, se autoriza una sola vez para ambos.

**Cloudflare:** ingress `gauth.montuschi.cl` → `192.168.1.111:8815` (solo para el callback OAuth). Pendiente: DNS CNAME y confirmar las 2 Aplicaciones de Access (bypass en `/oauth2callback*`, allow `@montuschi.cl` en el resto) — Montu reportó estar verificándolo.

**Estado de validación:** login, risko-rag y arranque de google-workspace-mcp verificados con evidencia real (logs, no solo reporte de agente). Pendiente: autorización OAuth interactiva, workspaces "Familia"/"OP Risk", cuentas de Yerko/Chepu/Pecas. Detalle completo, decisión de arquitectura y RCA de los 10 problemas reales encontrados: ver `RISKO_LIBRECHAT_GOOGLE_WORKSPACE.md` y LOG_CAMBIOS_2026.md, entrada 2026-08-24/25.

---


## AnythingLLM — Docker multi-usuario en serverX (act. 2026-08-23, nota 2026-08-25)

**Actualización 2026-08-25:** `ia.montuschi.cl` ya NO apunta a AnythingLLM — el ingress de Cloudflare Tunnel se cambió para apuntar a LibreChat (ver entrada de arriba). AnythingLLM sigue corriendo, solo accesible por LAN/túnel SSH, como red de contención mientras se confirma la migración de Pecas a LibreChat. No se ha decidido si se retira definitivamente.

**Qué es:** capa de UI/orquestación multiusuario para chat contra LLM. Corre en serverX pero NO hace inferencia local — el backend es llama-server nativo en Mac Studio (192.168.1.102:11500, modelo Flash `qwen3-30b-a3b-flash`). No hay Ollama ni modelos locales instalados en serverX para esto.

**Dónde:** `/home/x/ws/anythingllm/docker-compose.yml` — imagen `mintplexlabs/anythingllm:latest`, contenedor `anythingllm`.

**Puertos:** publicado solo en `127.0.0.1:3001` (sin exposición LAN todavía — acceso vía SSH tunnel: `ssh -L 3001:127.0.0.1:3001 x@192.168.1.111`). Cloudflare Tunnel preparado pero NO aplicado (pendiente de autorización de Montu, ver LOG_CAMBIOS 2026-08-23).

**Storage:** bind mount local `/home/x/ws/anythingllm/storage` (NUNCA `/mnt/extra` — SQLite WAL falla en NFS).

**Decisión de conectividad:** AnythingLLM (serverX) → llama-server (Mac Studio, LAN) vía provider "Generic OpenAI", base path `http://192.168.1.102:11500/v1`, modelo `qwen3-30b-a3b-flash`.

**Usuarios:**
- `montu` — admin, acceso global.
- `pecas` — rol Default, aislada a su propio workspace ("Pecas", slug `pecas`). No ve workspaces ni historial de Montu.

**Estado de validación:** validado por CCa vía API + chat de prueba (login de ambas cuentas OK, chat end-to-end contra llama-server OK) — pendiente de confirmación visual por Montu en la UI. Detalle completo en LOG_CAMBIOS_2026.md, entrada 2026-08-23.

---


## ESTADO ACTUAL VERIFICADO (act. 2026-07-19)

**NOTA:** las secciones mas abajo en este documento (fechadas 2026-05/2026-07-02)
describen una infraestructura ANTERIOR (Rabin/Risko/Espinita sobre Gemini 2.5 Flash
en serveri3, antes de la migracion a Mac Studio + Hermes en serverX). Estan
desactualizadas y pendientes de un refresco completo. Esta seccion documenta el
estado real, verificado directamente, al 2026-07-19.

### Mac Studio M2 Max — inferencia local (act. 2026-11-15)

**Referencia canónica de acceso:** `docs/LLM_LOCALES_COMO_ACCEDER.md` — regla única: llama-server en `http://192.168.1.102:<puerto>/v1` (API OpenAI). Ollama es legado; no usar en desarrollo nuevo.

**NOTA:** esta seccion reemplaza la version anterior (2026-07-19, solo Ollama).
El stack de inferencia local crecio de 1 modelo (Ollama) a 4 modelos servidos
via llama-server, con Ollama relegado a un unico consumidor legacy pendiente
de migrar. Ver LOG_CAMBIOS_2026.md, entrada 2026-08-28, para el benchmark
completo que motivo este cambio.

#### Modelos LLM locales disponibles (Mac Studio, 192.168.1.102)

| Alias | Modelo | Puerto | LaunchAgent | Persistencia | Rol |
|---|---|---|---|---|---|
| coder-flash | Qwen3-Coder-30B-A3B-Instruct-Q4_K_M (MoE, ~3B activos) | 11503 | cl.montuschi.llama-server-coderflash.plist | RunAtLoad=false, KeepAlive=false; manual vía Model Manager (desde 2026-11-15) | Coding driver diario (validado 2026-08-28) |
| Carlitos4 | Qwen4-35B-A3B-Q4_K_M + mmproj + MTP (`~/models/qwen4/`; alias `carlitos4`, acepta `carlitos3-6`; ctx 65536); llama.cpp b12977 aislado | 11504 | cl.montuschi.llama-server-carlitos4.plist | RunAtLoad=true, KeepAlive=true — arranca al iniciar el Mac; thinking OFF (`--reasoning off`, activación: LLM_LOCALES_COMO_ACCEDER.md §4.1.D) | Conversacional general, código, tools, visión; atiende a todos los consumidores de carlitos3-6 (LibreChat Mac-Carlitos36, Dify, Hermes, Estudio de Video, Biblioteca, Nod :11514). Reemplaza a Carlitos3.6 desde 2026-12-04 |
| Carlitos3.8 | qwen3.8-27b-Q4_K_M (alias `carlitos3-8`, ctx 65536; llama.cpp b12977 desde 2026-12-04) | 11505 | cl.montuschi.llama-server-carlitos38.plist | RunAtLoad=true, KeepAlive=true — arranca al iniciar el Mac; thinking OFF por defecto (`--chat-template-kwargs {"enable_thinking":false}`, activación: LLM_LOCALES_COMO_ACCEDER.md §4.1) | Conversacional general; usado por LibreChat (Mac-Carlitos38) y Dify |

**Model Manager (app propia, 2026-10-09):** `http://192.168.1.102:8091`, código en `/Users/montu/apps/model-manager/server.py`, LaunchAgent `cl.montuschi.model-manager`. Habilita/deshabilita los modelos anteriores con `launchctl bootstrap/kickstart/bootout`. Desde 2026-11-15 "cargado" = proceso con PID vivo (antes: `launchctl list` rc=0, que daba falso positivo tras reinicio). Su lista `MODELS` define puerto y `grupo_puerto` (exclusión mutua entre modelos que comparten puerto; hoy ninguno comparte). Si se cambia el puerto de un modelo hay que actualizar: plist, `server.py`, `/srv/librechat/librechat.yaml` y el endpoint en Dify. Puertos en uso: 11503 (coder-flash, Homebrew b10280), 11504 (Carlitos4), 11505 (Carlitos3.8). 11500–11502 y 11506 quedaron libres el 2026-12-04 (Flash, Pro, Lite y VL retirados: GGUF borrados, plists `*.disabled-20261204`). **Selector de thinking** (2026-12-04): columna "Thinking" y `POST /api/thinking` — Carlitos3.8 off/on, Carlitos4 off/low/high/xhigh; reinicia el modelo si está cargado (detalle y RCA en LLM_LOCALES_COMO_ACCEDER.md §4.1). Siguiente libre por convención: 11507.

**llama-schema-proxy (2026-11-30):** proxy propio para Nod en `127.0.0.1:11514` (→ :11504, Carlitos4 desde 2026-12-04) y `127.0.0.1:11515` (→ Carlitos3.8 :11505), LaunchAgents `cl.montuschi.llama-schema-proxy-36/38`, código `/Users/montu/apps/llama-schema-proxy/proxy.py`. Quita `maxLength` > 1000 de los esquemas de tools porque llama.cpp b10280 rechaza `char{1,2000}` anidado ("failed to parse grammar"). **Desde 2026-12-04 ya no es necesario** (ambos modelos en b12977, verificado); sigue corriendo porque Nod apunta a él, retiro pendiente con Montu. Los puertos 11514/11515 son loopback y no pertenecen a la serie de modelos. Detalle: `docs/NOD_N8N.md` §5.

**Sync documentos (2026-12-03):** LaunchAgent `cl.montuschi.sync-asistente` (cada 15 min, `~/bin/sync_asistente.sh`) copia `~/Documents/Asistente` (solo texto) a `serverX:~/asistente/docs`. Ver `docs/NOD_N8N.md` §8.

**Nod (agente personal de n8n, 2026-11-30):** app de escritorio en el Mac Studio (`/Applications/Nod.app`, datos `~/.nod-desktop/`), modelos vía el proxy anterior. Ver `docs/NOD_N8N.md`.

Todos bindeados a la IP LAN 192.168.1.102 (no loopback) para que serverX y
otros dispositivos de la LAN los alcancen directo sin tunel. Motor de
inferencia: llama-server (llama.cpp), expone API compatible OpenAI
(/v1/chat/completions, /v1/models) y API nativa (/completion, con objeto
timings de rendimiento real: prompt_per_second, predicted_per_second).

**Restriccion de RAM (96GB unificada) -- CORREGIDO 2026-08-28:**

**IMPORTANTE -- metrica correcta a usar:** `ps aux` y el "unused" crudo de
`top -l 1 -s 0` SOBRESTIMAN el uso real de RAM de los procesos llama-server,
porque cuentan como RSS las paginas del archivo .gguf mapeado via mmap()
(ningun LaunchAgent usa --no-mmap), que macOS trata como cache de archivo
reclamable, no como memoria privada de la app. Confirmado con `footprint <pid>`
(el mismo mecanismo que usa Monitor de Actividad) y `vmmap --summary <pid>`:
cada proceso llama-server tiene ~17GB de region "mapped file" con 0B dirty
(paginas limpias, reclamables al instante). La metrica correcta para juzgar
salud de RAM es `memory_pressure` o el desglose de Monitor de Actividad
("Memoria residente" + "Comprimido"), NUNCA el RSS crudo de `ps aux` ni el
"unused" de `top` para estos procesos. Es el mismo fenomeno ya documentado
el 2026-08-26 con Pro/gpt-oss (ver seccion gpt-oss-20b en
MODELOS_CONVERSACIONALES_CANDIDATOS.md, parrafo "RAM medida (no proyectada)").

Footprint real medido (via `footprint <pid>`, no RSS de `ps`) con Flash +
coder-flash simultaneos (modo-flash): ~6.1GB por proceso (~12GB total para
los 2 modelos de 30B), memory_pressure ~40% libre real, Presion de Memoria
verde en Monitor de Actividad (confirmado 2026-08-28 por CCa).

Los numeros de "Flash + Pro" (113-563MB libres) y "Solo Pro" (452-563MB
libres) documentados originalmente hoy usaban la metrica cruda enganosa y
NO fueron re-verificados con footprint/memory_pressure -- quedan marcados
como pendientes de re-medicion, no confirmados como sanos ni como criticos.

#### Formas de conexion disponibles a los modelos locales

- **llama-server (llama.cpp):** motor usado por los 4 modelos de la tabla de
  arriba. API OpenAI-compatible + API nativa con timings. Via principal
  desde 2026-08.
- **Ollama: DADO DE BAJA 2026-11-15.** Desinstalado del Mac Studio (brew uninstall + `~/.ollama` borrado, 28 GB; respaldo de Modelfiles y plists en `~/backups/ollama_retirado_20261115/`). Consumidores migrados a Carlitos3.6, incluido el Estudio de Video. Detalle: `LLM_LOCALES_COMO_ACCEDER.md` §7.
- **Jan.app (Mac Studio, cliente de escritorio):** consume Flash y Ollama via
  providers propios (llama_server_local, ollama_local).
- **Pi coding agent (Carlitos):** wrapper que consume llama-server via
  providers en ~/.pi/agent/models.json. Providers activos: llama-local
  (-> Pro, 11501), coder-flash (-> coder-flash, 11503), llama-test-2
  (metadata desactualizada, apunta al puerto de Lite pero el nombre dice
  "Devstral" -- limpieza pendiente, backlog ya conocido).
- **LibreChat (serverX, ia.montuschi.cl):** consume los 4 modelos via
  endpoints custom (Mac-Flash, Mac-Pro, Mac-GPTOSS, Mac-CoderFlash) apuntando
  directo a las URLs LAN de llama-server.

#### Modos de operacion (reemplazan modo-normal / modo-carlitos, 2026-08-28)

**⚠️ SUPERSEDIDO 2026-11-15:** la carga de modelos se gestiona desde el Model Manager (:8091); los scripts `modo-*` de ~/bin no conocen Carlitos3.6/3.8 ni VL. Se conserva como historia.

RAM insuficiente para tener los 4 modelos arriba a la vez -- se definieron 3
modos exclusivos, cada uno sube 2 y baja los otros 2. Scripts en ~/bin/,
mismo patron de idempotencia/verificacion de salud que los modos anteriores
(bootout/bootstrap/kickstart + polling a /v1/models).

| Modo | Sube | Baja | Uso | Carlitos a usar |
|---|---|---|---|---|
| modo-flash | Flash (11500) + coder-flash (11503) | Pro + Lite | Default / uso diario | CarlitosCoderFlash |
| modo-coder | Pro (11501) + Lite (11502) | Flash + coder-flash | Tareas de coding realmente dificiles | Carlitos (el original, apunta a Pro) |
| modo-chat | Flash (11500) + Lite (11502) | Pro + coder-flash | Conversacional/RAG puro, sin modelo de coding cargado | N/A |

modo-normal y modo-carlitos quedaron deprecados (renombrados a .bak en
~/bin/) -- no manejaban Lite ni coder-flash, quedaron incompletos frente al
stack de 4 modelos actual.

#### Decision de arquitectura 2026-08-28: coder-flash como driver diario

Benchmark completo (18 pruebas cortas + sesion larga de 7 turnos con
verificacion via API publica) mostro fiabilidad equivalente entre coder-flash
y Pro en tareas acotadas/mecanicas (el rol real de Carlitos), con coder-flash
~1.6x mas rapido en generacion (86 vs 53 tok/s promedio) y con mejor margen
de RAM para convivir con Flash+Lite simultaneos. Bajo sesiones largas con
requisitos acumulativos, ambos modelos produjeron un bug real distinto (ya
corregidos en el ejercicio de benchmark, no aplica a produccion real) --
conclusion: ningun modelo local exime de verificacion de cierre en tareas
largas, independiente de cual se use. Detalle completo en LOG_CAMBIOS_2026.md,
entrada 2026-08-28.

### Estudio-Video (EV) — video local desde texto (act. 2026-11-15)
- Ubicacion: `~/apps/estudio-video/` en el Mac Studio. Componentes: `phosphene/` (generador de video LTX sobre MLX, panel `src/mlx_ltx_panel.py`, salidas en `phosphene/src/mlx_outputs/`), `post-app/` (postproduccion: musica, locucion, subtitulos; log `post-app/logs/post-app.log`), `mcp/` (servidor MCP que opera el estudio desde Claude; log `mcp/logs/server.log`), `bin/ev-ffmpeg` (ffmpeg propio del estudio), `salidas/` (trabajos editados por proyecto).
- Herramientas MCP principales: `video_generar` (prompt, segundos 3-12, calidad quick/standard, formato 16:9 o 9:16, semilla, imagen para imagen-a-video), `video_estado`, `receta_completa`, `proyecto_*`, `subtitulos_*`, `musica_generar`, `exportar`.
- Calidades: quick = 640x448 (~1,5-2,5 min por 8 s, borrador con deformaciones en movimiento rapido); standard = 1280x704 (~8-9 min por 8-9 s). En 9:16 se invierten las dimensiones.
- Riesgo conocido: caida por watchdog de GPU en el primer render tras ~10 min de inactividad; reintentar en caliente. Ver LOG_CAMBIOS 15-11-2026.
- Leccion 1 (15-11-2026): una semilla probada en quick NO reproduce la misma escena en standard (otra resolucion = otro resultado). Iterar coreografia en quick sirve para afinar el prompt, no para fijar la toma.
- Retoque de video real (desde 17-11-2026): `~/apps/estudio-video/retoque/` (venv propio `.venv`, Python 3.14 de Homebrew, opencv + pyobjc Vision). `segmentar.py` recorta personas cuadro a cuadro con Apple Vision (VNGeneratePersonSegmentationRequest, calidad accurate; ~0,06 s por cuadro 1080p). `componer.py` pone a la persona sobre un fondo desenfocado, suaviza la piel (deteccion YCrCb + filtro bilateral), ajusta luz y color e integra el borde. No usa GPU de Phosphene. No cambia ropa ni identidad.
- Leccion 2 (15-11-2026): acciones compuestas en una sola toma ("sale y vuelve a entrar") producen clones del personaje. Metodo que funciono: tomas simples de una accion cada una, encadenadas por imagen-a-video (cada toma parte del ultimo cuadro de la anterior), reforzando en el prompt "he is the only person in the scene"; espejar (hflip) una toma para obtener la accion simetrica; montaje final con `bin/ev-ffmpeg`. Ejemplo: `salidas/indecision/` (video ETM2026 "Indecision").

### Pistólogo — separación de pistas (Mac Studio, :8600) (act. 2026-11-28)

App propia para quitar un instrumento (por defecto el bajo) de temas subidos o descargados de YouTube (video o playlist) y generar el MP3 "(sin bajo)" para practicar. Estado: operativo, **nativo en el Mac Studio** (no en Docker; el diseño original preveía un contenedor en serverX, que no existe).

| Ítem | Valor |
|---|---|
| URL | `http://192.168.1.102:8600/` (solo LAN) |
| Código | `/Users/montu/pistologo/app/main.py` (FastAPI) + `app/static/`; salidas en `app/outputs/` |
| Servicio | LaunchAgent `cl.montuschi.pistologo` (uvicorn 0.0.0.0:8600, RunAtLoad + KeepAlive); log `~/pistologo/pistologo.log` |
| Entorno | `~/pistologo/venv` (Python 3.14.7), demucs 4.0.1 (modelo `htdemucs`), torch 2.13, ffmpeg de Homebrew |
| YouTube | yt-dlp 2026.11.23 + yt-dlp-ejs 0.8.0; runtime JS = node (`/opt/homebrew/bin/node`) vía `js_runtimes` en los `ydl_opts` |
| Endpoints | `/playlist-info?url=`, `POST /process-playlist` (`items`, `model`, `remove_stem`), `/playlist-status/<job_id>`, `/download/<archivo>` |

**Mantención:** si vuelve `HTTP Error 403` o `No supported JavaScript runtime`, actualizar primero: `~/pistologo/venv/bin/pip install -U "yt-dlp[default]"` y reiniciar con `launchctl kickstart -k gui/$(id -u)/cl.montuschi.pistologo`.

### Pistólogo — separación de pistas (Mac Studio, :8600) (act. 2026-11-28)

App propia para quitar un instrumento (por defecto el bajo) de temas subidos o descargados de YouTube (video o playlist) y generar el MP3 "(sin bajo)" para practicar. Estado: operativo, **nativo en el Mac Studio** (no en Docker; el diseño original preveía un contenedor en serverX, que no existe).

| Ítem | Valor |
|---|---|
| URL | `http://192.168.1.102:8600/` (solo LAN) |
| Código | `/Users/montu/pistologo/app/main.py` (FastAPI) + `app/static/`; salidas en `app/outputs/` |
| Servicio | LaunchAgent `cl.montuschi.pistologo` (uvicorn 0.0.0.0:8600, RunAtLoad + KeepAlive); log `~/pistologo/pistologo.log` |
| Entorno | `~/pistologo/venv` (Python 3.14.7), demucs 4.0.1 (modelo `htdemucs`), torch 2.13, ffmpeg de Homebrew |
| YouTube | yt-dlp 2026.11.23 + yt-dlp-ejs 0.8.0; runtime JS = node (`/opt/homebrew/bin/node`) vía `js_runtimes` en los `ydl_opts` |
| Endpoints | `/playlist-info?url=`, `POST /process-playlist` (`items`, `model`, `remove_stem`), `/playlist-status/<job_id>`, `/download/<archivo>` |

**Mantención:** si vuelve `HTTP Error 403` o `No supported JavaScript runtime`, actualizar primero: `~/pistologo/venv/bin/pip install -U "yt-dlp[default]"` y reiniciar con `launchctl kickstart -k gui/$(id -u)/cl.montuschi.pistologo`.

### Grabación multicámara (OBS) — Mac Studio (act. 2026-11-26)

- **OBS Studio 33.0.3** (Homebrew cask) con **obs-websocket** en :4455 (autenticado; escucha en todas las interfaces, pendiente restringir a localhost).
- **obs-mcp 0.2.0** (`~/.local/bin/obs-mcp`, uv, Python 3.12, **pin `mcp<2` obligatorio**) registrado como `obs` en Claude Desktop; helper stdio `~/.local/bin/obscall`.
- Perfil: 3840×2160@60, modo Simple, `apple_h264` HW, 4 pistas de audio, salida `~/Movies/EstudioBajo`.
- Escena "Estudio Bajo": iPhone 12 Pro Max por cable + webcam USB (UVC, máx. 1080p30) en grilla; Scarlett 2i2 (pista 2), mic Trust GXT 232 (pista 3), audio de GarageBand (pista 4).
- Webcam USB debe quedar conectada: sin cámara física, Continuity Camera inalámbrica no aparece en Mac Studio (bug Tahoe).
- Documento del proyecto: `docs/GRABACION_MULTICAMARA_OBS.md`.

### Agentes Hermes (Rabin, Risko) — estado verificado 2026-07-19

**⚠️ SUPERSEDIDO 2026-08-21/22:** modelo primario, fallback y delegación migrados de Ollama a Flash/Pro (llama-server, Mac Studio). Ver seccion "Migracion Flash+Pro (split)..." mas abajo para el estado real actual — esta tabla ya no refleja la configuracion vigente.

| Agente | HERMES_HOME | Modelo primario | Servicio systemd |
|---|---|---|---|
| Rabin | /home/x/.hermes | qwen3.6:35b-a3b | hermes-gateway.service |
| Risko | /home/x/.hermes/profiles/risko | qwen3.6:35b-a3b | hermes-risko.service |

Ambos con reasoning_effort vacio (deshabilitado — ver LOG_CAMBIOS 2026-07-19 para
el porque). SOUL de ambos incluye guardrail anti-voseo (chileno obligatorio, sin
formas rioplatenses) y guardrail anti-alucinacion de auto-descripcion (deben
responder con datos verificados sobre su modelo/infraestructura, nunca inventar).

**Regla critica:** Risko DEBE vivir bajo /home/x/.hermes/profiles/<nombre> (perfil
nativo de Hermes). Si se crea una instancia nueva de Hermes en un directorio
hermano (ej. /home/x/.hermes-otro), Hermes reescribe el unit file de
hermes-gateway.service en cada arranque de esa instancia, causando caidas en
cascada. Backup de la migracion de Risko conservado en
/home/x/hermes-risko-backup-pre-migracion.tar.gz (no eliminar sin autorizacion).

### Agente Carlitos y agentes dev-* (Claude Code, subagentes locales)

Invocacion real: alias de shell en ~/.zshrc (ANTHROPIC_BASE_URL apuntando a
Ollama local + --model + --dangerously-skip-permissions), NO el mecanismo de
subagentes nativo de Claude Code (subagent_type via Task tool) — se confirmo
el 2026-07-19 que los archivos en ~/.claude/agents/*.md no estan registrados
como subagent_type invocable en sesiones -p no interactivas.

**Aurora especificamente:** el archivo ~/.claude/agents/aurora.md NO es el
harness real. El harness real es ~/.claude/aurora-sp.md, cargado via
--system-prompt-file en el alias `Aurora` de .zshrc.

### CLAUDE.md global (Mac Studio, ~/.claude/CLAUDE.md)

Reducido de 72 a ~60 lineas (2026-07-19): removidas referencias a serveri3
como host de Hermes (ya no aplica) y bloques especificos de proyecto
(OptiFierro V2, Visual-Voice) — movidos a CLAUDE.md por proyecto. Ver
LOG_CAMBIOS para el detalle completo de que se reorganizo.

### Discrepancias pendientes de verificacion formal

- Version exacta de Hermes Agent instalada: ~~documentada historicamente como
  v0.14.0, indicio de v0.18.2 real (posible auto-update). No confirmado con
  pip show en esta sesion.~~ **RESUELTO 2026-07-30:** confirmada v0.19.0
  (2026.7.20) "The Quicksilver Release" via pip show y `hermes --version`.
  El salto de v0.14.0 → v0.18.2 → v0.19.0 tuvo un auto-update intermedio
  (v0.14.0 → v0.18.2) que nunca quedo registrado en LOG_CAMBIOS_2026.md —
  gap de trazabilidad a tener presente hacia adelante.
- Todas las secciones de este documento fechadas antes de 2026-07-16 describen
  la infraestructura previa a la migracion a Mac Studio y deben tratarse como
  historicas, no como estado actual, hasta que se haga un refresco completo.

---


## Mi Infraestructura TI

**Fecha de actualización:** 2 de mayo de 2026

---

# 1. Identidad y Direccionamiento Interno

## Servidores Principales

### serverX

- IP fija LAN: **192.168.1.111**
- Acceso SSH: `ssh x@192.168.1.111`
- Rol: Nodo principal de cómputo (IA + Procesos Nativos) **y** estación desktop diaria (KDE Plasma activo).
- Sistema Operativo: **Ubuntu Server 24.04.4 LTS + KDE Plasma**

### serveri3

- IP fija LAN: **192.168.1.211**
- Acceso SSH: `ssh i3@192.168.1.211`
- Rol: Gateway único hacia Internet (**Cloudflare Tunnel**), **Pi-hole**, Web pública y servicios 24/7.
- Sistema Operativo: **Ubuntu 24.04.4 LTS**

Arquitectura de entrada:

```
Internet → Cloudflare → serveri3 → (servicios locales en i3) + (derivación interna hacia serverX cuando aplica)
```

**Regla de seguridad:** serverX **NO** expone puertos directamente a Internet (el acceso público ocurre por Cloudflare vía serveri3).

---

# 2. SERVERX – Nodo de Cómputo Intensivo y Desarrollo

## 2.1 Rol Estratégico

- Ollama (LLMs locales)
- Pegas V2
- Visual-Voice
- Portainer
- Desarrollo continuo
- Uso como workstation diaria
- NoMachine Server (Escritorio Remoto KDE virtual desde MacBook)
- CutX (stem separation de audio)
## Cliente RDP — serverX (KDE Plasma)
- Herramienta activa: KRDC (cliente RDP nativo KDE)
- Instalación: sudo apt install krdc
- Reemplaza a: Remmina (deprecado en este entorno)
- Motivo: Remmina crasheaba al redimensionar ventana (conflicto GTK/KWin).
  Fix GDK_BACKEND=x11 fue insuficiente.
- Destino principal: servidor TO (Windows 11 Pro, cliente Torres Ocaranza)
- Protocolo: RDP
- Fecha: 2026-03-20

**Nivel de criticidad:** Muy Alto

---

## 2.2 Infraestructura Docker (Estado Abril 2026)

### Contenedores Activos (resumen)

| Contenedor    | Imagen                  | Puerto Expuesto | Notas                                                                 |
| ------------- | ----------------------- | --------------- | --------------------------------------------------------------------- |
| ollama        | ollama/ollama:latest    | 11434           | GPU: runtime nvidia. Compose en /srv/ollama/.                         |
| pegas_v2      | pegas-v2:latest         | 8000            | Compose: /home/x/dev/pegas_v2/.                                       |
| visual-voice  | visual-voice-visualvoice:latest | 8502    | Compose: /home/x/visual-voice/. BD persistente en ./data          |
| portainer     | portainer-ce            | 9000 / 9443     | UI: 192.168.1.111:9000                                                |

> **Nota (act. 2026-04):** Reinstalación completa del sistema. Se han eliminado permanentemente: open-webui, n8n, sim-studio x3, superagenda x3, openclaw, geovictoria_api. El stack SuperAgente se encuentra temporalmente fuera de servicio.

> Nota: `OptiFierro V1` (contenedores `optifierro_app` y `optifierro_db`) ha sido deprecado y eliminado de la infraestructura Docker.

### eta-tracking — Reportes SIGAD y seguimiento de contenedores (Agencia de Aduanas Gastón Pizarro) (act. 2026-10-22)

- **Qué es:** sistema de Montuschi Consultores para la Agencia de Aduanas de Pecas: 3 reportes automáticos extraídos de SIGAD con Playwright (Tracking ETA, ParaFM, Operaciones x Estado), cascada de scrapers de navieras (PIL, Yang Ming, Evergreen, ONE, COSCO) más manifiesto de Aduana, y web FastAPI en `https://eta.montuschi.cl`.
- **Contenedor:** `eta-tracking` (imagen `eta-tracking-eta-tracking`, base `mcr.microsoft.com/playwright/python:v1.62.0-noble`), puerto `127.0.0.1:8701→8701` (solo loopback), `restart: unless-stopped`, **`init: true`** desde 2026-10-22 (tini como PID 1; evita zombis de Chromium).
- **Compose:** `/srv/eta-tracking/docker-compose.yml`. Cambios de compose: `cd /srv/eta-tracking && docker compose up -d`. El código está montado completo: basta `docker restart eta-tracking` para recargar `app.py`.
- **Montajes:** `/srv/eta-tracking` (código y estado, rw), `/srv/eta-tracking/.env` (solo lectura, credenciales), `/srv/mail-service` (token OAuth Gmail, rw).
- **Timers systemd (host):** Lun–Vie 06:05, 11:05, 13:05, 15:05 y 17:05 (America/Santiago): `sigad-extraccion-diaria` (Tracking ETA, `run_sigad.py`), `sigad-operaciones-estado` (`run_operaciones.py`), `sigad-parafm` (`run_parafm.py`), todos con `docker exec eta-tracking python3 ...`. `eta-tracking.service` (uvicorn directo) deshabilitado.
- **SIGAD:** una sola sesión por usuario; candado `/srv/eta-tracking/.sigad_session.lock` (se libera entre reintentos); login con Firefox, scrapers con Chromium. Usuario actual desde el 2026-10-23 15:09: cuenta personal de Gastón (`gpk`), cambio transitorio; riesgo: si Gastón entra a SIGAD con ese usuario durante una corrida, uno de los dos queda fuera. Credenciales de la prueba en la bóveda `/home/x/.vault/sigad-gaston/`. Se pidió un usuario exclusivo para el robot.
- **Correo (2026-10-22):** Gmail API OAuth2 desde `rodrigo@montuschi.cl` (`mail_gmail.py`). Migración pendiente a SMTP autenticado `descargasigad@agenciapizarro.cl` (`mail.agenciapizarro.cl`, 587/465; variables `SMTP_*` ya en `.env`, sin uso). Destinatarios: ParaFM y Operaciones: a.rivera@ (Pecas) y gpizarro@ (Gastón) en Para, Montu en Cc; Tracking: a.rivera@ y v.abrigo@ en Para, Montu en Cc; avisos de falla: Montu.
- **Contrato de salida:** la automatización Cartera SAC (PC de Gastón) identifica los reportes por remitente y asunto; no cambiar remitente, asuntos ni adjuntos sin avisar.
- **Documentación:** `/home/x/ETA_APP_ESTADO.md` (contenerización 2026-09-13; fuera de `docs/`), `/srv/eta-tracking/LEEME_PECAS.md`, `docs/pecas/CAMBIOS_PECAS.md`, `docs/pecas/bitacora_pecas.md` y la entrada 2026-10-22 de `LOG_CAMBIOS_2026.md`.

---

## 2.3 Gestión Docker — Portainer Multi-Host (act. 2026-04-04)

### Portainer (serverX — host local)
- **UI:** http://**192.168.1.111**:9000
- **Usuario admin:** `admin` — la credencial vive en la bóveda (`/home/x/.vault/portainer/`); no se documenta en este archivo.
- **Versión:** Community Edition 2.33.5 LTS
- **Environment local "serverX":** registrado vía socket `/var/run/docker.sock`

### Portainer Agent (serveri3)
- **Contenedor:** `portainer_agent`
- **Imagen:** `portainer/agent:latest` (v2.39.1)
- **Puerto:** `9001` (HTTPS, TLSSkipVerify=true)
- **Compose:** `/srv/portainer-agent/docker-compose.yml`
- **Environment registrado en Portainer como:** "serveri3" (Id=2, Status=Up)
- **URL:** `tcp://192.168.1.211:9001`
- **Fecha instalación:** 2026-04-04

### Resultado
- Ambos hosts gestionables desde UI web unificada en http://**192.168.1.111**:9000
- Control centralizado (On/Off) de contenedores sin CLI desde cualquier navegador.

---

## 2.4 Redes Docker Activas

- ai-net
- ia-net
- superagente_default
- sim-with-ollama_default
- pegas-net
- n8n_default
- portainer_default
- openwebui_knowledge_default
- web_default
- cutx-bridge (creada para CutX, driver bridge con NAT, permite salida a internet desde el contenedor)

> Nota: La red `optifierro_optifierro-net` fue eliminada tras la migración a V2.

---

## 2.5 Volúmenes Persistentes

- n8n_data
- ollama_models
- open-webui
- openwebui_data
- portainer_portainer_data
- qdrant_data
- sim-with-ollama_postgres_data
- superagente_qdrant_data

Persistencia desacoplada de contenedores.

---

## 2.6 Matriz de puertos (publicados vs internos)

> Objetivo: dejar explícito qué está “hacia LAN” y qué está “solo dentro de Docker / localhost”.

### 2.6.1 Servicios Nativos en Host (No-Docker)
| Servicio | Proceso | Puerto Publicado (LAN) | Vectores de Acceso |
| :--- | :--- | :--- | :--- |
| OptiFierro V2 | `streamlit run app.py` | `0.0.0.0:8503` | **Público:** `https://optifierro.montuschi.cl`<br>**VPN:** `http://10.212.134.171:8503` |
| NoMachine Server | `nxserver` (systemd) | `0.0.0.0:4000` | **LAN only:** `192.168.1.111:4000` — NO expuesto a internet |

### 2.6.2 Puertos Docker publicados en serverX (LAN)

| Servicio      | Contenedor    | Publicación           |
| ------------- | ------------- | --------------------- |
| Ollama        | ollama        | `0.0.0.0:11434→11434` |
| Pegas V2      | pegas_v2      | `0.0.0.0:8000→8000`   |
| Visual-Voice  | visual-voice  | `0.0.0.0:8502→8000`   |
| Portainer     | portainer     | `0.0.0.0:9000→9000`   |
| n8n           | n8n (+ n8n-postgres interno) | `192.168.1.111:5678→5678` (LAN only, act. 2026-11-30) |
| WAHA (WhatsApp línea 2) | waha (red n8n_default) | `127.0.0.1:3010→3000` (solo localhost, act. 2026-12-03) |

> Nota: Los servicios de OptiFierro V1 (App, DB, Adminer) en puertos `8000`, `8501`, `5433` y `8085` están deprecados.

---

## 2.7 Diagramas Docker por proyecto/red (Mermaid)

### 2.7.1 Stack IA (Open WebUI ↔ Ollama) — `ia-net`

```mermaid
flowchart LR
  subgraph X[serverX 192.168.1.111]
    subgraph IANET[ia-net]
      OW[open-webui
:3000]
      OL[ollama
:11434]
      OW -->|API local| OL
    end
  end
```

### 2.7.2 Stack SuperAgente — `superagente_default`
```mermaid
flowchart TB
  subgraph X[serverX 192.168.1.111]
    subgraph SAGNET[superagente_default]
      WEB[superagente-web
:18080]
      API[superagente-api
:18000]
      ORC[superagente-orchestrator
:18100]
      QD[(qdrant / superagente-qdrant
internal 6333-6334)]

      WEB --> API
      ORC --> QD
      API --> QD
    end
  end
```

### 2.7.3 Stack SIM — `sim-with-ollama_default`
```mermaid
flowchart TB
  subgraph X[serverX 192.168.1.111]
    subgraph SIMNET[sim-with-ollama_default]
      SIMW[simstudio
:3100]
      SIMRT[realtime
:3002]
      SIMDB[(pgvector
:5432)]

      SIMW --> SIMDB
      SIMRT --> SIMDB
    end
  end
```

> Nota: El diagrama para `Stack OptiFierro` fue eliminado por migración a V2 (No-Docker).

### 2.7.4 Stack Pegas — `pegas-net`

```mermaid
flowchart LR
  subgraph X[serverX 192.168.1.111]
    subgraph PEGNET[pegas-net]
      PW[pegas_v2
:8000]
    end
  end
```

### 2.7.5 n8n — `n8n_default` (reinstalado 2026-11-30)

Stack en `/home/x/apps/n8n` (compose.yml + .env). Detalle y operación: `docs/NOD_N8N.md` §3.

```mermaid
flowchart LR
  subgraph X[serverX 192.168.1.111]
    subgraph N8NNET[n8n_default]
      N8N[n8n 2.49.8
:5678 LAN]
      PG[(n8n-postgres
postgres:16-alpine)]
      V[(./data + ./db + ./files
bind mounts)]
      N8N --> PG
      N8N --- V
      PG --- V
    end
  end
```

### 2.7.6 Portainer — `portainer_default`

```mermaid
flowchart LR
  subgraph X[serverX 192.168.1.111]
    subgraph PNET[portainer_default]
      P[portainer
:9000/9443]
      PV[(portainer_data
volume)]
      P --- PV
    end
  end
```

---

## 2.8 Inventario de Archivos OptiFierro V2
| Archivo | Descripción |
| :--- | :--- |
| `app.py` | Orquestador y Login. |
| `seccion_1.py` a `seccion_8.py` | Módulos de cada pestaña. |
| `data_mock.py` | Generador de datos. |
| `utils.py` | Estilos y funciones NLP. |
| `Maestro_operadores_maquinas.xlsx` | Fuente de datos maestros de planta. |

---

## 2.9 NoMachine Server (Acceso Escritorio Remoto)
- **NoMachine 8.20.1** (server) — operativo ✅
  - Protocolo: NX sobre SSH, puerto 4000
  - Display: virtual (sin display manager activo), instanciado bajo demanda al conectar
  - Desktop: KDE Plasma 5.27 (startplasma-x11)
  - Xwrapper: allowed_users=anybody, needs_root_rights=yes
  - dbus-x11: instalado ✅
  - xvfb.service: deshabilitado (conflictaba con NoMachine)
  - Cliente: **NoMachine 9.8.2 en Mac Studio (192.168.1.102)** — instalado 2026-07-12 vía `brew install --cask nomachine`
- **Versión servidor:** 8.20.1 / **Versión cliente:** 9.8.2 (compatibles vía protocolo NX)
- **Puerto:** 4000 (protocolo NX)
- **Servicio systemd:** `nxserver.service` (enabled, arranca con el sistema)
- **Config:** `/usr/NX/etc/node.cfg`
  - Parámetro clave: `DefaultDesktopCommand "/usr/bin/startplasma-x11"`
- **Uso:** Sesión KDE Plasma virtual desde Mac Studio. serverX corre headless; el Mac actúa como motor gráfico.
- **Resolución activa:** 2560x1440 (panel físico del Mac Studio, 144Hz irrelevante para NX)
  - ⚠️ **Gotcha confirmado (2026-07-12):** si se conecta en modo ventana (no fullscreen), NoMachine negocia la resolución del display virtual en base al tamaño de la ventana del cliente con el chrome de macOS descontado, NO al monitor físico — resultó en 2560x1320 (120px menos) hasta pasar a fullscreen (`Ctrl+Cmd+F`). **Conectar siempre en fullscreen** para resolución nativa correcta.
- **Cliente macOS:** NoMachine 9.8.2 para macOS Apple Silicon (Mac Studio)
- **Acceso:** Solo LAN — `192.168.1.111:4000`. No expuesto a internet ni por Cloudflare Tunnel.
- **GPU host (AMD Radeon HD 8570, Oland/GCN 1.0):** driver `amdgpu` cargado, VA-API decode disponible (mesa-va-drivers) pero **sin VCE (sin encode por hardware)**. Esto descarta Sunshine/Moonlight como alternativa viable en este host — NoMachine (protocolo NX, no depende de encode HW) se mantiene como la solución correcta dado el hardware disponible.
- **GPU VM (P104-100):** aislada en vfio-pci, cedida a VM windows11 — sin tocar, sin conflicto con esta implementación.
- **Latencia:** aceptable en LAN para uso de IDE/terminal/browser (validado 2026-07-12).
- **Notas operativas:**
  - Si serverX está **headless**: NoMachine levanta sesión KDE virtual directamente.
  - Si serverX tiene **KDE activo en monitor físico**: NoMachine ofrece conectarse a la sesión física o crear una virtual — usar siempre "nueva sesión virtual".
- **Pendiente (sin implementar, requiere decisión):** acceso externo fuera de LAN. Opciones evaluadas: SSH tunnel vía `ssh.montuschi.cl` (ya funcional), Cloudflare Spectrum (requiere plan Enterprise, descartado), WireGuard/Tailscale. Restricción dura: **nunca abrir puerto 4000 en el router** (ISP GTD sin apertura de puertos).

---


## 2.14 Virtualización KVM — VM windows11

### Stack de Virtualización (serverX)
- Hipervisor: KVM/QEMU + libvirt
- Gestión: virsh vía `virsh -c qemu:///system` — usuario `x` pertenece de forma
  permanente al grupo `libvirt`, NO requiere sudo para operar VMs.
- Red virtual: default (virbr0, 192.168.122.0/24, NAT)

### VM: windows11
- Nombre virsh: windows11
- OS: Windows 11 Pro — instalación 2026-07-02 (reemplaza builds de abril/mayo,
  perdidas por falla de SSD del sistema host)
- Nombre de PC (dentro de Windows): WindowsVM
- vCPU: 8 / RAM: 16 GB
- Disco: /dev/sdb (Kingston SA400S3, raw block device, no qcow2)
- IP interna VM: 192.168.122.210 (red NAT libvirt, MAC 52:54:00:79:1a:c1)
- Usuario local Windows: montu
- Teclado: Español (España) ISO — OBLIGATORIO, no Latinoamericano
  (hardware físico Logitech K380 es layout España; usar LatAm rompe
  el mapeo de \, @, - vía VNC)
- Firmware: UEFI + TPM 2.0 emulado (swtpm)
- Graphics VNC: puerto 5900, listen 127.0.0.1 (NO expuesto a LAN por diseño)
- Estado por defecto: apagada (on_poweroff libvirt default = destroy,
  se apaga sola al hacer shutdown desde dentro de Windows)
- Comando inicio: virsh -c qemu:///system start windows11
- Comando apagado: virsh -c qemu:///system shutdown windows11
- Comando estado: virsh -c qemu:///system domstate windows11

### Acceso visual (instalación/mantención — NO uso diario)
- Cliente: RealVNC Viewer.app (macOS) — Screen Sharing.app nativo de macOS
  es INCOMPATIBLE con el handshake VNC de QEMU (se cuelga en prompt de
  password aunque el server no tenga auth configurada). No usar.
- Acceso: túnel SSH obligatorio (VNC no expuesto a LAN):
  ssh -L 5900:127.0.0.1:5900 x@192.168.1.111
  luego RealVNC Viewer → 127.0.0.1:5900
- Este estándar aplica a cualquier VM KVM/QEMU futura en serverX o TO.

### Acceso RDP (uso diario — recomendado)
- Escritorio remoto habilitado dentro de Windows (Configuración → Sistema →
  Escritorio remoto → Activado)
- Acceso desde LAN/Mac: 192.168.1.111:3389
- Método: socat port-forward, SIN sudo (puerto 3389 no privilegiado para bind local)
  Comando: socat TCP-LISTEN:3389,fork,reuseaddr TCP:192.168.122.210:3389
- Persistencia: crontab de usuario `x` en serverX, entrada @reboot
  (reemplaza el rdp-forward.service systemd de abril 2026, perdido en
  falla de SSD — este método no depende de sudo ni de /etc/systemd/system)
- Cliente recomendado: Windows App (macOS) — conexión PC: 192.168.1.111:3389,
  usuario: montu
- Validado end-to-end 2026-07-02: nc -zv 192.168.122.210 3389 (interno) y
  nc -zv 127.0.0.1 3389 (forward) exitosos; conexión real por Windows App
  confirmada por el usuario.

### Acceso SSH — canal operativo de Claude (act. 2026-11-30)
- OpenSSH Server activo en la VM (puerto 22). Forward en serverX: socat (root)
  `TCP-LISTEN:2222,fork,reuseaddr TCP:192.168.122.210:22` (persistencia no verificada).
- Desde el Mac Studio: alias `VM-OF` en ~/.ssh/config (192.168.1.111:2222, user montu,
  key ~/.ssh/id_vm_windows, IdentitiesOnly yes). Entra sin contraseña.
- Shell por defecto de OpenSSH = cmd.exe → rompe `|` y comillas. Estándar:
  `B=$(iconv -f UTF-8 -t UTF-16LE script.ps1 | base64); ssh VM-OF "powershell -NoProfile -EncodedCommand $B"`
- Copiar carpetas a la Mac: `ssh VM-OF "tar -cf - -C C:\ruta carpeta" > snap.tar` (tar.exe de Windows).
  Binario suelto: `ssh VM-OF "type \"C:\ruta\archivo\"" > archivo`.
- Claude opera la VM con Desktop Commander del Mac → ssh VM-OF. El Desktop Commander del
  Claude Desktop de la VM está sano, pero solo sirve a chats abiertos dentro de la VM.
- Sin qemu-guest-agent: la IP se obtiene con `virsh domifaddr windows11 --source lease`.
- Archivos de trabajo Agencia Pizarro: C:\pruebas\pbix\ (KPI SAC.pbip + .SemanticModel/.Report,
  KPI SAC.pbix, KPI Comercial.pbix, Archivos KPI SAC\, Archivos KPI Comercial\).

### Automatización toggle encendido/apagado (MacBook)
- App: /Applications/Windows 11.app (Automator, workflow sin cambios)
- Script: /Users/montu/vm-windows11.sh
- Lógica: detecta estado vía domstate, diálogo de confirmación, ejecuta
  start/shutdown según corresponda
- Fix 2026-07-02: reemplazado `sudo virsh` por `virsh -c qemu:///system`
  (dependía de sudoers.d perdido en falla de SSD; grupo libvirt es
  permanente y no requiere ese fix)

### Software instalado en VM (act. 2026-11-30)
- Microsoft Office 365 (instalado nov-2026)
- Power BI Desktop (en uso; proyectos .pbip con TMDL/PBIR)
- Claude Desktop MSIX 6.28899.6 — logs en %LOCALAPPDATA%\Claude\logs\; la entrada npx
  `desktop-commander` del config no se carga; corre la extensión "Desktop Commander" (Node incluido)
- Node v26.8.1 / npm 11.19.0; PowerShell 5.1; Python NO instalado (solo stub de WindowsApps)
- Red: tarjeta e1000e
- Pendiente: activación licencia Windows 11 (no bloqueante)

### Backlog abierto — Passthrough GPU P104-100 → VM windows11
- Ver sección BACKLOG-VM-WIN-GPU al final de este documento

---

## 2.13 Claude Desktop (serverX)

### Claude Desktop (serverX)
- Versión: 1.9255.2 (aaddrick/claude-desktop-debian)
- Config: ~/.config/Claude/claude_desktop_config.json
- MCPs: clawdio (running), desktop-commander (running), antigravity-link (running)
- Antigravity IDE: ~/.local/share/antigravity-ide/
- Antigravity CLI (agy): ~/.local/bin/agy

## 2.12 visual-voice
**visual-voice** — transcripción de audio (archivo o micrófono) y mapa conceptual; la usan Montu y Pecas. *Actualizado 2026-12-04.*
- Compose: `/home/x/visual-voice` (serverX), git local. Imagen `visual-voice-visualvoice:latest` (base `nvidia/cuda:12.2.2`; versiones fijadas en `requirements.txt` + `constraints.txt`).
- Puerto LAN: `192.168.1.111:8502` (contenedor :8000)
- Acceso público: `https://visual-voice.montuschi.cl`, protegido por Cloudflare Access (política "Acceso Autorizado")
- **Runtime:** CPU-only en serverX (sin runtime nvidia)
- **BD (SQLite):** `~/visual-voice/data/visualvoice.db` en el host → `/app/data` (`DB_PATH`). Persistente: `docker compose up --build` / `down` son seguros.
- **Retención:** transcripciones borradas a las 24 h (`TRANSCRIPTION_TTL_HOURS`, secure_delete); sesiones de audio, jobs y descargas en memoria también 24 h. VV no es repositorio: se descarga y se procesa fuera (Gemini).
- **Progreso:** SSE `GET /progress/{job}` (ping 15 s) + respaldo `GET /job/{job}`; el frontend reanuda tras recargar (`localStorage` `vv_job_activo`).
- **Dependencias en Mac Studio (192.168.1.102):**
  - STT: `mlx-whisper large-v3` vía FastAPI :8765 (launchd `cl.montuschi.stt-mac`, código `~/stt-mac/main.py` v1.2.0, sin git; requiere `ffmpeg` en el Mac) — operativo. **Desde 2026-12-04 descarga Whisper (~3 GB) tras 15 min sin uso** (`STT_IDLE_UNLOAD_S`, default 900; 0 = residente); recarga en ~2 s. `/health` informa `modelo_cargado`. Copia dedicada para Vexa/BotMeet: `~/stt-vexa/main.py` v1.3.0-vexa en :8767 (`cl.montuschi.stt-vexa`), con el mismo mecanismo.
  - Mapa conceptual: llama-server :11504, alias `carlitos4` (Carlitos4, Qwen4-35B-A3B; `MAPA_LLM_URL`/`MAPA_LLM_ALIAS`) — operativo
  - `/analyze`, `/idiograma` y `/consolidate`: `resolve_llm_backend()` → Carlitos4 :11504 (`carlitos4`), respaldo Carlitos3.8 :11505; siempre con `enable_thinking:false` por petición. Configurable con `VV_LLM_URL`, `VV_LLM_ALIAS`, `VV_LLM_FALLBACK_URL`, `VV_LLM_FALLBACK_ALIAS`. Reparado el 2026-12-04 (antes Flash/Pro y Ollama, retirados) — operativo
- Minutas: OpenRouter (Nemotron 3 Ultra free por defecto; fallback Nemotron 3 Super → DeepSeek V4 Flash)
- **Notas:** `.env` tiene `OLLAMA_BASE_URL` obsoleto. Reglas para agentes: `~/visual-voice/CLAUDE.md`, sección "Reglas operativas vigentes".

## 2.15 tickets-edificio
**Sistema de Tickets Edificio Los Espinos** — reclamos, hallazgos, preguntas, reservas, ideas y gestión interna del Comité. *Actualizado 2026-12-04.* Detalle: `docs/TICKETS_EDIFICIO_LOS_ESPINOS.md`.
- Compose: `/home/x/apps/espinos-tickets` (serverX), sin git aún. Imagen `python:3.12-slim` + FastAPI/Jinja2.
- Puerto: `127.0.0.1:8520` (contenedor :8000), solo loopback.
- Acceso público: `https://tickets.montuschi.cl` **sin** Cloudflare Access (validación propia: listado de residentes + código; staff con usuario y clave).
- **BD (SQLite WAL):** `~/apps/espinos-tickets/data/tickets.db` (volumen del host). Sin respaldo automático aún.
- **Config:** `.env` (`SECRET_KEY`, `OTP_FIJO`, `SMTP_*`). Piloto con `OTP_FIJO=1010`; SMTP vacío → correos en la tabla `correos`.
- **Operación:** `docker compose up -d --build`; usuarios con `docker exec -it tickets-edificio python crear_usuario.py …`.

---

# 3. SERVERI3 – Gateway y Seguridad Perimetral

## 3.1 Rol Estratégico

- Cloudflare Tunnel (http2)
- Pi-hole (DNS interno)
- Web pública (Nginx puerto 8080)
- Derivación a servicios remotos

**Nivel de criticidad:** Crítico

---

## 3.2 Contenedores Activos

| Contenedor     | Imagen                | Puerto                  | Notas                                  |
| -------------- | --------------------- | ----------------------- | -------------------------------------- |
| pihole         | pihole/pihole:latest  | `53/tcp+udp`, `8081→80` | DNS Interno                            |
| web            | nginx:1.27-alpine     | `8080→80`               | Web pública / Tablero                  |
| hermes-gateway | (native service)      | -                       | Clawdio Agent (@pantero_bot)           |
| portainer_agent| portainer/agent:latest| `9001`                  | Gestión remota desde serverX           |
| nxserver       | NoMachine v9.4.14     | `4000`                  | Escritorio remoto (systemd native)     |
| camoufox       | @askjo/camofox        | `9377`                  | Browser automation (Anastasia Rivera)  |

---

## 3.3 Matriz de puertos (publicados vs internos)

- **DNS (Pi-hole):** `0.0.0.0:53/tcp+udp` (LAN)
- **Pi-hole UI:** `0.0.0.0:8081/tcp` (LAN)
- **Web Nginx:** `0.0.0.0:8080/tcp` (LAN)

---

## 3.4 El Tablero
**El Tablero**
- Ruta: `/srv/web/var/www/html/tablero/index.html`
- Acceso LAN: `http://192.168.1.211:8080/tablero/`
- Acceso público: `https://tablero.montuschi.cl`
- Protegido por: Cloudflare Access (política "Acceso Autorizado")
- Descripción: Portal de acceso unificado a todas las aplicaciones personales. HTML estático servido por el contenedor `web` (nginx) de serveri3.

---

# 4. Cloudflare Tunnel – Configuración Activa

- Túnel ID: `[TUNNEL-ID-PRIVADO]`
- Protocolo: `http2`
- Config: `/etc/cloudflared/config.yml` (real, en serverX; `/srv/cloudflared/config.yml` es symlink al anterior — antes vivía en serveri3, migrado)

## 4.1 Ingress (ruta → destino)

### Servicios locales (serveri3)

- `montuschi.cl` + `path: /api*` → `http://localhost:5000`
- `montuschi.cl` + `path: /clases*` → `http://localhost:8080`
- `montuschi.cl` + `path: /propuestas*` → `http://localhost:8080`
- `montuschi.cl` (default) → `http://localhost:8080`
- `www.montuschi.cl` → `http://localhost:8080`

### Servicios remotos (serverX 192.168.1.111)

- `ia.montuschi.cl` → `http://192.168.1.111:3000` (temporalmente offline)
- `pegas.montuschi.cl` → `http://192.168.1.111:8000`
- `visual-voice.montuschi.cl` → `http://192.168.1.111:8502`
- `tickets.montuschi.cl` → `http://localhost:8520` (Sistema de Tickets Los Espinos, sin Access) *(cloudflared de serverX)*
- `tablero.montuschi.cl` → `http://localhost:8080` *(servicio local en serveri3)*
- `optifierro.montuschi.cl` → `http://192.168.1.111:8503` (OptiFierro V2 - Nativo)
- `ssh.montuschi.cl` → `ssh://192.168.1.111:22`

Cierre de seguridad:

- `http_status:404`

## 4.2 Políticas Zero Trust (Cloudflare Access)
> **Nota:** La política de Zero Trust para `optifierro.montuschi.cl` fue **eliminada**. La autenticación ahora es manejada 100% por la capa de aplicación (Login nativo en Streamlit) para prevenir conflictos de cookies con WebSockets.

| Aplicación | Subdominio | Política(s) Activa(s) | Correos Autorizados |
| :--- | :--- | :--- | :--- |
| SSH serverX | `ssh.montuschi.cl` | `Permitidos` (Admin) | `[Tus correos]` |
| Tablero | `tablero.montuschi.cl` | `Acceso Autorizado` (Allow) | Correos autorizados: Montu ×2 + Pecas + confianza |
| Visual Voice | `visual-voice.montuschi.cl` | `Acceso Autorizado` (Allow) | Correos autorizados: Montu ×2 + Pecas |
| SuperAgente | `superagente.montuschi.cl` | `Acceso Autorizado` (Allow) | Correos autorizados: solo Montu |

---

# 5. Estaciones de trabajo

## 5.1 MacBook Pro 13” (MacBookPro15,2)
- CPU: Intel Core i5 Quad-Core 2.3 GHz (4c/8t)
- RAM: 8 GB
- SSD: Apple NVMe AP0256M 256 GB
- GPU: Intel Iris Plus 655
- OS: macOS Sequoia 15.7.5
- Rol: movilidad, administración remota, gestión
- **IA de Terminal:** Gemini CLI (v0.40.1 / Node v24.13.0) — Autenticado bajo suscripción Google One AI Pro.
- **Modelos CLI Activos:** Utiliza **Gemini 3.1 Pro** para razonamiento sistémico, análisis de logs/telemetría, y **Gemini Code Assist** para ejecución de bash y scripts locales/remotos.
- **Alias cctol:** `ANTHROPIC_BASE_URL=http://192.168.1.65:11434 ANTHROPIC_API_KEY=*** claude --model devstral --dangerously-skip-permissions` (Requisito: VPN TO activa, nunca simultáneo con otro equipo).
- **Vector de Control:** Actúa como puente interactivo y ejecutor autónomo vía túnel SSH pre-configurado hacia serverX y serveri3.

## 5.2 Dell Latitude 5490

- CPU: Intel Core i5-8350U (4c/8t)
- RAM: 24 GB
- SSD: PC SN520 NVMe WDC 256GB
- GPU: Intel UHD 620
- Rol: entorno Windows, compatibilidad cliente/corporativo

---

# 6. Tabla comparativa

| Equipo         | CPU                       | RAM            | GPU              | Almacenamiento                                              | Rol               |
| -------------- | ------------------------- | -------------- | ---------------- | ----------------------------------------------------------- | ----------------- |
| serverX        | Xeon E5-2673 v3 (12c/24t) | 32 GB DDR3 ECC | NVIDIA 8GB + AMD | 512GB SSD (OS) + 112GB SSD (VMs) + 465GB HDD + 1TB HDD (sda)| IA + Workstation  |
| serveri3       | i3-4160T (2c/4t)          | 16 GB DDR3     | Intel HD         | 250GB SSD + 1TB USB (RESPALDO_ARCA)                         | Gateway/DNS/Web   |
| MacBook Pro 13 | i5 4c/8t 2.3GHz           | 8 GB           | Iris 655         | 256GB NVMe                  | Movilidad        |
| Latitude 5490  | i5-8350U                  | 24 GB          | UHD 620          | 256GB NVMe                  | Windows          |

---

# 7) Operación, riesgos y checklist rápido

## 7.1 SPOF (puntos únicos de falla)

- **serveri3 cae** → caen web pública + DNS (Pi-hole) + túnel Cloudflare (acceso externo).
- **serverX cae** → caen servicios derivados (IA, SuperAgente, n8n, SIM, Pegas, etc.) pero **la web pública en i3 puede seguir**.

## 7.2 Backups mínimos recomendados (lista corta)

- serverX: `n8n_data`, `ollama_models`, `qdrant_data`, `superagente_qdrant_data`, `openwebui_data`, `sim-with-ollama_postgres_data`, `/home/x/stack/optifierro_v2/`
- serverX: configuración de `cloudflared` (`/etc/cloudflared/config.yml` + credenciales; `/srv/cloudflared/config.yml` es symlink)
- serveri3: configuración `pihole` (volúmenes), config `nginx`.

## 7.3 Checklist “1 minuto”

- serverX:
  - `ps aux | grep streamlit` (ver estado de OptiFierro V2)
  - `docker ps` (ver estado general de contenedores)
- serveri3:
  - `sudo systemctl status cloudflared --no-pager`
  - `docker ps` (pihole/web)

---

# 8. NAS Miau-Nube

## 8.1 Hardware
- sdc (KC600 512GB) → OS (/)
- sdb (Kingston SA400S3 112GB) → /srv/vms (VM Windows KVM)
- sdd (HGST 465GB, label: miau_nube) → /mnt/extra (NAS Samba)
- sda (WDC 931GB) → pendiente asignación

## 8.2 Samba (serverX)
- Servicio: smbd + nmbd (activos, habilitados)
- Share: [Miau-Nube] → /mnt/extra
- Usuarios: x (admin), winuser (cuenta de Pecas/Anastasia)
- Config: /etc/samba/smb.conf
- Sin restricción hosts allow (compatible con Cloudflare WARP)

## 8.3 Acceso desde clientes

### Mac Rodrigo (MacBook-Pro-de-rodrigo)
- Cloudflare WARP: enrolled en organización "montuschi" (ce3wkc@gmail.com)
- Punto de montaje: ~/Miau-Nube
- Método: Launch Agent + mount_smbfs
- Contraseña: Keychain (usuario x, servidor 192.168.1.111, protocolo smb)
- Archivos:
  - ~/Library/Scripts/mount-miau-nube.sh
  - ~/Library/LaunchAgents/com.user.miau-nube.plist
- Log: /tmp/miau-nube-mount.log
- Comportamiento: monta al login, reintenta cada 30s si falla

### Mac Pecas (MacPecas — anastasiavalentinariveramelgarejo)
- Cloudflare WARP: PENDIENTE enrollment (requiere sesión gráfica local)
- Punto de montaje: ~/Miau-Nube
- Método: Launch Agent + mount_smbfs
- Contraseña: Keychain (usuario winuser, servidor 192.168.1.111, protocolo smb)
- Archivos:
  - ~/Library/Scripts/mount-miau-nube.sh
  - ~/Library/LaunchAgents/com.user.mount-miau-nube.plist
- Log: ~/Library/Logs/mount-miau-nube.log
- Comportamiento: monta al login, reintenta cada 60s si falla

## 8.4 Acceso externo (fuera de LAN)
- Requiere Cloudflare WARP activo en el cliente
- WARP tunneliza el trafico haciendo transparente la diferencia LAN/externo
- SMB opera igual en ambos contextos una vez WARP conectado

## 8.5 Backlog
- [ ] WARP enrollment en Mac Pecas (requiere acceso físico)
- [ ] Windows Dell Latitude: upgrade Home → Pro + WARP + SMB
- [ ] Verificar reboot en ambos Macs con WARP activo

## 8.6 Comandos de diagnóstico rápido (serverX)
sudo smbstatus --shares
sudo systemctl status smbd --no-pager -n 5

## 8.7 Fecha de implementación
2026-03-28

## 8.8 Disco RESPALDO_ARCA (serverX — USB permanente)
- Disco: /dev/sdd1 (Toshiba 1TB USB, ext4)
- Label: RESPALDO_ARCA
- Montaje: /mnt/respaldo_arca
- fstab: LABEL=RESPALDO_ARCA /mnt/respaldo_arca ext4 defaults,noatime 0 2
- Samba share: [Respaldo-Arca] → válido para usuarios x, winuser
- Rol: Música, archivos históricos, respaldo físico desacoplado
- Nota: USB permanente conectado a serverX. Pendiente migración al disco interno ARCA cuando se recupere.
- Fecha: 2026-04-07

---

# 9. Servidor TO (192.168.1.65) — Infraestructura Docker

Aclara explícitamente que estos corren en TO, NO en serverX.
- `geovictoria-api` | Imagen: scrap-geovictoria (build local) | Puerto: 0.0.0.0:8002->8002 | API FastAPI que expone datos de asistencia.
- `geovictoria-scheduler` | Imagen: scrap-geovictoria (build local) | Puerto: interno | Scheduler APScheduler (ejecuta scraper L-V 08:06 y 20:06).
- `ui-rrhh-geovictoria` | Imagen: nginx:alpine (SPA React) | Puerto: 0.0.0.0:8020->80 | UI de consulta de asistencia RRHH (Dashboard).

## 9.1 Configuración Docker Desktop TO (act. 2026-05-18)
- **Docker Desktop:** Start on login ✅ — todos los contenedores arrancan automáticamente con el sistema
- **Restart policy:** todos los contenedores con `restart: always` o `unless-stopped` ✅
- **OLLAMA_URL:** `http://host.docker.internal:11434` — configurado en docker-compose.yml como fallback para conectar al Ollama local del host

# 10. OptiFierro V2 — Stack y Estado
- **Backend:** FastAPI/Python 3.11
- **Frontend:** React/Vite/TypeScript/Tailwind v4
- **DB local:** SQLite (`optifierro_v2.db`) — ¡EXCLUIDA de Git!
- **DB ERP:** SQL Server Cubigest (192.168.1.195:1433) via pyodbc
- **IA local:** Ollama/qwen2.5 (contenedor `optifierro-ollama`)
- **Despliegue:** Docker Compose en TO (192.168.1.65)
- **Repo:** https://github.com/RodMontu/Optifierro-V2.git (master)
- **Skill activa:** Miaude_sin_Montu — autonomía operacional CCa + Codex + Gemini CLI sin intervención de Montu
- **Herramienta nueva:** claude_usage.py — monitor de cuota Claude.ai via Playwright (en ~/Documents/claude_usage.py, login manual pendiente para activar headless)

## 10.1 Estado vigente SPP (act. 2026-11-27)
- **Producción:** rama `cajita-viaje-deploy` en 50145b5 (27-11 12:26). Fase 1 cerrada; informe a Gustavo Godoy (Google Doc 1tCNPGU9_4yZjiWpIuoQq0I3VjNDSQ9yRQfNJW0VEMts).
- **Login obligatorio:** sesión 8 h, corte 06:30. Llamadas internas (scheduler) con `X-Internal-Token` = `INTERNAL_API_TOKEN` en `optifierro/backend/.env` y `scrap-geovictoria/.env` (no imprimir).
- **Tablas nuevas SQLite:** `aprendizaje_duracion`, `aprendizaje_ruta` (aprendizaje desde correcciones del jefe de planta).
- **Flags (.env, requieren --force-recreate):** `CAJITA_CRITERIO`, `CONTINUIDAD_DIA_NOCHE_ACTIVA`, `RUTA_APRENDIDA_ACTIVA`, `RUTEO_GEOMETRIA_ACTIVO=False`, `SESION_HORAS`, `SESION_CORTE_HORA`.
- **Endpoints nuevos:** `GET /api/sync/estado-fuentes`, `GET /api/programacion/aprendizaje-duracion`, `GET /api/programacion/ruta-opciones`, `GET /api/programacion/rutas-aprendidas`, `POST /api/programacion/ruta-jefe`.
- **Máquinas en catálogo:** Calama 9, Cerrillos 15 (incl. Curvadora 2 802, Dobladora Manual 3 803, VRP 2 Schnell 804 sin configurar, COIL 14 805), Coronel 9.
- **Cubigest:** solo lectura, vía conector del backend o `~/spp-work/herramientas/cubigest_ro.sh`. Graphify vigente: 50145b5 (3066 nodos).

# 11. Matriz de Puertos en TO
- Frontend Principal: `0.0.0.0:3001->80`
- Backend OptiFierro: `0.0.0.0:8001->8000`
- Ollama IA: `0.0.0.0:11434->11434`
- Geovictoria API: `0.0.0.0:8002->8002`
- Geovictoria UI RRHH: `0.0.0.0:8020->80`

## 11.1 Nuevos Endpoints Backend (puerto 8001) — act. 2026-06-05
- `GET /api/tiempos-maquina?id_forma&diametro&sucursal_id&meses`
  → estadísticas DeltaT por (IdForma, Diámetro, Máquina) desde PIEZA_PRODUCCION
- `GET /api/its/detalle/{it_id}`
  → detalle IT desde Cubigest READ-ONLY (piezas, diámetros, calidades, toneladas)

### Modificados
- `/api/compromisos-semanales` → ahora retorna `bolsa` + `compromisos` + `fecha_comprometida` por item

## 11.2 Componentes Frontend Nuevos — act. 2026-06-05
- `TiemposPorMaquina.tsx` → NavItem "Tiempos por Máquina" en sidebar
- Modal detalle IT en `ProximasSemanas`

### Modificados
- `CompromisosFuturos` → incorpora bolsa de trabajos draggable + filtros

# 12. Topología de Sucursales Operativas y Mapeo (CRÍTICO)
- Calama: `sucursal_id=1` (Cubigest=1, SQLite=1)
- Cerrillos/Vista Clara: `sucursal_id=10` (Cubigest=4, SQLite=10)
- Coronel: `sucursal_id=14` (Cubigest=14, SQLite=14)
*NOTA CRÍTICA:* Cubigest usa Id=4 para Cerrillos. SQLite usa Id=10. El motor tiene un puente interno: `get_cubigest_sucursal_ids(10)→[4]`. NUNCA cambiar este mapeo sin actualizar ambos lados.

# 13. Estado actual (Mayo 2026)
- **Estado actual (Mayo 2026)**
  - QA Pre-Entrega completado: 2026-05-07 (10 fixes, ver LOG_CAMBIOS_2026.md 2026-05-07)
  - Entrega formal a Gustavo Godoy: 2026-05-13
  - QA post-entrega Gustavo: 9/9 PASS — 2026-05-18 (ver LOG_CAMBIOS_2026.md)
  - BACKLOG-MP01-ROBERTO: CERRADO — Roberto confirmó que permisos Cubigest Calama/Coronel ya existen

## 13.1 Backlogs Abiertos OptiFierro V2 — act. 2026-06-05

**BACKLOG-OF-02: Validación estadística ratios dotación**
- Hipótesis actual hardcodeada: +1=75%, +2=55%
- Validación propuesta: análisis de clusters en distribución DeltaT
  de formas complejas y frecuentes (>300 registros)
- Si distribución muestra 3 tendencias → ratios reales extraíbles
- Condición: sesión dedicada de análisis exploratorio offline

**BACKLOG ESTRATÉGICO: Motor de aprendizaje plan vs real**
- Estado actual: DeltaT estático (CSV generado una vez, offline)
- Objetivo: cruzar plan motor vs PIEZA_PRODUCCION real →
  actualizar medianas rodantes en SQLite
- Motor lee SQLite en vez de CSV congelado
- Estado: diseño conceptual definido, implementación pendiente

# 14. Repositorios GitHub
- `https://github.com/RodMontu/scrap-geovictoria` (privado). Stack: Python, Playwright, SQLite, FastAPI. Despliegue en TO.

# 15. Estrategia de Respaldo "ARCA" (Marzo 2026)

## 15.1 Disco ARCA (serverX)
- **Disco:** `/dev/sda1` (1TB HDD)
- **Etiqueta:** `ARCA`
- **Montaje:** `/mnt/arca`
- **Contenido:** Repositorio central de archivos históricos, fotos, música y respaldos críticos (745 GB iniciales).

## 15.2 Disco RESPALDO_ARCA (serveri3)
- **Disco:** Toshiba 1TB (USB Externo)
- **Etiqueta:** `RESPALDO_ARCA`
- **Montaje:** `/mnt/respaldo_arca` (en serveri3)
- **Formato:** ext4
- **Rol:** Espejo físico desacoplado del ARCA.

## 15.3 Rutina de Sincronización
- **Origen:** `serverX:/mnt/arca/`
- **Destino:** `serveri3:/mnt/respaldo_arca/`
- **Método:** `rsync` sobre SSH (llaves sin contraseña).
- **Frecuencia:** Diaria a las **05:11 AM**.
- **Script:** `/home/i3/scripts/backup_arca.sh` (en serveri3).
- **Log:** `/home/i3/logs/backup_arca.log`.


**Fin del documento (act 2026-04-10)**

## 2.10 Herramientas de Desarrollo Instaladas

| Herramienta | Versión | Método | Ubicación | Estado |
| :--- | :--- | :--- | :--- | :--- |
| Claude Code | 2.1.111 | Native installer | `~/.local/bin/claude` | ✅ Activo |
| Codex CLI | 0.120.0 | Native (Mac) | `/usr/local/bin/codex` | ✅ Activo |
| Codex CLI | 0.128.0 | Native (TO) | (Windows, PATH) | ✅ Activo |

### Codex CLI — Matriz de Despliegue
| Equipo | Versión | Path | Estado |
|---|---|---|---|
| MacBook (montu) | 0.120.0 | /usr/local/bin/codex | ✅ instalado |
| TO (OptiFierro) | 0.128.0 | (Windows, PATH global) | ✅ instalado, exec policy probada |
| serverX | pendiente | — | verificar |
| serveri3 | pendiente | — | verificar |

- Auth: Suscripción Claude Pro (cuenta claude.ai)
- Auto-updates: habilitado (canal: latest)
- Node.js: v22.22.2

## 2.11 Configuración Claude Code (Aliases CC*)

### Aliases en ~/.bashrc
- `cca`: `claude --dangerously-skip-permissions` (Anthropic Sonnet)
- `ccl`: Claude Code con `qwen2.5-coder:7b` local
- `ccglm`: Claude Code con `glm-5:cloud`
- `cckimi`: Claude Code con `kimi-k2.5:cloud`
- `ccqwen`: Claude Code con `qwen3.5:cloud`
- `ccgemma`: Claude Code con `gemma3n` local
- `ccor1` a `ccor5`: Aliases OpenRouter (ver detalle en INVENTARIO_LLMS_LOCALES.md)
- `cctol` (Mac): `ANTHROPIC_BASE_URL=http://192.168.1.65:11434 ANTHROPIC_API_KEY=*** claude --model devstral --dangerously-skip-permissions` (vía VPN TO)
- `kde-on` / `kde-off`: levantar/bajar KDE manualmente

### Ollama (Update Abril 2026)
- **Modelos Locales:**
  - `qwen2.5-coder:7b` (alias `ccl`)
  - `gemma3n` (alias `ccgemma`)
- **Modelos Cloud (via Ollama):**
  - `glm-5:cloud` (`ccglm`)
  - `kimi-k2.5:cloud` (`cckimi`)
  - `qwen3.5:cloud` (`ccqwen`)

---

## ACTUALIZACIÓN 01 Abril 2026 — Post Incidente Apagón

### Cambio de Disco de Sistema
- **Disco anterior:** PUSKILL (con sectores dañados — NO usar sin diagnóstico)
- **Disco actual:** WDC (clonado desde PUSKILL con ddrescue el 01/04/2026)
- **Estado boot:** GRUB instalado en WDC, arrancando correctamente

### Cambio en Almacenamiento
- **/mnt/storage:** SIN DISCO. El disco ARCA (Toshiba externo, UUID 704473f4-b005-4bf8-91bf-0c9bf0e8d150) fue usado para backup de recuperación y está desconectado físicamente. Línea comentada en /etc/fstab. Pendiente: definir disco permanente para este mount.
- **/mnt/extra:** miau_nube (sdb1, UUID 9f7109c0-cb21-48ba-84fe-8910a13768e2) — montado y operativo ✅

### Stack Docker ServerX — Estado Canónico Post-Limpieza
Contenedores activos (10):
- ollama (compose: /srv/ollama o nativo)
- portainer (compose: /srv/portainer)
- superagente x4 (compose: /srv/superagente)
- web nginx (compose: /home/x/stack/web)
- retroassembly (compose: /home/x/stack/retroassembly)
- visual-voice (compose: /home/x/visual-voice)
- ~~mcp-core (compose: /home/x/ws/mcp-core)~~ — **ELIMINADO** (contenedor e imagen eliminados por completo, no solo detenidos; último log real de abril 2026, sin relación con "La Biblioteca". No se reconstruyó — actualizado 2026-07-19, ver sección "La Biblioteca — biblioteca-mcp" más abajo)

Contenedores pausados (volúmenes intactos):
- pegas x2 (compose: /home/x/stack/pegas) — modificar antes de relanzar

Contenedores eliminados permanentemente (decisión 01/04/2026):
- open-webui, openwebui_knowledge-ragapi-1, n8n, sim-studio x3, superagenda x3, optifierro x3, geovictoria_api

### Nota Crítica — Openclaw/Clawdio
Clawdio (openclaw-gateway, @pantero_bot) reside en **serveri3**, NO en serverX.
Compose: /srv/openclaw/openclaw en serveri3 (192.168.1.211)
NO levantar en serverX bajo ninguna circunstancia.

### La Biblioteca — biblioteca-mcp (Fase 1 completa, 2026-07-19)
Servidor MCP dedicado para el catálogo documental de MontuMS.
- **Ubicación:** /home/x/ws/biblioteca-mcp/ (código), /home/x/MontuMS/biblioteca/ (catálogo.db, mcp_tools/, indexador, clasificador)
- **Puerto:** 8813 (localhost)
- **Herramientas expuestas (MCP):** buscar_tema, obtener_ultima_version, registrar_cambio, buscar_credencial
- **Estado:** probado end-to-end con cliente MCP real
- **Hardening (revisión de agy):** WAL mode + timeout en SQLite (evita bloqueos lectura/escritura concurrente), columna `seccion` NOT NULL (cierra bug de duplicados silenciosos), manejo de errores en las 4 funciones MCP
- **Relación con mcp-core:** ninguna — mcp-core fue un contenedor previo, eliminado por completo (imagen incluida), sin actividad desde abril 2026; ver nota en "Stack Docker ServerX" más arriba

## Incidente Gateway serverX — 2026-04-07
- Síntoma: serverX sin internet (ENETUNREACH). Ruta default desapareció en runtime.
- Causa probable: ruta DHCP espuria (proto dhcp, IP variable ~192.168.1.24) compitiendo con ruta estática de netplan.
- Fix aplicado: sudo ip route add default via 192.168.1.1 dev enp6s0 + sudo netplan apply
- Estado netplan (/etc/netplan/01-serverx-static.yaml): correcto, gateway ya estaba definido.
- Persistencia: confirmada (proto static visible en ip route show).
- Backlog pendiente: eliminar ruta DHCP espuria que causa dual-IP en enp6s0. Resolver en sesión dedicada.


---

## 8. CLAWDIO — Ecosistema Multi-Agente IA

**Host principal:** serverX (192.168.1.111, usuario x) — corregido 2026-07-30, esta sección databa de antes de la migración y decía serveri3
**Framework:** Hermes Agent v0.19.0 (2026.7.20 "The Quicksilver Release")
**Nombre del Sistema:** Clawdio (Alias fonético Mi TI: **"Miaude"**)

### Arquitectura Multi-Agente (desde 2026-06-03)
| Agente | Alias | Container | HERMES_HOME | Bot Telegram | WhatsApp | Rol |
|---|---|---|---|---|---|---|
| **Rabín** | @pantero_bot | systemd hermes-gateway | /home/i3/.hermes/ | @pantero_bot | ✅ (número personal) | Asistente personal Montu + Pecas |
| **Risko** | @Risko_OP_bot | hermes-risko (Docker) | /home/i3/.risko/ | @Risko_OP_bot | — | Asistente ejecutivo OP Risk |
| **Espinita** | @Espinita1010_bot | hermes-espinita (Docker) | /home/i3/espinita/data/ | @Espinita1010_bot | ✅ (número prepago edificio) | Conserje virtual Edificio Los Espinos |
| **Carlitos** | TBD | serverX (pendiente) | TBD | TBD | — | Coordinador Metodología Sinérgica |
| **Aurora** | Aurora (LibreChat) | serverX (LibreChat) | agente LibreChat, modelo carlitos3-6 (→ Carlitos4 desde 2026-12-04) | — | — | Consulta de La Biblioteca (solo lectura). Retirada como documentadora; el bibliotecario es Miaude (2026-11-15) |

> **Nota arquitectónica:** Containers Docker sin `user:` override para compatibilidad con hermes-agent init script (chown targeted a UID 10000). Edición de config vía docker exec o scripts Python sobre bind mount.

---

### 8.1 Rabín — Asistente Personal

**Host:** serverX (192.168.1.111, usuario x) — corregido 2026-07-30
**Framework:** Hermes Agent v0.19.0 (2026.7.20 "The Quicksilver Release")
**Bot Telegram:** @pantero_bot (Alias: **"Clawdio Rabín"** o "Rabín")
**Bot Alertas TI:** @clawdio_dev_local_bot (Alias: **"Clawdio Dev"**)
**Usuarios:** Montu (ID: 8357148621) + Pecas (ID: 8328037199)
**Despliegue:** systemd `hermes-gateway.service` (no Docker)

### Stack de modelos
| Slot | Modelo | Proveedor | Costo |
|---|---|---|---|
| Principal | deepseek/deepseek-v4-flash | OpenRouter | ~$0,10/M tokens |
| Fallback 1 | nousresearch/hermes-3-llama-3.1-405b:free | OpenRouter | Free |
| Fallback 2 | nvidia/nemotron-3-super-120b-a12b:free | OpenRouter | Free |

> **2026-05-30:** Migrado de openrouter/owl-alpha (identidad propia alterada: "Soy OWL de ZOO company") y gemini-2.5-flash (créditos agotados + NameError bug Hermes v0.14.0). Nuevo stack completamente sobre OpenRouter.
### Archivos clave
| Archivo | Ruta | Descripción |
|---|---|---|
| config.yaml | /home/i3/.hermes/config.yaml | Config principal Hermes |
| SOUL.md | /home/i3/.hermes/SOUL.md | Personalidad y reglas de comportamiento |
| MEMORY.md | /home/i3/.hermes/MEMORY.md | Manual operativo y herramientas |
| USER.md | /home/i3/.hermes/USER.md | Perfil de Montu |
| supermercado.json | /home/i3/.hermes/supermercado.json | 61 productos habituales Lider |
| clawdio_db.sqlite | /home/i3/.hermes/clawdio_db.sqlite | DB deberes e ideas (SQLite) |
| init_db.py | /home/i3/.hermes/init_db.py | Funciones Python para DB |
| monitor.sh | /home/i3/.hermes/scripts/monitor.sh | Script monitoreo infraestructura |
| stt-local.sh | /home/i3/.hermes/stt-local.sh | Wrapper faster-whisper STT |
| MEMORY.md | /home/i3/.hermes/memories/MEMORY.md | Memoria de infra y proyectos (creado 2026-05-02) |
| agent_results/ | /home/i3/.hermes/agent_results/ | Canal retorno Claude↔Clawdio |
| write_result.py | /home/i3/.hermes/agent_results/write_result.py | Helper resultados agentes |
| agent_results.md | /home/i3/.hermes/skills/desarrollo/agent_results.md | Skill canal retorno |

---

### 8.2 Risko — Asistente Ejecutivo OP Risk

**Bot Telegram:** @Risko_OP_bot
**Despliegue:** Docker `hermes-risko` (compose: `/srv/risko/docker-compose.yml`)
**HERMES_HOME:** `/home/i3/.risko/` (bind mount)
**Usuarios:** Montu (8357148621), Yerko Molina, Rodrigo Sepúlveda (Chepu)
**Lenguaje:** INCULTO-FORMAL
**Plataformas:** Telegram únicamente

#### Archivos clave
| Archivo | Ruta | Descripción |
|---|---|---|
| config.yaml | /home/i3/.risko/config.yaml | Config Hermes Risko |
| SOUL.md | /home/i3/.risko/SOUL.md | Personalidad Risko |
| MEMORY.md | /home/i3/.risko/MEMORY.md | Contexto proyecto OP Risk |
| knowledge/ | /home/i3/.risko/knowledge/ | Docs OP Risk (HTML, MD, reuniones) |
| docker-compose.yml | /srv/risko/docker-compose.yml | Despliegue Docker |

---

### 8.3 Espinita — Conserje Virtual Edificio Los Espinos

**Bot Telegram:** @Espinita1010_bot
**Despliegue:** Docker `hermes-espinita` (compose: `/home/i3/espinita/docker-compose.yml`)
**HERMES_HOME:** `/home/i3/espinita/data/` (bind mount)
**Docs edificio:** `/home/i3/espinita/docs/` (bind mount RO en container)
**Usuarios:** Montu (admin sistema) + comunidad edificio (WhatsApp)
**Lenguaje:** CULTO-FORMAL. Masculino ("el Conserje", no "la conserje")
**Plataformas:** Telegram + WhatsApp (número prepago, pareado con Baileys nativo)
**Comportamiento grupos WA:** `group_mentions_only: true` — responde solo cuando invocan con @espinita

#### Archivos clave
| Archivo | Ruta | Descripción |
|---|---|---|
| config.yaml | /home/i3/espinita/data/config.yaml | Config Hermes Espinita |
| SOUL.md | /home/i3/espinita/data/SOUL.md | Identidad y reglas Espinita |
| MEMORY.md | /home/i3/espinita/data/MEMORY.md | Contactos edificio, normas, pendientes |
| USER.md | /home/i3/espinita/data/USER.md | Perfil usuarios (Montu + comunidad) |
| .env | /home/i3/espinita/.env | Tokens y API keys |
| docker-compose.yml | /home/i3/espinita/docker-compose.yml | Despliegue Docker |
| docs/ | /home/i3/espinita/docs/ | Repositorio documentación edificio (5GB aprox.) |

#### Pendientes
- Gmail OAuth comunidad — credenciales desde administración del edificio
- Carga documentación edificio (reglamento, normas, etc.) → `/home/i3/espinita/docs/`
- Fix Samba MacBook para acceso directo a `/home/i3/espinita/docs/` (BACKLOG-ESPINITA-01)

---

### Servicios systemd (usuario i3)
| Servicio | Descripción |
|---|---|---|
| hermes-gateway.service | Gateway principal Clawdio (DeepSeek V4 Flash / OpenRouter) || stt-proxy.service | Proxy STT Flask (puerto 9877) |

### Cambios en config.yaml (2026-05-29/30)
| Parámetro | Valor anterior | Valor actual |
|---|---|---|
| model.provider | gemini | openrouter |
| model.default | gemini-2.5-flash → openrouter/owl-alpha | deepseek/deepseek-v4-flash |
| browser.engine | (no configurado) | disabled |
| compression.enabled | true | false |
| auxiliary.*.provider | auto (→ Gemini = 429) | openrouter |
| cron | 10 jobs activos | vacío [] |
| Backups | — | config.yaml.bak.20260529 |

### Bugs documentados (Hermes v0.14.0)
| Bug | Lugar | Síntoma | Causa |
|---|---|---|---|
| NameError | _pool_may_recover_from_rate_limit | Crons fallan al usar Gemini | Regresión del framework, no de config |
| Gemini hardcodeado | auxiliary_client.py línea 427 | provider:auto usa Gemini aunque no se quiera | _OPENROUTER_MODEL = "google/gemini-2.5-flash" como fallback |

### Docker clawdio-v2
| Ítem | Estado |
|---|---|
| Contenedor clawdio-v2 | DETENIDO (docker stop) — corría con config antiguo (gemini-2.5-flash) |
| Problema | Competía por polling de Telegram con el gateway nativo |
| Pendiente | `docker rm clawdio-v2` para eliminar permanentemente |

### Modelos descartados
| Modelo | Motivo |
|---|---|
| openrouter/owl-alpha | Identidad propia alterada: respondía como "Soy OWL de ZOO company", no respetaba SOUL.md |
| gemini-2.5-flash | Doble falla: NameError bug + créditos Gemini agotados (HTTP 429) |

### Cuentas Google autenticadas
| Cuenta | Perfil | HERMES_HOME |
|---|---|---|
| rodrigo@montuschi.cl | default | /home/i3/.hermes |
| ce3wkc@gmail.com | montu | /home/i3/.hermes/accounts/montu |
| rivera.melgarejo@gmail.com | pecas | /home/i3/.hermes/accounts/pecas |

### Crons activos
| ID | Nombre | Horario | Función |
|---|---|---|---|
| — | TODOS ELIMINADOS | — | 2026-05-29: 10 crons eliminados (5 documentados + 5 no documentados) |

> **Nota técnica (2026-05-29/30):**
> - 10 crons eliminados (5 no documentados: Monitor Mañana, Monitor Noche, Recordatorio Terminal
>   Miau-Nube, inbox-miaude-check, Hermes Agent al día)
> - Bugs Hermes v0.14.0 detectados:
>   1. NameError: _pool_may_recover_from_rate_limit — al usar Gemini como provider en crons/tareas auxiliares
>   2. auxiliary_client.py línea 427: _OPENROUTER_MODEL = "google/gemini-2.5-flash" hardcodeado como
>      fallback de tareas auxiliares — causa que provider:auto use Gemini si hay GOOGLE_API_KEY en .env
> - Modelos descartados: openrouter/owl-alpha (identidad propia no respetaba SOUL.md),
>   gemini-2.5-flash (doble falla: NameError + créditos agotados)
> - Docker clawdio-v2: detenido (docker stop). Estaba corriendo con config antiguo (gemini-2.5-flash)
>   y competía por el polling de Telegram. PENDIENTE: docker rm clawdio-v2.

### Dependencias instaladas en serveri3
- Node.js 22.x (para @askjo/camofox-browser)
- Gemini CLI v0.40.1 (global en `/home/i3/.hermes/node/bin/gemini`)
- NoMachine Server v9.4.14 + XFCE4
- Google Chrome (deb nativo v147)
- faster-whisper (en venv Hermes) — STT local
- flask, requests (stt-proxy)
- google-api-python-client (google-workspace skill)
- ByteRover CLI v3.10.0 (~/.brv-cli/bin/brv) — desactivado como provider

### Pendientes
- Lider.cl login manual via Camofox (sesión persistente)
- Cron monitoreo precios para Pecas (artículo/URL pendiente)
- Fix hooks en ~/.claude/settings.json en serverX

### Integración Claude Desktop (MCP)
- Bridge: /usr/local/bin/hermes-mcp-bridge (Mac)
- Config: ~/Library/Application Support/Claude/claude_desktop_config.json
- Estado: RUNNING ✅ (corregido 2026-05-08, chmod +x)
- Nota: hermes 850 commits behind, evaluar update en serveri3
- Hermes expone conversaciones y herramientas vía `hermes mcp serve` sobre SSH

### Canal de retorno (Opción A — archivos)
- Directorio resultados: /home/i3/.hermes/agent_results/
- Formato: [YYYYMMDD_HHMMSS]_[agente]_[slug].md
- Helper: write_result.py
- Skill: ~/.hermes/skills/desarrollo/agent_results.md

---
## 9. Sistema de Trabajo Orquestado — Reglas Cardinales

**Documento de referencia:** `/mnt/extra/DOCUMENTOS_TECNICOS/REGLAS_CARDINALES_FLUJO_ORQUESTADO.md`
**Creado:** 2026-05-02
**Propósito:** Brújula sistémica para el trabajo coordinado entre Montu, Claude, Clawdio y agentes del ecosistema.

### Stack de modelos (mayo 2026 — MS v3.0)
| Recurso | Costo | Rol |
|---|---|---|---|
| Claude Sonnet (Desktop/chat) | Pro | Arquitectura, RCA, decisiones críticas |
| Gemini 2.5 Pro (Antigravity/CLI) | Pro Gemini | Análisis extenso, relay cuando Claude agota cuota |
| ChatGPT Pro / Codex CLI | Pro OpenAI | Subgerente secundario, ejecutor preferente Windows/TO |
| Gemini 2.5 Flash (Clawdio) | Pro Gemini | Orquestación, SSH, distribución de prompts |
| Qwen3 Coder 480B:free (OpenRouter) | Gratis | Coding rutinario, 262K ctx |
| Nemotron 3 Super:free (OpenRouter) | Gratis | Análisis mixto, 1M ctx |
| qwen2.5-coder:7b (Ollama local) | Local GPU | Privacidad total, offline |

### Estructura de 4 capas (MS v3.0)
1. **ARQUITECTO:** Claude (Miaude) — Planificación y visión estratégica.
2. **LÍDERES / SUBGERENTES:** Gemini (chat) + ChatGPT — Análisis de apoyo y supervisión.
3. **COORDINADOR / ORQUESTADOR:** Clawdio Rabín — Puente de ejecución y gestión de contexto.
4. **EJECUTORES:** CCa + CC's + Gemini CLI + Antigravity + Codex CLI — Implementación atómica.

### Principio cardinal
Montu deja de ser el canal de comunicación entre Claude y los agentes. Clawdio actúa como puente de ejecución. Montu supervisa y valida. Las instrucciones correctivas siempre van de Montu directamente a Claude, nunca mediadas por Clawdio.

### Pendientes de implementación
- [x] Gemini CLI instalado y autenticado en serverX y serveri3
- [x] CC con OpenRouter configurado en serverX (ccor1-5)
- [x] Hook alertas de sesión implementado (tool calls → Telegram Clawdio Dev)
- [ ] Implementar handoff_actual.md automático al inicio de sesiones de desarrollo
- [ ] Criterios de asignación ccor4/ccor5 en REGLAS_CARDINALES (costo/complejidad)
- [ ] Cron Clawdio Dev: monitoreo cuota semanal Anthropic (Opción C pendiente)
- [ ] Cron Clawdio: revisión diaria modelos Ollama y OpenRouter (nuevos free, cambios precio)
- [ ] Evaluar Maestro-Orchestrate (github.com/josstei/maestro-orchestrate) para Fase 4

### Gastos IA Mensuales (Estimados)
- **Claude Pro:** $20 USD
- **Gemini Pro (Google One):** $20 USD
- **Google API Gemini:** $10 USD
- **OpenRouter (Carga):** $15 USD
- **Total:** ~$65 USD/mes

---

# 16. Metodología Sinérgica v3.0 — Harness Engineering

**Versión adoptada:** 3.0
**Fecha:** Mayo 2026
**Referencia:** Harness Engineering (Mitchell Hashimoto / OpenAI Codex team, febrero 2026)
**Documento de flujo:** `docs/REGLAS_CARDINALES_FLUJO_ORQUESTADO.md` v2.0

## 16.1 Fórmula Core
**Agente = Modelo + Harness**
El modelo decide qué hacer. El Harness decide qué puede ver, qué herramientas puede usar y qué ocurre cuando algo sale mal.

## 16.2 Los Tres Pilares

| Pilar | Descripción | Estado en MS |
|---|---|---|
| **Context Engineering** | El agente tiene la info correcta en el momento correcto | Activo: CLAUDE.md + INVENTARIO_MAESTRO + SessionStart hook |
| **Architectural Constraints** | Las reglas se verifican mecánicamente, no por prompts | Activo: HARNESS.md por proyecto (ver §16.4) |
| **Entropy Management** | Agentes periódicos mantienen coherencia docs/código/infra | Manual a demanda — automático pendiente |

## 16.3 Cambios MS v2.0 → v3.0

| Elemento | MS v2.0 | MS v3.0 |
|---|---|---|
| Flujo | 5 pasos (A→E) | 7 pasos (0,A,B,C,D1+Gate+D2,E,F) |
| Evaluación de output | Manual (Montu) | D2: Gemini CLI como Evaluator adversarial |
| Restricciones de agente | En documentos (prompts) | En HARNESS.md + PreToolUse hooks (mecánico) |
| Registro de fallos | Post-mortem informal | FAILURE_LOG en HARNESS.md por proyecto |
| Mantenimiento infra | Reactivo | Entropy Scheduler (manual a demanda, meta: semanal) |

## 16.4 Harness Files por Proyecto

| Proyecto | Archivo Harness | Estado |
|---|---|---|
| OptiFierro V2 | `harness/optifierro/HARNESS.md` | Activo — seeded con bugs QA sesiones #7/#8 |
| Clawdio/Hermes | `harness/clawdio/HARNESS.md` | Activo |
| OP Risk | `harness/oprisk/HARNESS.md` | Pendiente (proyecto en fase inicial) |
| Pegas V2 | `harness/pegas/HARNESS.md` | Pendiente |
| Template | `harness/HARNESS_TEMPLATE.md` | Disponible |

## 16.5 FAILURE_LOG Global (Cross-Proyecto)
> Fallos que afectan la arquitectura general o múltiples proyectos.
> Los fallos específicos de proyecto van en su HARNESS.md respectivo.

| Fecha | Proyecto | Error | Regla generada |
|---|---|---|---|
| 2026-05 | OptiFierro | Docker containers usando localhost para comunicación inter-servicio | FP-001 en harness/optifierro/HARNESS.md |
| 2026-05 | OptiFierro | Filtro >=1500kg ocultaba 55% de OCs de Coronel | FP-003 en harness/optifierro/HARNESS.md |
| 2026-04 | Clawdio | SOUL.md editado sin validación YAML → gateway crash | FP-002 en harness/clawdio/HARNESS.md |

## 16.6 Entropy Scheduler
> Frecuencia actual: **manual a demanda** (automatización cuando Clawdio esté estabilizado).
> Invocar con: `[miaude]: ejecuta entropy check`

| Agente | Tarea | Comando base |
|---|---|---|
| doc-drift | Compara INVENTARIO_MAESTRO vs estado real de servidores vía SSH | `ssh x@192.168.1.111 "docker ps --format table"` + diff manual |
| harness-updater | Revisa FAILURE_LOGs de todos los proyectos → propone actualizaciones HARNESS.md | Lectura de harness/*/HARNESS.md |
| constraint-scanner | Detecta violaciones arquitectónicas en repos activos | Grep de patrones FP en código |

## 16.7 Rol de Gemini CLI como Evaluator (Paso D2)
- **Cuándo:** Tras cada ejecución de CCa/agente en tarea de desarrollo
- **Tarea:** Revisar output del Generator con perspectiva adversarial
- **Criterio:** Buscar violaciones de FORBIDDEN_PATTERNS, inconsistencias, bugs no capturados
- **Invocación:** `node ~/.nvm/versions/node/v24.13.0/bin/gemini --skip-trust -p "[prompt evaluador]"`
- **Threshold:** Si Evaluator encuentra fallos → retorno a D1. Si aprueba → avanzar a PASO E.

**Actualización:** 2026-05-29

---

## Agentes Hermes Hub (actualizado 2026-06-10)

| Agente | Host | Framework | Modelo | Rol | Estado |
|---|---|---|---|---|---|
| Rabín | serveri3 (192.168.1.211) | Hermes Agent v0.12.0 | Gemini 2.5 Flash | Asistente personal Montu + Pecas, Telegram @pantero_bot | ✅ online |
| Espinita | serveri3 (192.168.1.211) | Hermes Agent (Docker) | Gemini 2.5 Flash | Conserje IA Edificio Los Espinos | ✅ online |
| Risko | serveri3 (192.168.1.211) | Hermes Agent (Docker) | Gemini 2.5 Flash | Asistente OP Risk, prevención de riesgos | ✅ online |
| Carlitos | serverX (192.168.1.111) | ollama_local (Hermes Hub) | qwen2.5-coder:7b | Coordinador MS, orquestación técnica serverX | ✅ online |
| Aurora | serverX (LibreChat) | Agente LibreChat | carlitos3-6 → Carlitos4 (llama-server :11504) | Consulta de La Biblioteca (solo lectura); documentación técnica a cargo de Miaude desde 2026-11-15 | operativo (solo consulta) |

---

## BACKLOG-VM-WIN-GPU: Passthrough GPU P104-100 → VM windows11
- Contexto: Mac Studio M1 Max 96GB RAM compartida (usado) en camino,
  llegada estimada ~5 días desde 2026-07-02. Ollama + Visual-Voice v2
  migran completos al Mac Studio, liberando la P104-100 en serverX de
  toda carga IA.
- Objetivo: asignar la P104-100 por VFIO/PCI passthrough a la VM
  windows11, entregando GPU real (motor de cómputo, no display —
  la mining card no tiene salida de video pero el compute está intacto)
  para mejorar experiencia de Power BI / Office vía RDP.
- Pre-requisitos a verificar antes de ejecutar (NO verificados aún):
  1. VT-d/IOMMU habilitado en BIOS del Xeon E5-2673 v3.
  2. Agrupación IOMMU de la GPU aislada (grupo propio).
  3. Confirmar migración 100% completa de Ollama y Visual-Voice al
     Mac Studio antes de ejecutar — passthrough es EXCLUSIVO, no
     compartido; serverX pierde la GPU por completo mientras la VM
     esté encendida.
- Workaround conocido: NVIDIA Code 43 (bloqueo anti-passthrough en
  drivers consumer) → agregar <kvm hidden state='on'/> al XML del dominio.
- Bloqueado por: llegada de hardware Mac Studio + migración completa
  de cargas IA locales (Ollama, Visual-Voice v2).
- Prioridad: baja — GPU hoy sirve cargas activas, sin urgencia de cambio.
- Chat de referencia: retomar en el mismo hilo donde se diseñó este
  backlog una vez la migración esté al 100%.

---

## Stack de inferencia local nuevo — Mac Studio M2 Max (Fase 4 EJECUTADA 2026-08-16, act. 2026-08-17)

**⚠️ PARCIALMENTE SUPERSEDIDO 2026-08-21/22:** el proceso unico en :11500 sirviendo solo Pro se reemplazo por dos procesos independientes (Flash :11500, Pro :11501) — ver seccion "Migracion Flash+Pro (split)..." mas abajo. Lo demas de esta seccion (Pi, extensiones, reglas de fovea) sigue vigente.
> Fases 0-3 de PLAN_ARQUITECTURA_IA_LOCAL_v1.0.md completas y verificadas (2026-08-05/06, ver LOG_CAMBIOS). Fase 4 (corte real: migrar Carlitos/Aurora a perfiles de Pi, retirar Claude Code CLI vs Ollama) EJECUTADA el 2026-08-16 en dos partes: (a) alias de shell ya apuntaban a ~/bin/Aurora y ~/bin/Carlitos (wrappers Pi) desde antes; (b) BACKLOG-INFRA-01 cerrado hoy: llama-server pasó de proceso manual a LaunchAgent persistente `cl.montuschi.llama-server.plist` (RunAtLoad+KeepAlive, test de respawn verificado en 1s). Ver LOG_CAMBIOS_2026.md 2026-08-16 para el detalle completo, incluyendo evaluación de desempeño de Carlitos.

| Componente | Version | Puerto | Servicio | Huella |
|---|---|---|---|---|
| llama-server (llama.cpp) | build 10280 (10360 disponible, no actualizado) | 11500 (127.0.0.1) | LaunchAgent cl.montuschi.llama-server.plist (RunAtLoad+KeepAlive), desde 2026-08-16 | --sleep-idle-seconds 900 (duerme tras 15min sin uso, recarga en ~2.7s al despertar; validado empíricamente 2026-08-16) |
| Qwen3-Coder-Next-80B-A3B Q4_K_M | unsloth GGUF | -- | ~/models/ | 45.2GB disco |
| Pi coding agent | @earendil-works/pi-coding-agent 0.84.2 (act. 2026-08-18, ver LOG_CAMBIOS) | -- | CLI, ~/.pi/agent/models.json | -- |
| Tunel SSH (Mac -> serverX) | autossh | 11500 reenviado | LaunchAgent com.montu.ssh-tunnel-serverx | -- |
| LiteLLM proxy | ghcr.io/berriai/litellm:main-stable | 4141 | Docker en serverX, /home/x/litellm/ | -- |

### Extensiones e integraciones activas de Pi (Mac Studio — act. 2026-08-17)

| Extensión / Herramienta | Versión | Ubicación / Tipo | Propósito |
|---|---|---|---|
| `@pi-vault/pi-guardrails` | v0.1.0 | `~/.pi/agent/extensions` (npm) | Capa de seguridad y guardrails para Pi (bloqueo de secretos, paths sensibles, comandos catastróficos, fail-closed). |
| `ast-grep` | v0.45.1 | Homebrew (`/opt/homebrew/bin/ast-grep`) | Parser local de AST y análisis estructural de código cross-language (dependencia CLI de pi-fovea). |
| `pi-fovea` | v0.18.0 | `~/.pi/agent/extensions` (npm) | Capa de contexto con "foveated heat diffusion" sobre grafo AST local para reducción de tokens de contexto por turno. |

**Wrapper `~/bin/Carlitos` (política fovea selectivo, act. 2026-08-19):** default
fovea OFF (`--exclude-tools` sobre las 4 tools de fovea), flag `--fovea` como
primer argumento la activa para tareas multi-archivo. Detalle del mecanismo y
justificación en `docs/EVALUACION_HARNESS_AGENTICOS_CARLITOS_2026-08.md`. Copia
versionada del script en `harness/carlitos/wrapper_carlitos.sh` — `~/bin` en el
Mac Studio NO está bajo git, es el único respaldo en el repo.

**Reglas duras ya aplicadas:** un solo modelo grande residente en el Mac (Qwen3-Coder-Next) · OLLAMA_KEEP_ALIVE=30m + OLLAMA_MAX_LOADED_MODELS=1 mientras Ollama coexista · timeout 180s en la ruta local de LiteLLM · llama-server sigue bindeado solo a 127.0.0.1, sin exposicion en la LAN.

**Retirado (2026-08-16, Fase 4 ejecutada):** Claude Code CLI apuntando a Ollama via
ANTHROPIC_BASE_URL — retirado como via de invocacion de modelos locales (causa raiz
documentada del incidente de 9+ horas colgadas). Ollama permanece instalado para
otros usos; Carlitos y Aurora ya corren sobre wrappers Pi contra llama-server :11500.
Limpieza de tags huerfanos (`carlitos:latest`, `aurora:latest`) completada 2026-08-20 -- ver BACKLOG-OLLAMA-CLEANUP.

---

## Migración Flash+Pro (split) y Rabín/Risko a inferencia local real — act. 2026-08-21/22

**Contexto:** Continuación del stack de la sección anterior. Todo lo de esa sección
(single process en :11500 sirviendo solo Pro, sin router) queda SUPERSEDIDO por lo
de acá. Ejecutado en su mayoría por CCa (Claude Code CLI, credenciales Pecas) bajo
diseño y supervisión de Miaude. Detalle narrativo completo en LOG_CAMBIOS_2026.md
(2026-08-21/22).

### Arquitectura actual: Flash y Pro en procesos independientes

| Componente | Puerto | Bind | LaunchAgent | Modo |
|---|---|---|---|---|
| Flash (qwen3-30b-a3b-instruct-Q4_K_M, alias `qwen3-30b-a3b-flash`) | 11500 | 192.168.1.102 (LAN, no loopback) | `cl.montuschi.llama-server.plist` | KeepAlive+RunAtLoad=true, SIEMPRE cargado |
| Pro (qwen3-coder-next-80b-a3b-Q4_K_M, alias `qwen3-coder-next-80b-pro`) | 11501 | 192.168.1.102 (LAN, no loopback) | `cl.montuschi.llama-server-pro.plist` | KeepAlive=false, RunAtLoad=false, bajo demanda vía toggle manual |
| gpt-oss-20b (MXFP4 nativa, alias `gpt-oss-20b`) | 11502 | 192.168.1.102 (LAN, no loopback) | `cl.montuschi.llama-server-gptoss.plist` | KeepAlive+RunAtLoad=true, SIEMPRE cargado — tercer proceso independiente, no participa del toggle Flash/Pro |

`-c` (contexto): Flash=65536 (mínimo duro exigido por Hermes Agent, ver más abajo),
Pro=131072 (medido en vivo con Flash descargado, deja margen razonable; n_ctx_train
real del modelo es 262144 pero no se usa completo por RAM).

**Por qué se abandonó el router consolidado (`--models-preset`, un solo proceso :11500
sirviendo ambos):** confirmado que esta build de llama-server (10280) no tiene forma
de descargar un modelo específico sin matar el proceso completo — ni por flag, ni por
endpoint HTTP (`DELETE /v1/models/{id}`, `POST /v1/models/{id}/unload` → 404 en
ambos). El único mecanismo de gestión de memoria del router es `--models-max`
(eviction automático tipo LRU), que no da control determinístico — Montu necesita un
toggle manual, no un sistema que expulse modelos según qué request llegó primero
(riesgo de thrashing si Rabín y Carlitos piden algo casi simultáneo). Se optó por dos
LaunchAgents independientes.

### Bugs de infraestructura reales encontrados y corregidos

1. **Proceso huérfano de launchd:** el LaunchAgent de producción (entonces sirviendo
   solo Pro) existía en disco con `KeepAlive=true` pero NO estaba cargado en launchd
   (`launchctl list` → "Could not find service"). Corregido con `launchctl bootstrap`
   propio durante el cutover.
2. **Binding de red incorrecto:** Flash y Pro escuchaban en `127.0.0.1` —
   inalcanzables desde serverX. Todas las pruebas de migración parecían pasar porque
   el fallback automático a OpenRouter (ver abajo) es tan transparente que enmascaró
   el fallo de red durante varias rondas de test. Corregido a `--host 192.168.1.102`
   (decisión explícita de Montu: exponer solo la interfaz LAN, no `0.0.0.0`, dado el
   plan de seguridad activo y la topología de red plana). Verificación posterior
   exigió evidencia de log del proceso real (prompt_tokens/completion_tokens
   coincidentes), no solo "llegó una respuesta".
3. **Mínimo de contexto de Hermes Agent:** Hermes exige ≥64.000 tokens de contexto
   para inicializar cualquier agente. Flash estaba en 32768 (heredado del preset de
   testing de candidatos). Subido a 65536. Costo en RAM: solo ~3.1GB adicional
   (arquitectura GQA de Qwen3, KV cache barato).
4. **Scripts de toggle con URLs desactualizadas:** `~/bin/modo-carlitos` y
   `~/bin/modo-normal` se construyeron y probaron ANTES del fix de binding de red,
   quedando con sus chequeos de salud apuntando a `127.0.0.1` — corregidos a
   `192.168.1.102`.

### Migración de Rabín y Risko (Ollama → Flash/Pro)

Configs: `/home/x/.hermes/config.yaml` (Rabín) y
`/home/x/.hermes/profiles/risko/config.yaml` (Risko), idénticos en estructura.

| Rol | Antes | Ahora |
|---|---|---|
| `model:` (primario) | Ollama :11434, `qwen3.6:35b-a3b` | Flash, `http://192.168.1.102:11500/v1`, `qwen3-30b-a3b-flash` |
| `fallback_providers[0]` | Ollama :11434, `qwen3.5:9b` ("rabin-gateway") | eliminado; cae directo a `deepseek/deepseek-v4-flash` (OpenRouter) |
| `delegation:` | Ollama :11434, `qwen3.6:35b-a3b` | Pro, `http://192.168.1.102:11501/v1`, `qwen3-coder-next-80b-pro` |

`agent.system_prompt` de ambos actualizado para reflejar la arquitectura real.

**Failover confirmado automático (código, no config):**
`agent/conversation_loop.py`, función `_try_activate_fallback()`, se dispara tras
`api_max_retries: 3` ante error de conexión/429/503/529/respuesta vacía. Probado en
vivo bajando Flash: Rabín y Risko siguieron respondiendo (~9s, vía DeepSeek) y
volvieron solos al primario al restaurar Flash.

**delegate_task con Pro apagado (confirmado limpio):** falla con `APIConnectionError`
en el primer intento, reintenta, cae al fallback (DeepSeek) en ~3s. No cuelga.

### Toggle manual Flash ↔ Pro

`~/bin/modo-carlitos` y `~/bin/modo-normal` (bash). Uso: comando suelto en Terminal
(`~/bin` ya en PATH). `modo-carlitos` baja Flash y sube Pro (Rabín/Risko caen a
fallback automático mientras tanto); `modo-normal` es el inverso. Idempotentes, con
verificación real de respuesta HTTP antes de reportar éxito. **Decisión de diseño:**
toggle manual, NO automatizado por horario — uso de Carlitos errático, no
calendarizable.

Bugs reales corregidos durante la construcción: sintaxis de `launchctl bootout`
(requiere target combinado `"${DOMAIN}/${LABEL}"`), `RunAtLoad=false` en Pro requiere
`launchctl kickstart -k` explícito tras bootstrap, falso negativo de
`set -o pipefail` + `launchctl list | grep -q` (SIGPIPE) — corregido a
`launchctl list "$LABEL" >/dev/null 2>&1` directo.

### RAM: por qué NO conviene Flash+Pro cargados simultáneamente de forma permanente

Medido en vivo: con ambos modelos cargados y KV cache real poblado, RSS combinado
~76.9GB (Flash 28.2GB + Pro 48.7GB), dejando **65MB de RAM libre dura** y solo ~9.3GB
en páginas reclamables (bajaron de ~48.8GB con Flash solo). Sin margen para backups
nocturnos, Spotlight, o updates de macOS sin forzar swap real. Dado que el failover a
DeepSeek ya es transparente (~9s), el toggle manual (un modelo cargado a la vez) es
la arquitectura correcta.

### Pendientes abiertos

- **Ollama sigue activo** (`qwen3.6:35b-a3b`, `rabin-gateway:latest`) como red de
  seguridad. Rabín y Risko ya no lo necesitan. **No verificado:** si Espinita
  depende de Ollama — chequear antes de decomisionar.
- **Modelos descartados en disco** (`qwen3.8-27b-Q4_K_M.gguf`,
  `nemotron-3-nano-omni-30b-a3b-Q4_K_XL.gguf`, ~40GB): pendientes de borrado.
- **Jan.ai:** su router interno (puerto 52383) se cayó solo durante la sesión (causa
  no investigada). Su provider `llama_server_local` sigue apuntando a :11500 —con el
  split, eso ahora es SOLO Flash. Falta un segundo provider para Pro (:11501) si se
  quiere seguir usando desde Jan.

---

## gpt-oss-20b — tercer modelo persistente en Mac Studio, respaldo para LibreChat/Jan/Rabín (act. 2026-08-26)

**Estado:** activado y persistente desde una sesión anterior a 2026-08-26 (nunca
documentado hasta ahora). Independiente del toggle Flash/Pro — corre siempre en
paralelo, en el puerto 11502 (ver tabla de arriba). Detalle completo de la
activación (specs, por qué se eligió, RAM medida) en
`MODELOS_CONVERSACIONALES_CANDIDATOS.md`.

**RAM medida (con Flash o Pro cargados simultáneamente):** Flash+gpt-oss ~16GB
libres (sano). Pro+gpt-oss solo 551MB libres (ajustado pero funcional, sin margen
para picos).

**Conectado como respaldo (2026-08-26) en:**
- **LibreChat:** endpoint custom `Mac-GPTOSS` en `/srv/librechat/librechat.yaml`
  (serverX), `http://192.168.1.102:11502/v1`. Verificado `HTTP 200`.
- **Jan (Mac Studio):** provider `llama_server_gptoss` en `settings.json`,
  `http://127.0.0.1:11502/v1`. Pendiente reinicio de Jan para que aparezca en el
  selector (no crítico).
- **Rabín (Hermes, perfil `default`):** primer ítem de `fallback_providers` en
  `/home/x/.hermes/config.yaml`, antes de DeepSeek/Nemotron vía OpenRouter,
  `provider: custom`, `http://192.168.1.102:11502/v1`. Gateway reiniciado con
  `hermes gateway restart`, verificado activo. Perfiles `nacho`/`risko` sin tocar.
- **AnythingLLM:** excluido a propósito (decisión de Montu) — ya no es la app del
  dominio público.

Detalle narrativo completo: `RISKO_LIBRECHAT_GOOGLE_WORKSPACE.md`, sección 9, y
LOG_CAMBIOS_2026.md (2026-08-26).

---

## Jan.ai — Entorno local de desarrollo (act. 2026-08-21)

| Componente | Version | Puerto | Servicio | Huella |
|---|---|---|---|---|
| Jan.ai | v0.8.4 | UI: local | App Electron | brew cask install |
| llama_server_local | llama.cpp | 11500 (192.168.1.102, ya no 127.0.0.1) | **desactualizado 2026-08-21/22:** ahora sirve Flash (qwen3-30b-a3b-flash), no Pro — Pro se movio a :11501, sin provider en Jan todavia para ese puerto | settings.json |
| ollama_local | Ollama 0.31.1 | 11434 (127.0.0.1) | qwen3.6:35b-a3b | settings.json |
| Tunel SSH (Mac -> serverX) | autossh | 8888 reenviado | LaunchAgent com.montu.ssh-tunnel-serverx | para SearXNG |
| LiteLLM proxy | ghcr.io/berriai/litellm:main-stable | 4141 | Docker en serverX, /home/x/litellm/ | para fallback a nube |

### Servidores MCP activos en Jan (mcp_config.json)

| MCP | Comando | Scope | Estado |
|---|---|---|---|
| `fetch` | `uvx mcp-server-fetch` | — | ✅ activo |
| `filesystem` | `@modelcontextprotocol/server-filesystem` | `/Users/montu/MontuMS` únicamente | ✅ activo |
| `sequential-thinking` | `@modelcontextprotocol/server-sequential-thinking` | — | ✅ activo |
| `searxng` | `npx mcp-searxng` | http://127.0.0.1:8888 (túnel) | ✅ activo |
| `risko-rag` | `npx -y mcp-remote http://192.168.1.111:8814/mcp --allow-http` | RAG OP Risk (serverX, `/home/x/ws/risko-rag-mcp/`, Docker puerto 8814) — bridge stdio→HTTP porque Jan 0.8.4 no soporta MCP remoto nativo por URL | ✅ activo (verificado 2026-08-21, ver LOG_CAMBIOS) |
| Jan Browser MCP | — | — | ❌ inactivo |
| browsermcp | — | — | ❌ inactivo |
| serper | API key paga (serper.dev) | — | ❌ inactivo (costo, anti-tesis) |

**Allow All MCP Tool Permissions:** OFF (aprobación por cada tool call)

**Modelos disponibles en Jan:**
- Qwen3-Coder-Next-80B-A3B (llama_server_local, llama.cpp)
- qwen3.6:35b-a3b (ollama_local, Ollama)
- Jan-v3.5-4B (candidato a "modelo de routing", bloqueado por Max Concurrently Loaded Models = 1)

**Bloqueo pendiente:**
- Max Concurrently Loaded Models = 1 en motor llamacpp interno de Jan
- Requerido: ≥ 2 para usar Jan-v3.5-4B como modelo de routing en paralelo con el modelo principal

---

## Backlog Técnico de Inferencia Local y Harness (act. 2026-08-20)

- **BACKLOG-OLLAMA-CLEANUP [CERRADO 2026-08-20]:** Al ejecutar la limpieza se confirmó que eran DOS tags huerfanos, no uno (el backlog original solo mencionaba `carlitos:latest`): `carlitos:latest` (18GB) y `aurora:latest` (23GB), ambos remanentes de antes de la migracion a Pi+llama-server, sin uso (`ollama ps` confirmo nada cargado en memoria antes de borrar). Borrados con `ollama rm carlitos:latest aurora:latest` -- 41GB recuperados. Quedan 5 modelos con uso real en Ollama: qwen3.6:35b-a3b, rabin-gateway:latest, gemma3:27b, qwen3-coder:30b, qwen3.5:9b.
- **BACKLOG-FOVEA-BENCHMARK [CERRADO 2026-08-18]:** Benchmark formal ejecutado sobre 15 tareas reales de solo lectura en OptiFierro-V2 (commit aa3145d593d68d9ac704934697295128043c4efd). Resultado real: tiempo prácticamente igual con y sin fovea (56.7s vs 58.7s). Tokens totales muestran a fovea 62% más caro, pero la brecha está casi enteramente explicada por `cacheRead` (contexto reutilizado, no cómputo nuevo) — comparando solo input+output frescos la diferencia cae a 3%, prácticamente idéntica. Fovea es neutro en tareas acotadas a un solo archivo, pero muestra ventaja real y grande en tareas multi-archivo (búsqueda de patrones, trazado de referencias cruzadas, estructura de directorio completo), con ahorros de tokens de hasta 3-4x en esos casos y evitó un timeout de exploración descontrolada en la condición sin fovea. Política resultante: activación selectiva de fovea para tareas multi-archivo, no adopción pareja como default. Detalle completo en LOG_CAMBIOS_2026.md (2026-08-18) y en `docs/evidencia/REPORTE_BENCHMARK_FOVEA_OPTIFIERRO_2026-08-18.md`.
- **BACKLOG-FOVEA-MUESTRA-MAYOR:** La hipótesis "ventaja de fovea en tareas multi-archivo vs neutralidad en archivo único" se construyó sobre apenas 3 casos de una muestra de 15 tareas. Queda pendiente validarla con una muestra mayor antes de convertirla en regla dura del harness (ej. activación automática de fovea por tipo de tarea). **Parte de implementación cerrada 2026-08-19:** el toggle manual ya existe y esta operativo (ver abajo); lo pendiente es solo la validacion estadistica con mas muestra.
- **BACKLOG-FOVEA-GREPMODE [NUEVO 2026-08-19]:** El hook de grep-augment de pi-fovea no tiene toggle por invocacion, solo por archivo `fovea.json`. Ver detalle en EVALUACION_HARNESS_AGENTICOS_CARLITOS_2026-08.md.
- **BACKLOG-MODEL-SWAP-BENCH [CERRADO 2026-08-20]:** Benchmark de swap de modelo ejecutado sobre 15 tareas reales de OptiFierro-V2 con fovea-selectivo por tarea, comparando Qwen3-Coder-30B-A3B-Instruct (MoE) vs Devstral-Small-2-24B-Instruct-2512 (denso). Ambos candidatos 15/15 OK, tool-calling verificado. Resultado: MoE 68.0s/tarea promedio (~17.2 tok/s salida) vs denso 106.9s/tarea promedio (~9.7 tok/s salida) — confirma que el modelo denso es más lento pese a tener menos parámetros totales (24B vs 30B). Ningún candidato reemplazó a producción en esta pasada (decisión pendiente de evaluación de calidad, fuera de alcance de este benchmark). El intento nocturno previo (2026-08-19) murió sin completar nada más allá de la descarga del candidato 1, por un bug de razonamiento del agente (creyó que existía un mecanismo de notificación en background que no existe en invocaciones headless de un solo turno) — ver LOG_CAMBIOS_2026.md (2026-08-19/20) para el RCA completo. Detalle en `docs/evidencia/REPORTE_BENCHMARK_MODEL_SWAP_2026-08-19.md`.
- **BACKLOG-BIBLIOTECA-PATHS [CERRADO 2026-08-19 - diagnostico corregido, no era el bug que parecia]:** RCA mas profundo revelo que NO era un bug de `indexador.py`: los archivos duplicados de raiz (`MontuMS/LOG_CAMBIOS_2026.md`, `MontuMS/INVENTARIO_MAESTRO.md`) ya habian sido borrados del disco (ver COMO_USAR_LA_BIBLIOTECA.md seccion 7), y las filas "duplicadas" en el catalogo eran huerfanas de esos archivos ya inexistentes -- se limpiaron solas via `limpiar_huerfanos()` en el reindex de la sesion 2026-08-19 (parte 1, G2). Confirmado con query directa: hoy el catalogo solo tiene `docs/LOG_CAMBIOS_2026.md` y `docs/INVENTARIO_MAESTRO.md`, sin duplicados. El item original habia mezclado esto con el problema real de `docs/evidencia/` no cubierta, que era un bug distinto (ver BACKLOG-BIBLIOTECA-APPLEDOUBLE, cerrado en el mismo commit, para el detalle del fix de recursividad).
- **BACKLOG-BIBLIOTECA-APPLEDOUBLE [CERRADO 2026-08-19]:** Corregido en `indexador.py`: se filtran archivos con prefijo `._` antes de indexar (`encontrados = [p for p in encontrados if not p.name.startswith("._")]`). Ademas se aprovecho el mismo cambio para hacer el scan de `docs/` recursivo (`SCAN_DIRS_RECURSIVE`), cerrando tambien la cobertura faltante de `docs/evidencia/`. Verificado: reindex post-fix elimino las 4 filas huerfanas previas, cero filas AppleDouble nuevas, y `docs/evidencia/REPORTE_BENCHMARK_FOVEA_OPTIFIERRO_2026-08-18.md` ahora indexado (3 secciones). Backup pre-fix en `/tmp/indexador.py.pre-fix-2026-08-19.bak` en serverX.
- **BACKLOG-CHATGPT-LUNA-EVAL:** Idea lateral: evaluar ChatGPT/GPT-5.6 Luna con cuenta gratuita como cuarta pata del ecosistema de agentes para absorber tareas sin consumir tokens de Anthropic (tópico para sesión dedicada, sin más detalle por ahora).

---

- **BACKLOG-OLLAMA-DECOMISION [NUEVO 2026-08-22]:** Rabin/Risko migrados completamente a Flash/Pro (primario, fallback, delegacion). Falta verificar si Espinita depende de Ollama antes de decomisionar. Ver seccion "Migracion Flash+Pro" para detalle.
- **BACKLOG-MODELOS-DESCARTADOS-CLEANUP [NUEVO 2026-08-22]:** Borrar `qwen3.8-27b-Q4_K_M.gguf` y `nemotron-3-nano-omni-30b-a3b-Q4_K_XL.gguf` (~40GB) del Mac Studio, pendiente confirmacion de que no se necesitan para mas pruebas.
- **BACKLOG-JAN-PRO-PROVIDER [NUEVO 2026-08-22]:** Jan.ai solo tiene provider para :11500 (ahora Flash). Agregar segundo provider para Pro (:11501) si se quiere seguir usando Pro desde Jan.
- **BACKLOG-PI-PROVIDER-FIX [CERRADO 2026-08-22]:** `~/.pi/agent/models.json`
  (provider `llama-local`, usado por `~/bin/Carlitos` y `~/bin/Aurora`) tenia el
  mismo problema que Jan.ai y no habia quedado registrado. Corregido: `baseUrl`
  ahora apunta a `http://192.168.1.102:11501/v1`. Verificado en vivo (ver
  LOG_CAMBIOS_2026.md 2026-08-22).
- **BACKLOG-LLAMATEST1-CLEANUP [CERRADO 2026-08-22]:** provider `llama-test-1` eliminado de `~/.pi/agent/models.json` — candidato de test ya descartado, generaba confusion de puerto con Pro. `llama-test-2` se dejo intacto (sigue en evaluacion).

**Fin del documento (act 2026-08-22)**

