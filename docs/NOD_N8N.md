# Nod y n8n — asistente personal y automatización (referencia canónica)

**Vigente desde:** 2026-11-30 · **Mantiene:** Miaude (bibliotecario) · **Relacionados:** `LLM_LOCALES_COMO_ACCEDER.md`, `INVENTARIO_MAESTRO.md`, `LOG_CAMBIOS_2026.md`

## 1. Qué es cada uno y dónde vive

| Pieza | Qué es | Dónde corre | Cómo se accede |
|---|---|---|---|
| **n8n** | Motor de workflows y automatización (webhooks, cron, integraciones) | serverX, Docker (`~/apps/n8n`) | `http://192.168.1.111:5678` (solo LAN) |
| **Nod** | Agente personal open source del equipo de n8n (github.com/n8n-io/nod): chat, memoria, tareas programadas, navegador y workspace propios, apps (Gmail, Calendar, Slack, Notion, web) | Mac Studio, app de escritorio nativa (sin Docker) | `/Applications/Nod.app`; datos en `~/.nod-desktop/` |
| **llama-schema-proxy** | Proxy propio que corrige los esquemas de herramientas que Nod manda a llama-server | Mac Studio, LaunchAgents | `127.0.0.1:11514` (→ Carlitos3.6) y `127.0.0.1:11515` (→ Carlitos3.8) |

**Analogía:** n8n es la base rítmica (bajo y batería): siempre encendida en el servidor, recibiendo webhooks. Nod es el solista que Montu toca a diario en el Mac Studio, cerca de la RAM y de los modelos locales. Nod puede llamar a webhooks de n8n para lo que deba correr 24/7.

## 2. Decisión de arquitectura: Nod en el Mac Studio, no en serverX (2026-11-30)

Montu usará Nod a diario desde el Mac Studio. Se evaluaron las dos opciones:

| Criterio | Mac Studio (app desktop) | serverX (self-host Docker) |
|---|---|---|
| RAM | 96 GB, holgado | ~10 GB libres de 31; Nod pide partir con 2 CPU / 8 GB / 50 GB |
| Puertos | Sin conflicto | 80/443 ocupados por el nginx de Dify (`docker-nginx-1`): el perfil HTTPS de Nod (Caddy) no aplica |
| Riesgo | Aislado | El runtime de Nod controla contenedores (Docker restringido) en el mismo host que producción |
| Modelos locales | Misma máquina que llama-server | Un salto de red más |
| Disponibilidad | Corre mientras el Mac esté encendido y con sesión iniciada | 24/7 |

**Elegido:** app de escritorio en el Mac Studio. **Limitación aceptada:** tras un reinicio o corte de luz, Nod no corre hasta que Montu inicia sesión (FileVault desactiva el login automático). Tareas programadas atrasadas se ejecutan una vez al volver. Si alguna tarea debe correr con el Mac apagado, va a n8n.

**Migración futura:** la app permite "Connect to a server" (self-host). No está documentado si los datos locales migran a un servidor; asumir que no.

## 3. n8n en serverX

- **Versión:** 2.49.8 (fijada en `.env`; era `latest` estable al 2026-11-30).
- **Carpeta:** `/home/x/apps/n8n/` → `compose.yml`, `.env` (chmod 600), `db/` (PostgreSQL), `data/` (`/home/node/.n8n`), `files/` (visible en n8n como `/files`).
- **Contenedores:** `n8n` (imagen `docker.n8n.io/n8nio/n8n:${N8N_VERSION}`) y `n8n-postgres` (`postgres:16-alpine`), red `n8n_default`, `restart: unless-stopped`.
- **Publicación:** `192.168.1.111:5678` (solo LAN). Sin Cloudflare todavía, así que los webhooks solo sirven dentro de la red local.
- **Variables relevantes:** `N8N_HOST=192.168.1.111`, `WEBHOOK_URL=http://192.168.1.111:5678/`, `N8N_SECURE_COOKIE=false` (necesario por HTTP en LAN), `GENERIC_TIMEZONE` y `TZ` = `America/Santiago`, `N8N_RUNNERS_ENABLED=true`, diagnósticos y personalización desactivados.
- **No activado:** el sandbox y el Instance AI (asistente IA de n8n), que requieren servicios extra (`sandbox-api`, runner privilegiado, SearXNG) y una clave de un proveedor de modelos.
- **Secretos:** `POSTGRES_PASSWORD` y `N8N_ENCRYPTION_KEY` se generaron en el servidor con `openssl rand` y nunca salieron de `.env`. **Respaldar `.env`:** sin `N8N_ENCRYPTION_KEY` las credenciales guardadas en n8n son irrecuperables.
- **Consumo medido:** n8n ~720 MB, PostgreSQL ~55 MB.

**Operación:**
```bash
cd ~/apps/n8n
docker compose ps
docker compose logs --tail 50 n8n
curl -s -o /dev/null -w "%{http_code}\n" http://192.168.1.111:5678/healthz   # 200
```
**Actualizar:** cambiar `N8N_VERSION` en `.env` (revisar breaking changes de n8n), luego `docker compose pull && docker compose up -d`.

## 4. Nod en el Mac Studio

- **Instalación:** DMG `nod-arm64.dmg` desde los releases de `n8n-io/nod`, modo **Get started** (asistente local).
- **Datos:** `~/.nod-desktop/<profile id>` (base de datos, workspace, navegador).
- **Persistencia:** Open at login + "Keep this computer awake when plugged in" activados (necesarios para tareas programadas y canales).
- **Modelos:** proveedor **OpenAI-compatible**, sin API key, **siempre vía proxy** (§5):

| Conexión en Nod | Modelo | Destino real |
|---|---|---|
| `http://127.0.0.1:11515/v1` | `carlitos3-8` (primario; thinking OFF en servidor) | llama-server `192.168.1.102:11505` |
| `http://127.0.0.1:11514/v1` | `carlitos3-6` (secundario; thinking ON) | llama-server `192.168.1.102:11504` |

- **Por qué 3.8 primario:** el modelo decide cuándo Nod pide confirmación antes de actuar; 3.8 (27B denso) sin thinking no gasta contexto en razonar cada paso de herramientas. 3.6 tiene thinking ON y Nod no manda `chat_template_kwargs` para apagarlo. Criterio de diseño, no benchmark.
- **Requisitos de Nod sobre el modelo:** tool calling obligatorio y contexto ≥ 64.000 tokens. Ambos Carlitos cumplen: 65.536 por slot (verificado con `/props`). Si Nod olvida herramientas en conversaciones largas, sospechar del contexto.
- **Nunca usar** `http://localhost:11434/v1` (lo propone Nod por defecto; es Ollama, dado de baja) ni `localhost:1150x` (llama-server escucha solo en la IP LAN).
- **Recursos compartidos:** cada llama-server tiene 4 slots compartidos con Hermes (Rabín, Nacho, Risko), LibreChat, Dify, La Biblioteca y Estudio de Video.

## 5. llama-schema-proxy (fix "failed to parse grammar")

**Síntoma (2026-11-30):** Nod mostraba en ambas conexiones `400: HTTP 400; type: invalid_request_error; Failed to initialize samplers: failed to parse grammar`. LibreChat con Carlitos3.6 funcionaba bien.

**RCA (log `/tmp/llama-server-carlitos36.err`):**
- Con herramientas, llama-server compila los esquemas JSON de las tools a una gramática GBNF (formato XML de tool calls de Qwen).
- La tool `task` de Nod declara `wakeCheck.target` (string **dentro de un objeto**) con `maxLength: 2000` → regla `char{1,2000}`.
- llama.cpp build 10280 rechaza esa regla: `parse: error parsing grammar: number of rules that are going to be repeated multiplied by the new repetition exceeds sane defaults` (límite de complejidad del parser, introducido como protección DoS).
- LibreChat no falla porque no manda esa herramienta.
- **Reproducido con peticiones mínimas a :11504:** string anidado con maxLength 256 → 200; 1000 → 200; 2000 → 400. Un string de primer nivel con maxLength 2000 no falla (va como `xml-arg-string`).
- Problema conocido de llama.cpp (issues #25923, #25895), sin fix confirmado → no se actualiza llama.cpp a ciegas (afectaría a todos los consumidores).

**Fix:** proxy propio, solo para Nod, sin tocar llama-server ni otros consumidores.
- **Código:** `/Users/montu/apps/llama-schema-proxy/proxy.py` (Python estándar, sin dependencias, `/usr/bin/python3`).
- **Qué hace:** en `tools` y `response_format`, elimina todo `maxLength` > 1000; reenvía la petición y devuelve la respuesta tal cual (streaming SSE con chunked, timeout de backend 900 s). Registra en stderr `[proxy] maxLength removidos: N`.
- **Costo:** se pierde esa validación de longitud en el esquema; Nod valida los argumentos por su cuenta.
- **Instancias (LaunchAgents en `~/Library/LaunchAgents/`, RunAtLoad + KeepAlive):**

| LaunchAgent | Escucha | Backend | Log |
|---|---|---|---|
| `cl.montuschi.llama-schema-proxy-36` | `127.0.0.1:11514` | `http://192.168.1.102:11504` | `/tmp/llama-schema-proxy-36.err` |
| `cl.montuschi.llama-schema-proxy-38` | `127.0.0.1:11515` | `http://192.168.1.102:11505` | `/tmp/llama-schema-proxy-38.err` |

- **Prueba de aceptación:** directo a :11504 → 400; vía proxy :11514 → 200; streaming OK.

**Operación:**
```bash
launchctl list | grep schema-proxy
curl -s http://127.0.0.1:11514/v1/models | head -c 60; echo
curl -s http://127.0.0.1:11515/v1/models | head -c 60; echo
tail -5 /tmp/llama-schema-proxy-38.err
launchctl kickstart -k gui/$(id -u)/cl.montuschi.llama-schema-proxy-38   # reiniciar
```

**Criterio de retiro:** cuando una versión nueva de llama.cpp acepte una petición con un string anidado `maxLength: 2000` directo al puerto del modelo (repetir la prueba de §5), apuntar Nod de vuelta a `192.168.1.102:1150x` y hacer `launchctl bootout` de ambos LaunchAgents.

## 6. Pendientes

- **n8n vía Cloudflare Tunnel + Access** (subdominio propio) para webhooks externos y para que Nod/servicios lo llamen fuera de la LAN. Requiere editar `/etc/cloudflared/config.yml`; hacerlo con Montu presente (un error ahí deja sin acceso externo a todos los servicios).
- **Respaldo** de `~/apps/n8n/.env` y de `~/.nod-desktop/` dentro de la rutina de backups.
- **Integración Nod ↔ n8n:** definir qué tareas van a Nod (interactivas, asistente) y cuáles a n8n (24/7, webhooks).
- **Revisar periódicamente** si llama.cpp corrigió el límite de gramática (criterio de retiro del proxy).
