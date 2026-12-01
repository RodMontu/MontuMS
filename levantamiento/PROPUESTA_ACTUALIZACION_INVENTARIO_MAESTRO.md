# PROPUESTA DE ACTUALIZACIÓN — INVENTARIO_MAESTRO.md
**Fecha propuesta:** 2026-08-25
**Objetivo:** Actualizar el estado de infraestructura en `INVENTARIO_MAESTRO.md` reflejando exclusivamente los cambios y discrepancias verificados en vivo el 2026-08-24.

---

```markdown
## ACTUALIZACIÓN TÉCNICA VERIFICADA EN VIVO (2026-08-24/25)

### 1. Inferencia Local Mac Studio (llama-server Split Flash/Pro y Ollama)
- **Estado de llama-server Flash (`cl.montuschi.llama-server`):** Confirmado como LaunchAgent persistente (`KeepAlive: true`, `RunAtLoad: true`), PID 28697 activo. Sirve `qwen3-30b-a3b-instruct-Q4_K_M.gguf` en `192.168.1.102:11500` con alias `qwen3-30b-a3b-flash` y contexto de 65,536 tokens.
- **Estado de llama-server Pro (`cl.montuschi.llama-server-pro`):** Configurado con `KeepAlive: false` y `RunAtLoad: false` (puerto `11501`, alias `qwen3-coder-next-80b-pro`, contexto 131,072 tokens). Se conmuta a demanda con `~/bin/modo-carlitos` (que desactiva Flash y levanta Pro) y `~/bin/modo-normal` (que restaura Flash y apaga Pro).
- **Ollama (`homebrew.mxcl.ollama`):** Servicio nativo activo (PID 855). Conteo real de modelos en disco: solo 2 modelos instalados (`qwen3.6:35b-a3b` con 23 GB y `rabin-gateway:latest` con 6.6 GB). Los modelos `gemma3:27b`, `qwen3-coder:30b` y `qwen3.5:9b` fueron retirados del almacenamiento local de Ollama.

### 2. Microservicios Locales en Mac Studio
- **`cl.montuschi.stt-mac` (Puerto 8765):** Servicio activo vía LaunchAgent (`KeepAlive: true`). Modelo real en ejecución: `mlx-community/whisper-large-v3-mlx` (float16 en Apple Silicon vía MLX, tope de caché de 2GB). Endpoint `/health` responde `{"status":"ok","model":"mlx-community/whisper-large-v3-mlx","device":"apple_silicon"}`.
- **`cl.montuschi.pistologo` (Puerto 8600):** Servicio activo vía LaunchAgent (`KeepAlive: true`). App FastAPI para separación de pistas de audio (reemplazo de CutX).
- **`cl.montuschi.agy-relay` (Puerto 8766):** Servicio activo (`KeepAlive: true`), reenvía peticiones HTTP `/analizar` de serverX hacia el CLI `agy` del Mac Studio mediante `com.montu.ssh-tunnel-serverx` (autossh).
- **Herramientas y Frameworks CLI:**
  - `pi` (Pi coding agent): versión **0.84.2** con extensión `pi-fovea` v0.18.0 (modo fovea selectivo vía wrapper `~/bin/Carlitos`).
  - `claude` (Claude Code CLI): versión **2.1.235**.
  - `agy` (Antigravity CLI): versión **1.1.17**.
  - `agy-headless-bridge`: versión **1.2.1** en Python 3.9 (`agy-mcp-server` y `agy-bridge`).
  - Antigravity Desktop: versión **2.8.1**.
  - Jan.ai Desktop: versión **0.8.4** con motor `llama-server` interno en puerto 54747.

### 3. Cierre del GAP de Consulta RAG OP Risk y Ecosistema MCP en serverX
- **`risko-rag-mcp` (Puerto 8814):** Contenedor Docker activo en serverX (`Up 3 days`, puerto `8814:8814`). Expone FastMCP con la herramienta `consultar_rag_op_risk` (búsqueda híbrida FTS5 + BGE-M3 sobre 23 docs y 1651 fragmentos en `/home/x/ws/risko-rag/index.db`).
  - Conectado como cliente MCP en **LibreChat** (`http://192.168.1.111:8814/mcp`).
  - Conectado como cliente MCP en **Jan.ai** (`npx -y mcp-remote http://192.168.1.111:8814/mcp --allow-http`).
- **`google-workspace-mcp` (Puerto 8815):** Contenedor Docker activo en serverX (`Up 19m`, puerto `192.168.1.111:8815->8815`). FastMCP para Gmail, Drive, Docs, Sheets, Calendar, Tasks con OAuth2 multi-tool.
- **Stack LibreChat (serverX):** Contenedores `LibreChat` (3080), `admin-panel` (3000), `rag_api`, `vectordb` (pgvector 5432), `chat-mongodb` (27017), `chat-meilisearch` (7700) operativos.
- **La Biblioteca (`biblioteca-mcp` puerto 8813):** Contenedor Docker activo en serverX. Conteo real de documentos en `/home/x/MontuMS/biblioteca/catalogo.db`: **456 documentos** indexados (actualizado desde los 403 previos).

### 4. Red, Cloudflare Ingress y Seguridad Perimetral
- **Seguridad Perimetral GTD:** Verificación en vivo sobre IP pública `190.196.173.71`: **0 puertos abiertos** directamente en el router. Todo el acceso externo opera exclusivamente vía Cloudflare Zero Trust Tunnels.
- **Discrepancia en Cloudflare Ingress:**
  - El archivo en ejecución `/etc/cloudflared/config.yml` contiene las 15 reglas históricas.
  - El archivo `/srv/cloudflared/config.yml` contiene la regla adicional `- hostname: gauth.montuschi.cl service: http://192.168.1.111:8815`.
  - Acción requerida: Sincronizar `/srv/cloudflared/config.yml` a `/etc/cloudflared/config.yml` y reiniciar `cloudflared.service`, además de registrar el CNAME `gauth.montuschi.cl` y `pistologo.montuschi.cl` en Cloudflare DNS.
```\n