# HALLAZGOS_INFRAESTRUCTURA.md
**Fecha del levantamiento:** 2026-08-24 22:30 CLST (America/Santiago)
**Principio rector:** 100% data viva extraída mediante comandos de terminal ejecutados directamente contra el Mac Studio y serverX.

---

## 1. Hosts y Hardware

| Host | Hostname | OS / Kernel | CPU | RAM Total | RAM Usada / Disponible | IP(s) LAN | Rol Principal |
|---|---|---|---|---|---|---|---|
| **Mac Studio** | `Mac-Studio-de-Montu.local` | macOS 26.5 (Build 25F71, Darwin 25.5.0 arm64) | Apple M2 Max | 96 GB (103,079,215,104 B) | ~35 GB ocupada / ~61 GB libre | `192.168.1.102` (en0), `192.168.1.36` (en1) | Estación principal, inferencia LLM local (Flash/Pro), STT, desarrollo |
| **serverX** | `serverx` | Ubuntu 24.04.4 LTS (Linux 6.8.0-136-generic x86_64) | Intel Xeon E5-2673 v3 @ 2.40GHz (24 vCPUs) | 31 GiB | 8.5 GiB usada / 22 GiB disponible | `192.168.1.111` (enp3s0) | Servidor de cómputo, Docker, gateways Hermes, RAG, tunnels, storage |

---

## 2. Servicios Docker (serverX)

| Contenedor ID | Nombre | Imagen | Estado | Puertos Publicados (Host -> Container) | Red Docker | Propósito |
|---|---|---|---|---|---|---|
| `f64a57d05a72` | `LibreChat` | `registry.librechat.ai/danny-avila/librechat:latest` | Up (running) | `0.0.0.0:3080->3080/tcp` | `librechat_default` (172.31.0.8) | Interfaz web de chat multi-modelo y multi-agente |
| `28c4567b690e` | `google-workspace-mcp` | `google-workspace-mcp:local` | Up (unhealthy - OAuth pend.) | `192.168.1.111:8815->8815/tcp` | `librechat_default` (172.31.0.5) | MCP FastMCP Google Workspace (Gmail, Drive, Docs, etc.) |
| `e920dd4601bb` | `rag_api` | `registry.librechat.ai/danny-avila/librechat-rag-api-dev-lite:latest` | Up (running) | Interno | `librechat_default` (172.31.0.6) | API RAG nativa de LibreChat (File Search) |
| `e2f336b6697d` | `admin-panel` | `registry.librechat.ai/clickhouse/librechat-admin-panel:latest` | Up (healthy) | `0.0.0.0:3000->3000/tcp` | `librechat_default` (172.31.0.7) | Panel de administración LibreChat |
| `b8a72384b4ba` | `vectordb` | `pgvector/pgvector:0.8.0-pg15-trixie` | Up (running) | `5432/tcp` (interno) | `librechat_default` (172.31.0.3) | Base de datos vectorial PostgreSQL + pgvector |
| `f846c222468f` | `chat-mongodb` | `mongo:8.0.20` | Up (running) | `27017/tcp` (interno) | `librechat_default` (172.31.0.2) | Base de datos documental para historial de chat |
| `c0b54d8c970e` | `chat-meilisearch` | `getmeili/meilisearch:v1.35.1` | Up (running) | `7700/tcp` (interno) | `librechat_default` (172.31.0.4) | Motor de búsqueda de texto completo |
| `4eccbcfd96fd` | `anythingllm` | `mintplexlabs/anythingllm:latest` | Up (healthy) | `127.0.0.1:3001->3001/tcp` | `anythingllm_default` (172.30.0.2) | Suite RAG multi-usuario privada |
| `c97b1aee1637` | `hermes-hub-backend` | `hermes-hub-backend` | Up (running) | Interno | `hermes-hub_hermes-hub-net` (172.23.0.3) | Backend API de Hermes Hub |
| `10b22bd405c1` | `risko-rag-mcp` | `risko-rag-mcp-risko-rag-mcp` | Up (running) | `0.0.0.0:8814->8814/tcp` | `risko-rag-mcp_default` (172.29.0.2) | FastMCP Server para RAG OP Risk (búsqueda híbrida FTS5+BGE-M3) |
| `fbcfef9d7d72` | `litellm` | `ghcr.io/berriai/litellm:main-stable` | Up (running) | Interno | `bridge` | Proxy y router LLM |
| `b26d73913f5e` | `biblioteca-mcp` | `biblioteca-mcp-biblioteca-mcp` | Up (running) | `0.0.0.0:8813->8813/tcp` | `biblioteca-mcp_default` (172.28.0.2) | MCP Server para catálogo técnico MontuMS (catalogo.db) |
| `fe0755b7fb98` | `visual-voice` | `visual-voice-visualvoice` | Up (running) | `0.0.0.0:8502->8000/tcp` | `visual-voice_default` (172.20.0.2) | Aplicación interactiva de voz/audio |
| `d3e5cae7f58f` | `oprisk-intranet` | `nginx:alpine` | Up (running) | `127.0.0.1:3003->80/tcp` | `oprisk-intranet_default` (172.18.0.2) | Frontend Intranet OP Risk (placeholder) |
| `d0f905ce6dfe` | `oprisk-backend` | `oprisk-backend-oprisk-backend` | Up (running) | `127.0.0.1:8092->8090/tcp` | `oprisk-net` (172.27.0.2) | Backend servicios OP Risk |
| `9cb3736fb00a` | `op-risk-nextcloud` | `nextcloud:28-apache` | Up (running) | `0.0.0.0:8090->80/tcp` | `op-risk_oprisk-net` (172.26.0.2) | Servidor de archivos Nextcloud OP Risk |
| `51d4e91b0ab2` | `searxng` | `searxng/searxng:latest` | Up (running) | `127.0.0.1:8888->8080/tcp` | `searxng_default` (172.25.0.2) | Metabuscador privado (no logging) |
| `9575cb9b1efb` | `web` | `nginx:1.27-alpine` | Up (running) | `0.0.0.0:8080->80/tcp` | `oprisk-net` (172.27.0.3), `web_default` (172.22.0.3) | Servidor web reverse proxy para sitios estáticos |
| `809466cc3219` | `pihole` | `pihole/pihole:latest` | Up (healthy) | `192.168.1.111:53->53/tcp|udp`, `0.0.0.0:8081->80/tcp` | `pihole_default` (172.24.0.2) | DNS perimetral y bloqueo de publicidad/rastreo |
| `72f2024821cb` | `hermes-hub-frontend` | `nginx:alpine` | Up (running) | `0.0.0.0:8750->80/tcp` | `hermes-hub_hermes-hub-net` (172.23.0.2) | Frontend UI de Hermes Hub |
| `00a22149cee6` | `retroassembly` | `arianrhodsandlot/retroassembly:latest` | Up (running) | `0.0.0.0:8088->8000/tcp` | `web_default` (172.22.0.2) | Emulador web RetroAssembly |
| `f7880b7f44c8` | `portainer` | `portainer/portainer-ce:latest` | Up (running) | `0.0.0.0:9000->9000/tcp` | `bridge` | Gestión de contenedores Docker |
| `6a7da7449cda` | `pegas_v2` | `pegas_v2-app` | Up (healthy) | `0.0.0.0:8000->8000/tcp` | `pegas_v2_default` (172.19.0.2) | Aplicación Pegas V2 |
| `0b5325bd8474` | `cutx-app` | `cutx-cutx-app` | Exited (128) 6 weeks ago | Ninguno | `cutx_default` (vacía) | Reemplazado por Pistólogo nativo en Mac Studio |

---

## 3. Servicios Nativos y LaunchAgents (Mac Studio)

| Label LaunchAgent / Servicio | PID | Estado / Exit Code | KeepAlive | RunAtLoad | Comando / Binario | Puerto / Recurso |
|---|---|---|---|---|---|---|
| `cl.montuschi.llama-server` | 28697 | Activo (running) | **True** | **True** | `/opt/homebrew/bin/llama-server -m /Users/montu/models/qwen3-30b-a3b-instruct-Q4_K_M.gguf --host 192.168.1.102 --port 11500 -c 65536 --alias qwen3-30b-a3b-flash --no-ui` | `192.168.1.102:11500` (Flash) |
| `cl.montuschi.llama-server-pro` | - | Inactivo (bootout) | **False** | **False** | `/opt/homebrew/bin/llama-server -m /Users/montu/models/qwen3-coder-next-80b-a3b-Q4_K_M.gguf --host 192.168.1.102 --port 11501 -ngl 999 --alias qwen3-coder-next-80b-pro --no-ui -c 131072` | `192.168.1.102:11501` (Pro) |
| `cl.montuschi.stt-mac` | 16838 | Activo (running) | **True** | **True** | `/opt/homebrew/Cellar/python@3.14/.../Python /Users/montu/stt-mac/venv/bin/uvicorn main:app --host 0.0.0.0 --port 8765` | `0.0.0.0:8765` (whisper-large-v3-mlx) |
| `cl.montuschi.pistologo` | 850 | Activo (running) | **True** | **True** | `/Users/montu/pistologo/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8600` | `0.0.0.0:8600` (FastAPI) |
| `cl.montuschi.agy-relay` | 854 | Activo (running) | **True** | **True** | `/usr/bin/python3 /Users/montu/relays/agy_relay/agy_relay.py` | `127.0.0.1:8766` (HTTP Relay a agy CLI) |
| `com.montu.ssh-tunnel-serverx` | 7204 | Activo (running) | **True** | **True** | `/opt/homebrew/bin/autossh -M 0 -N -R 127.0.0.1:11500:127.0.0.1:11500 -R 127.0.0.1:8766:127.0.0.1:8766 -L 127.0.0.1:8888:127.0.0.1:8888 x@192.168.1.111` | Reenvíos SSH bidireccionales |
| `homebrew.mxcl.ollama` | 855 | Activo (running) | **True** | **True** | `/opt/homebrew/opt/ollama/bin/ollama serve` | `127.0.0.1:11434` / LAN |
| `cl.montuschi.nfs.serverx` | - | Finalizado (0) | **False** | **True** | `/bin/sh -c mkdir -p ... && mount_nfs 192.168.1.111:...` | Montajes `/Users/montu/{MiauNube,MontuMS,ServerX-Home}` |
| `cl.montuschi.ollama-warmup` | - | Finalizado (0) | **False** | **True** | `sleep 30 && curl http://127.0.0.1:11434/api/generate ...` | Precarga de memoria en arranque |

---

## 4. Tareas Programadas, Timers y Crons

| Host | Tipo | Nombre / Unidad | Frecuencia / Horario | Comando / Script Ejecutado | Último Resultado | Próxima Ejecución |
|---|---|---|---|---|---|---|
| **serverX** | Systemd User Timer | `risko-rag-sync.timer` | Cada 12h (08:00 y 20:00 CLST) | `/home/x/ws/risko-rag/sync_incremental.sh` | Success (2026-08-24 20:00:49, duró ~11s) | Tue 2026-08-25 08:00:00 CLST |
| **serverX** | Systemd User Timer | `launchpadlib-cache-clean.timer` | Diario (19:32 CLST) | `launchpadlib-cache-clean.service` | Success (2026-08-24 19:32:43) | Tue 2026-08-25 19:32:43 CLST |
| **serverX** | Systemd System Timer | `sigad-extraccion-diaria.timer` | Diario (06:00 CLST) | `sigad-extraccion-diaria.service` | Success (2026-08-24 06:00:23) | Tue 2026-08-25 06:00:00 CLST |
| **serverX** | Systemd System Timer | `sysstat-collect.timer` | Cada 10 min | `/usr/lib/sysstat/sa1 1 1` | Success | Cada 10 min |
| **serverX** | Systemd System Timer | `sysstat-summary.timer` | Diario (00:07 CLST) | `/usr/lib/sysstat/sa2 -A` | Success (2026-08-24 00:07:03) | Tue 2026-08-25 00:07:00 CLST |
| **serverX** | Systemd System Timer | `e2scrub_all.timer` | Semanal (Dom 03:10 CLST) | `e2scrub_all.service` | Success (2026-08-23 03:10:33) | Sun 2026-08-30 03:10:38 CLST |
| **serverX** | Crontab (usuario `x`) | `@reboot socat` | Al reiniciar host | `/usr/bin/socat TCP-LISTEN:3389,fork,reuseaddr TCP:192.168.122.210:3389 > /home/x/rdp-forward.log 2>&1` | Running (PID 1604) | Continuo |
| **Mac Studio** | LaunchAgent Calendar | `com.google.GoogleUpdater.wake` | Cada 3600s (1 hora) | `/Users/montu/Library/.../GoogleUpdater --wake-all` | Success | Cada hora |

---

## 5. Inventario de Servidores y Clientes MCP

| Servidor / Conector MCP | Host / Ubicación | Transporte / Tipo | Puerto / Comando | Consumidores / Clientes Activos | Herramientas / Funcionalidad |
|---|---|---|---|---|---|
| `risko-rag-mcp` | serverX (`/home/x/ws/risko-rag-mcp`) | Streamable-HTTP / Docker | `http://192.168.1.111:8814/mcp` | 1. LibreChat (serverX)<br>2. Jan.ai (Mac Studio) | `consultar_rag_op_risk`: búsqueda híbrida (FTS5 + BGE-M3) sobre 23 docs / 1651 fragmentos |
| `biblioteca-mcp` | serverX (`/home/x/ws/biblioteca-mcp`) | Streamable-HTTP / Docker | `http://0.0.0.0:8813/` (FastMCP) | Configurado para agentes y clientes locales | Consulta y búsqueda sobre `catalogo.db` (456 documentos indexados) |
| `google-workspace-mcp` | serverX (`/srv/google-workspace-mcp`) | Streamable-HTTP / Docker | `http://google-workspace-mcp:8815/mcp` | LibreChat (serverX) | Conector Google Workspace (Gmail, Drive, Calendar, Docs, etc.) con OAuth2 |
| `antigravity` | Mac Studio (`~/Library/Python/3.9/bin`) | Stdio | `agy-mcp-server` | Claude Desktop (Mac Studio) | Exposición de herramientas de Antigravity hacia Claude Desktop |
| `desktop-commander` | Mac Studio | Stdio | `npx -y @wonderwhy-er/desktop-commander@latest` | Claude Desktop (Mac Studio) | Control de sistema de escritorio y automatización |
| `filesystem` | Mac Studio | Stdio | `npx -y @modelcontextprotocol/server-filesystem /Users/montu/MontuMS` | Jan.ai (Mac Studio) | Acceso restringido al filesystem del repo MontuMS |
| `fetch` | Mac Studio | Stdio | `uvx mcp-server-fetch` | Jan.ai (Mac Studio) | Descarga y procesamiento de URLs web |
| `sequential-thinking` | Mac Studio | Stdio | `npx -y @modelcontextprotocol/server-sequential-thinking` | Jan.ai (Mac Studio) | Razonamiento estructurado paso a paso |
| `searxng` | Mac Studio | Stdio | `npx -y mcp-searxng` (apunta a `http://127.0.0.1:8888`) | Jan.ai (Mac Studio) | Búsqueda web privada a través del túnel SSH a SearXNG |

---

## 6. Red, Ingress Cloudflare y DNS

| Subdominio / Hostname | Servicio Destino Local | Túnel / Mecanismo | IP DNS Pública (Cloudflare Edge) | IP Pi-hole (Local) | Estado DNS / Tráfico |
|---|---|---|---|---|---|
| `montuschi.cl/api*` | `http://localhost:5000` (serverX) | Cloudflare Tunnel `0e4cee29` | `172.67.220.131`, `104.21.17.36` | `104.21.17.36` | Activo (Backend PIA) |
| `montuschi.cl` / `www` | `http://localhost:8080` (serverX) | Cloudflare Tunnel `0e4cee29` | `172.67.220.131`, `104.21.17.36` | `104.21.17.36` | Activo (Nginx Web) |
| `tablero.montuschi.cl` | `http://localhost:8080` (serverX) | Cloudflare Tunnel `0e4cee29` | `172.67.220.131`, `104.21.17.36` | `172.67.220.131` | Activo (El Tablero) |
| `ssh.montuschi.cl` | `ssh://192.168.1.111:22` | Cloudflare Tunnel `0e4cee29` | `172.67.220.131`, `104.21.17.36` | `172.67.220.131` | Activo (SSH Zero Trust) |
| `pegas.montuschi.cl` | `http://192.168.1.111:8000` (serverX) | Cloudflare Tunnel `0e4cee29` | `172.67.220.131`, `104.21.17.36` | `172.67.220.131` | Activo (Pegas V2) |
| `visual-voice.montuschi.cl`| `http://192.168.1.111:8502` (serverX) | Cloudflare Tunnel `0e4cee29` | `172.67.220.131`, `104.21.17.36` | `104.21.17.36` | Activo (Visual Voice) |
| `optifierro.montuschi.cl` | `http://192.168.1.111:8503` (serverX) | Cloudflare Tunnel `0e4cee29` | `172.67.220.131`, `104.21.17.36` | `172.67.220.131` | Activo (Streamlit OptiFierro) |
| `pistologo.montuschi.cl` | `http://192.168.1.102:8600` (Mac Studio)| Cloudflare Tunnel `0e4cee29` | **Sin registro DNS en Cloudflare** | **Sin resolución** | Ingress configurado; requiere CNAME en Cloudflare |
| `docs.risk.montuschi.cl` | `http://localhost:8090` (serverX) | Cloudflare Tunnel `0e4cee29` | `172.67.220.131`, `104.21.17.36` | `104.21.17.36` | Activo (Nextcloud) |
| `docs.oprisk.cl` | `http://localhost:8090` (serverX) | Cloudflare Tunnel `0e4cee29` | `104.21.42.20`, `172.67.199.6` | `104.21.42.20` | Activo (Nextcloud) |
| `risk.montuschi.cl` | `http://localhost:8080` (serverX) | Cloudflare Tunnel `0e4cee29` | `104.21.17.36`, `172.67.220.131` | `172.67.220.131` | Activo (Landing OP Risk) |
| `oprisk.cl` / `www` | `http://localhost:8080` (serverX) | Cloudflare Tunnel `0e4cee29` | `104.21.42.20`, `172.67.199.6` | `104.21.42.20` | Activo (Sitio OP Risk) |
| `intranet.oprisk.cl` | `http://localhost:3003` (serverX) | Cloudflare Tunnel `0e4cee29` | `104.21.42.20`, `172.67.199.6` | `172.67.199.6` | Activo (Intranet OP Risk) |
| `eta.montuschi.cl` | `http://192.168.1.111:8701` (serverX) | Cloudflare Tunnel `0e4cee29` | `104.21.17.36`, `172.67.220.131` | `172.67.220.131` | Activo (ETA tracking) |
| `ia.montuschi.cl` | `http://localhost:3001` (serverX) | Cloudflare Tunnel `0e4cee29` | `104.21.17.36`, `172.67.220.131` | `172.67.220.131` | Activo (AnythingLLM) |
| `gauth.montuschi.cl` | `http://192.168.1.111:8815` (serverX) | Declarado en `/srv/cloudflared/config.yml` | **Sin registro DNS en Cloudflare** | **Sin resolución** | Pendiente sincronizar a `/etc/cloudflared/config.yml` y crear DNS |

**Verificación perimetral de Router GTD (IP Pública 190.196.173.71):**
Puertos 21, 22, 23, 25, 53, 80, 443, 8080, 8443, 3389, 8000, 8888, 11434, 11500 escaneados.
Resultado: **0 puertos abiertos expuestos directamente a internet**.\n