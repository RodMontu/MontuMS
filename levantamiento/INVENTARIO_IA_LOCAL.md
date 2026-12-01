# INVENTARIO_IA_LOCAL.md
**Fecha del levantamiento:** 2026-08-24 22:30 CLST (America/Santiago)
**Hosts evaluados:** Mac Studio M2 Max (192.168.1.102) y serverX (192.168.1.111)

---

## 1. Aplicaciones de IA de Escritorio (Mac Studio)

| Aplicación | Versión Real | Configuración / Ubicación | Servidores MCP Configurados | Rol Principal |
|---|---|---|---|---|
| **Claude Desktop** | `1.34493.1` | `/Applications/Claude.app`<br>Config: `~/Library/Application Support/Claude/claude_desktop_config.json` | 1. `antigravity`: `/Users/montu/Library/Python/3.9/bin/agy-mcp-server`<br>2. `desktop-commander`: `npx @wonderwhy-er/desktop-commander` | Interfaz interactiva de chat con Miaude (Claude Sonnet 5 / 3.7) y puente MCP a herramientas locales |
| **Antigravity (IDE)**| `2.8.1` | `/Applications/Antigravity.app` | Builtin skills y plugins del ecosistema Antigravity | IDE agéntico principal de desarrollo y ejecución de tareas complejas |
| **Jan.ai** | `0.8.4` | `/Applications/Jan.app`<br>Config: `~/Library/Application Support/Jan/data/mcp_config.json` | 1. `fetch` (uvx)<br>2. `filesystem` (/Users/montu/MontuMS)<br>3. `sequential-thinking` (npx)<br>4. `searxng` (http://127.0.0.1:8888)<br>5. `risko-rag` (http://192.168.1.111:8814/mcp) | Entorno local de desarrollo y experimentación con modelos GGUF y MCPs locales |
| **ChatGPT Desktop** | `26.818.61809` | `/Applications/ChatGPT.app` | Nativo OpenAI | Consulta de soporte y subgerencia secundaria |

---

## 2. Modelos Locales en Disco

### 2.1 Modelos GGUF (Mac Studio)
Ubicación principal: `/Users/montu/models/` y `/Users/montu/models-test/`

| Archivo de Modelo | Tamaño | Arquitectura / Cuantización | Servidor / Puerto Asociado | Rol y Estado Operativo |
|---|---|---|---|---|
| `qwen3-30b-a3b-instruct-Q4_K_M.gguf` | 17 GB | MoE / Q4_K_M | `llama-server` (`:11500`) | **Flash (Producción diaria)**: Modelo primario de inferencia rápida para Hermes (Rabín, Risko) y LibreChat. Activo 24/7. |
| `qwen3-coder-next-80b-a3b-Q4_K_M.gguf` | 45 GB | MoE / Q4_K_M | `llama-server-pro` (`:11501`) | **Pro (Coding y análisis profundo)**: Modelo denso para Carlitos/Aurora y delegación compleja de Risko. Conmutable a demanda. |
| `nemotron-3-nano-omni-30b-a3b-Q4_K_XL.gguf` | 22 GB | Omni / Q4_K_XL | Almacenamiento local | Modelo candidato para análisis multimodal y evaluación. |
| `qwen3.8-27b-Q4_K_M.gguf` | 15 GB | Denso / Q4_K_M | Almacenamiento local | Modelo base de respaldo y benchmarking. |
| `Devstral-Small-2-24B-Instruct-2512-Q4_K_M.gguf` | 13 GB | Denso / Q4_K_M | `llama-test-2` (`:11502`) | Modelo evaluado en benchmark formal (candidato 2). |
| `Qwen3-Coder-30B-A3B-Instruct-Q4_K_M.gguf` | 17 GB | MoE / Q4_K_M | `llama-test-1` (`:11501`) | Modelo evaluado en benchmark formal (candidato 1). |

### 2.2 Modelos en Ollama (Mac Studio)
Servicio: `homebrew.mxcl.ollama` (Puerto `11434`)

| Nombre en Ollama | ID | Tamaño Real | Estado de Memoria | Uso y Destino |
|---|---|---|---|---|
| `qwen3.6:35b-a3b` | `5449150e9b3d` | 23 GB | En disco (warmup al boot) | Respaldo local y tareas de procesamiento NLP |
| `rabin-gateway:latest` | `9a478881dd3e` | 6.6 GB | En disco | Modelo adaptado para gateway de mensajería |

---

## 3. Métodos de Inferencia y Exposición de Servicios

| Servicio / Demonio | Host | Bind / Puerto | Backend / Driver | Mecanismo de Exposición | Clientes Conectados |
|---|---|---|---|---|---|
| **llama-server (Flash)** | Mac Studio | `192.168.1.102:11500` | Metal / Apple Silicon (llama.cpp) | LaunchAgent (`cl.montuschi.llama-server`) + autossh tunnel reverso a serverX (`127.0.0.1:11500`) | 1. Hermes Risko (`hermes-risko.service`)<br>2. Hermes Nacho (`hermes-gateway-nacho.service`)<br>3. LibreChat (`Mac-Flash`) |
| **llama-server (Pro)** | Mac Studio | `192.168.1.102:11501` | Metal / Apple Silicon (llama.cpp) | LaunchAgent manual (`cl.montuschi.llama-server-pro`) vía `~/bin/modo-carlitos` | 1. Pi / Carlitos (`llama-local`)<br>2. Subagente de delegación Risko<br>3. LibreChat (`Mac-Pro`) |
| **Ollama Serve** | Mac Studio | `127.0.0.1:11434` | Metal / Apple Silicon | LaunchAgent (`homebrew.mxcl.ollama`) | Inferencia local directa y llamadas CLI |
| **Jan llamacpp router** | Mac Studio | `127.0.0.1:54747` | llama-server embebido Jan | Local loopback | Jan.ai Desktop |
| **stt-mac** | Mac Studio | `0.0.0.0:8765` | `mlx-whisper` (`whisper-large-v3-mlx`) | LaunchAgent (`cl.montuschi.stt-mac`) + Ingress Cloudflare (`visual-voice.montuschi.cl`) | Visual-Voice (serverX) y clientes de voz locales |
| **agy-relay** | Mac Studio | `127.0.0.1:8766` | Python HTTP -> `agy` CLI | LaunchAgent (`cl.montuschi.agy-relay`) + autossh tunnel reverso (`127.0.0.1:8766` en serverX) | Pipeline RAG Risko (`/home/x/ws/risko-rag/analyze.py`) para análisis semántico sin problemas de Keychain SSH |

---

## 4. Frameworks de Agentes

### 4.1 Pi Coding Agent
- **Versión:** `0.84.2` (`/opt/homebrew/bin/pi`).
- **Extensiones activas:** `pi-fovea` v0.18.0, `@pi-vault/pi-guardrails` v0.1.0.
- **Configuración de Providers (`~/.pi/agent/models.json`):**
  - `llama-local`: `http://192.168.1.102:11501/v1` (`qwen3-coder-next-80b-a3b`, contexto 131K).
  - `llama-test-2`: `http://127.0.0.1:11502/v1` (`Devstral-Small-2-24B`, contexto 65K).
- **Wrapper de invocación (`~/bin/Carlitos`):**
  - Implementa política de **Fovea selectivo**: fovea excluido por defecto (`--exclude-tools fovea_sketch,fovea_focus,fovea_dwell,fovea_impact`), activable con `--fovea` para tareas multi-archivo.
  - Blindaje contra cuelgues de stdin heredados (`< /dev/null` en modo prompt).

### 4.2 Claude Code CLI (CCa)
- **Versión:** `2.1.235` (`/Users/montu/.local/bin/claude`).
- **Configuración (`~/.claude/settings.json`):** modelo `sonnet`, effort `medium`, workflows habilitados.
- **Catálogo de agentes (`~/.claude/agents/`):**
  - `dev-tech-lead.md` (qwen3.6:35b-a3b)
  - `dev-implementer.md` (qwen3-coder:30b)
  - `dev-reviewer.md` (gemma3:27b)
  - `dev-debugger.md` (qwen3-coder:30b)
  - `dev-refactorizador.md` (qwen3.6:35b-a3b)
  - `of-tech-lead.md`, `of-implementer.md`, `of-reviewer.md`, `of-debugger.md`, `of-refactorizador.md` (stack OptiFierro V2)
  - `aurora.md` (gestión documental MontuMS)

### 4.3 Antigravity CLI & Headless Bridge
- **CLI (`agy`):** versión `1.1.17` (`/Users/montu/.local/bin/agy`).
- **agy-headless-bridge:** versión `1.2.1` instalado en Python 3.9 (`/Users/montu/Library/Python/3.9/bin/agy-bridge` y `agy-mcp-server`).
- **Integración:** expuesto como servidor MCP stdio para Claude Desktop.

### 4.4 Hermes Agent Ecosystem (serverX)
- **Instalación:** `/home/x/.hermes/hermes-agent/venv/bin/hermes_cli`.
- **Perfil `risko` (`/home/x/.hermes/profiles/risko/`):**
  - Servicio: `hermes-risko.service` (activo en systemd user `x`).
  - Modelo primario: `qwen3-30b-a3b-flash` vía `http://192.168.1.102:11500/v1` (contexto 65K).
  - Modelo de delegación: `qwen3-coder-next-80b-pro` vía `http://192.168.1.102:11501/v1` (activo en modo carlitos).
  - Fallbacks automáticos: `deepseek/deepseek-v4-flash` y `nvidia/nemotron-3-super-120b-a12b:free` (OpenRouter).
  - Canales integrados: Telegram.
- **Perfil `nacho` (`/home/x/.hermes/profiles/nacho/`):**
  - Servicio: `hermes-gateway-nacho.service` (activo en systemd user `x`).
  - Modelo primario: `qwen3-30b-a3b-flash` vía `http://192.168.1.102:11500/v1`.
  - Fallbacks: DeepSeek / Nemotron vía OpenRouter.

---

## 5. Inventario de Servidores y Conexiones MCP

| Servidor MCP | Host | Transporte / Endpoint | Herramientas Expuestas | Clientes Conectados | Estado |
|---|---|---|---|---|---|
| **`risko-rag-mcp`** | serverX | Streamable-HTTP (`0.0.0.0:8814/mcp`) | `consultar_rag_op_risk` (FTS5 + Embeddings BGE-M3 sobre 23 docs / 1651 chunks) | 1. LibreChat (`librechat.yaml`)<br>2. Jan.ai (`mcp_config.json`) | **Activo** |
| **`biblioteca-mcp`** | serverX | Streamable-HTTP (`0.0.0.0:8813/`) | Búsqueda y catalogación sobre `catalogo.db` (456 docs) | Agentes locales / scripts | **Activo** |
| **`google-workspace-mcp`**| serverX | Streamable-HTTP (`192.168.1.111:8815/mcp`)| Gmail, Calendar, Drive, Docs, Sheets, Tasks (120+ tools con OAuth2) | LibreChat (`librechat.yaml`) | **Activo (auth pendiente)** |
| **`antigravity`** | Mac Studio | Stdio (`agy-mcp-server`) | Herramientas agénticas de Antigravity | Claude Desktop | **Activo** |
| **`desktop-commander`** | Mac Studio | Stdio (`@wonderwhy-er/desktop-commander`)| Control de OS y automatización desktop | Claude Desktop | **Activo** |
| **`filesystem`** | Mac Studio | Stdio (`@modelcontextprotocol/server-filesystem`) | Acceso al directorio `/Users/montu/MontuMS` | Jan.ai | **Activo** |
| **`searxng`** | Mac Studio | Stdio (`mcp-searxng` -> `http://127.0.0.1:8888`) | Búsqueda web privada | Jan.ai | **Activo** |
| **`sequential-thinking`**| Mac Studio | Stdio (`@modelcontextprotocol/server-sequential-thinking`) | Razonamiento reflexivo paso a paso | Jan.ai | **Activo** |
| **`fetch`** | Mac Studio | Stdio (`mcp-server-fetch`) | Web scraper y extractor de contenido | Jan.ai | **Activo** |\n