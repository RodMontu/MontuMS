# PROPUESTA DE ACTUALIZACIÓN — LOG_CAMBIOS_2026.md
**Fecha propuesta:** 2026-08-25
**Responsable operativo:** CCa / Antigravity (levantamiento técnico en vivo)

---

```markdown
## [2026-08-25] Levantamiento Técnico Integral de Infraestructura en Vivo (Mac Studio + serverX)

### Contexto y Alcance
Auditoría técnica exhaustiva y en tiempo real de todo el ecosistema de computación personal, agentes IA, microservicios locales, red perimetral, túneles Cloudflare y bases de datos, con principio de validación en vivo (ganó la evidencia ejecutada sobre la documentación previa).

### Hechos Verificados y Correcciones de Inventario

1. **Inferencia Local LLM en Mac Studio (Split Flash/Pro):**
   - Confirmado `cl.montuschi.llama-server` como LaunchAgent persistente con `KeepAlive: true` y `RunAtLoad: true` (PID 28697 activo, `qwen3-30b-a3b-flash` en `:11500`, contexto 65K).
   - Confirmado `cl.montuschi.llama-server-pro` con `KeepAlive: false` y `RunAtLoad: false` (`:11501`, contexto 131K), conmutado mediante scripts de control `~/bin/modo-carlitos` y `~/bin/modo-normal`.
   - Limpieza de Ollama confirmada: solo residen 2 modelos (`qwen3.6:35b-a3b` de 23 GB y `rabin-gateway:latest` de 6.6 GB). Los modelos `gemma3:27b`, `qwen3-coder:30b` y `qwen3.5:9b` ya no están presentes.

2. **Resolución del GAP de Consulta RAG OP Risk:**
   - Verificado `risko-rag-mcp` (puerto 8814) como servicio Docker FastMCP activo en serverX (`Up 3 days`), exponiendo `consultar_rag_op_risk` sobre 23 documentos y 1651 fragmentos.
   - Verificada su integración activa tanto en **LibreChat** (`librechat.yaml`) como en **Jan.ai** (`mcp_config.json`).
   - Verificado conector `google-workspace-mcp` (puerto 8815) desplegado en serverX para LibreChat.

3. **Estado de La Biblioteca (MontuMS):**
   - Verificado microservicio Docker `biblioteca-mcp` en puerto 8813.
   - Recuento en vivo de `catalogo.db`: **456 documentos** (frente a 403 registrados previamente). Última actualización de catálogo: 2026-08-18 22:39.

4. **Microservicios de Audio y Relay en Mac Studio:**
   - Verificado `stt-mac` (puerto 8765) ejecutando `mlx-community/whisper-large-v3-mlx` (float16 Apple Silicon, cache 2GB). Salud: OK.
   - Verificado `pistologo` (puerto 8600) activo como reemplazo local de CutX.
   - Verificado `agy-relay` (puerto 8766) canalizando solicitudes de análisis hacia `agy` CLI vía túnel SSH inverso (`autossh`).

5. **Auditoría de Red, Ingress y Seguridad:**
   - Escaneo de puertos sobre IP pública GTD (`190.196.173.71`): 0 puertos abiertos (perímetro hermético).
   - Identificada divergencia en configuración de Cloudflare: `/etc/cloudflared/config.yml` (activo en systemd) carece de la regla para `gauth.montuschi.cl`, la cual está presente en `/srv/cloudflared/config.yml`.
   - Identificada falta de registro DNS en Cloudflare para `pistologo.montuschi.cl` y `gauth.montuschi.cl`.

6. **Herramientas de Agentes:**
   - Antigravity Desktop confirmado en v2.8.1 (CLI agy v1.1.17, bridge v1.2.1).
   - Pi coding agent v0.84.2 con extensión `pi-fovea` v0.18.0 operando bajo política selectiva en `~/bin/Carlitos`.
   - Claude Code CLI v2.1.235 operativo con catálogo de agentes en `~/.claude/agents/`.
```\n