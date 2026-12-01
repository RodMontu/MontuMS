# LLM locales — cómo se accede (referencia canónica)

**Vigente desde:** 2026-11-15 · **Mantiene:** Miaude (bibliotecario) · **Reemplaza:** las menciones sueltas a Ollama en otros documentos.

## 1. Regla única

**Todos los LLM locales se sirven con `llama-server` (llama.cpp) en el Mac Studio (192.168.1.102) y se consumen por su API compatible con OpenAI:**

```
base_url = http://192.168.1.102:<puerto>/v1
model    = <alias llama-server>   (tabla de la sección 2)
api_key  = cualquier string no vacío (llama-server no autentica)
```

**NO usamos Ollama.** Se dio de baja el 2026-11-15 (desinstalado del Mac Studio, ver §7). Si un código, harness o configuración apunta a `:11434`, `/api/chat`, `/api/generate` u `ollama`, es un **bug de configuración**: se migra al endpoint llama-server equivalente.

**Analogía:** llama-server es la red troncal; Ollama es un ramal muerto que todavía tiene enchufes. Que algo "conecte" no significa que esté en la red correcta.

## 2. Catálogo de modelos (Mac Studio, 192.168.1.102)

| Alias (Model Manager) | `model` (alias llama-server) | Puerto | Archivo GGUF | Arranque al iniciar | Uso |
|---|---|---|---|---|---|
| **Carlitos3.6** | `carlitos3-6` | 11504 | qwen3.6-35b-a3b-Q4_K_M | **Sí** (RunAtLoad+KeepAlive) | Conversacional general, LibreChat, Dify. **Default para desarrollo.** |
| **Carlitos3.8** | `carlitos3-8` | 11505 | qwen3.8-27b-Q4_K_M | **Sí** (RunAtLoad+KeepAlive) | Conversacional general, Pi, LibreChat, Dify. **Thinking OFF por defecto** (§4.1) |
| Flash | `qwen3-30b-a3b-flash` | 11500 | qwen3-30b-a3b-instruct-Q4_K_M | No, manual | Conversacional/RAG (legado de agosto) |
| Pro | `qwen3-coder-next-80b-pro` | 11501 | qwen3-coder-next-80b-a3b-Q4_K_M | No, manual | Coding difícil (ctx 131072) |
| Lite | `gpt-oss-20b` | 11502 | gpt-oss-20b-MXFP4 (`--jinja`) | No, manual | Conversacional rápido |
| Coder-Flash | `coder-flash` | 11503 | coder-flash-Q4_K_M | No, manual | Coding rutinario |
| VL | `qwen3-vl-30b-a3b` | 11506 | qwen3-vl-30b-a3b-instruct-UD-Q4_K_XL + mmproj (`--jinja`) | No, manual | Visión (imágenes) |

Siguiente puerto libre: **11507**. Todos se enlazan a la IP LAN (no a loopback), así que serverX los alcanza directamente.

**Antes de usar un modelo "manual", hay que cargarlo** desde el Model Manager. Si no está cargado, el puerto no responde (connection refused): no es un bug de la app.

## 3. Cómo llamarlos (ejemplos)

**Comprobar que está vivo:**
```bash
curl -s http://192.168.1.102:11504/v1/models
```

**curl (chat):**
```bash
curl -s http://192.168.1.102:11504/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"carlitos3-6","messages":[{"role":"user","content":"hola"}],"max_tokens":200}'
```

**Python (SDK `openai`)** — patrón obligatorio con timeout explícito (lección del colgado de 9 h de Aurora, ver COMO_USAR_LA_BIBLIOTECA.md §6):
```python
from openai import OpenAI
cli = OpenAI(base_url="http://192.168.1.102:11504/v1", api_key="local", timeout=120)
r = cli.chat.completions.create(model="carlitos3-6",
        messages=[{"role": "user", "content": "hola"}])
print(r.choices[0].message.content)
```

**Python (`requests`, sin SDK):** `POST {base_url}/chat/completions` con el mismo JSON y `timeout=` obligatorio.

**Métricas de rendimiento:** la API nativa `POST http://192.168.1.102:<puerto>/completion` devuelve el objeto `timings` (`prompt_per_second`, `predicted_per_second`).

**Herramientas que consumen la API OpenAI** (LibreChat, Dify, AnythingLLM, Pi/Carlitos, Jan): proveedor "OpenAI compatible / Generic OpenAI" con la `base_url` y el `model` de la tabla. **Nunca** el proveedor "Ollama".

## 4. Arranque, carga y descarga

- Cada modelo es un LaunchAgent: `~/Library/LaunchAgents/cl.montuschi.llama-server[-<x>].plist`. Logs en `/tmp/llama-server-<x>.log|.err`.
- **Al reiniciar el Mac Studio solo arrancan Carlitos3.6 y Carlitos3.8** (los únicos con `RunAtLoad=true` + `KeepAlive=true`). Los demás tienen ambos en `false`. Ojo: `KeepAlive=true` por sí solo también hace que el modelo arranque, así que para dejar uno en "manual" hay que poner **los dos** en `false`.
- **Model Manager:** `http://192.168.1.102:8091` (código en `/Users/montu/apps/model-manager/server.py`, LaunchAgent `cl.montuschi.model-manager`). Carga = `launchctl bootstrap` (si hace falta) + `kickstart -k`. Descarga = `launchctl bootout` (asíncrona: el proceso muere unos segundos después).
- Desde 2026-11-15, el Model Manager considera "cargado" un modelo **solo si tiene un PID vivo**. Antes usaba el código de salida de `launchctl list`, que da OK para cualquier plist que launchd haya cargado al iniciar sesión (aunque no esté corriendo), y eso inflaba la RAM comprometida tras cada reinicio.
- RAM: el número del Model Manager es la suma de tamaños nominales. Para la salud real se usa `memory_pressure` o Monitor de Actividad, nunca el RSS de `ps` (el GGUF va por mmap; ver INVENTARIO_MAESTRO §inferencia local).

**Cambiar qué modelos arrancan al iniciar** (ejemplo: dejar Flash automático):
```bash
cd ~/Library/LaunchAgents
cp -p cl.montuschi.llama-server.plist cl.montuschi.llama-server.plist.bak.$(date +%Y%m%d_%H%M%S)
plutil -replace RunAtLoad -bool true cl.montuschi.llama-server.plist
plutil -replace KeepAlive -bool true cl.montuschi.llama-server.plist
```

### 4.1 Modo thinking (razonamiento) — Carlitos3.8 en OFF por defecto

**Estado vigente (desde 2026-11-15):**

| Modelo | Thinking por defecto | Cómo está fijado |
|---|---|---|
| Carlitos3.8 (`carlitos3-8`, :11505) | **OFF** | Argumento `--chat-template-kwargs {"enable_thinking":false}` en `cl.montuschi.llama-server-carlitos38.plist` (posición `ProgramArguments.14`) |
| Carlitos3.6 (`carlitos3-6`, :11504) | ON (lo trae así el template del modelo) | Sin argumento. Los clientes que no lo quieren lo apagan por petición (Estudio de Video, ver §6) |

**Motivo:** en Pi, Carlitos3.8 pensaba demasiado y no terminaba bien las tareas. El campo `reasoning: false` de `~/.pi/agent/models.json` solo describe el modelo para Pi; no apaga el razonamiento del servidor.

**Por qué `--chat-template-kwargs` y no `--reasoning off`:** el primero es solo un valor por defecto que cada petición puede sobrescribir, así que el thinking se puede activar puntualmente sin tocar el servidor. Verificado el 2026-11-15: sin parámetro responde sin razonamiento (4 tokens); con `enable_thinking: true` razona (54 tokens).

#### A. Activar el thinking en UNA petición (recomendado, no requiere reiniciar)

Agregar `chat_template_kwargs` al cuerpo de la petición:
```bash
curl -s http://192.168.1.102:11505/v1/chat/completions -H 'Content-Type: application/json' \
  -d '{"model":"carlitos3-8","messages":[{"role":"user","content":"..."}],
       "chat_template_kwargs":{"enable_thinking":true}}'
```
Python (SDK `openai`):
```python
r = cli.chat.completions.create(model="carlitos3-8", messages=msgs,
        extra_body={"chat_template_kwargs": {"enable_thinking": True}})
print(r.choices[0].message.reasoning_content)   # el razonamiento llega aparte del content
```

#### B. Activar el thinking de forma PERMANENTE (p. ej. para usarlo desde Pi, que no envía ese parámetro)

En el Mac Studio:
```bash
F=~/Library/LaunchAgents/cl.montuschi.llama-server-carlitos38.plist
cp -p $F $F.bak.$(date +%Y%m%d_%H%M%S)
plutil -replace ProgramArguments.14 -string '{"enable_thinking":true}' $F
U=gui/$(id -u); launchctl bootout $U/cl.montuschi.llama-server-carlitos38; sleep 4
launchctl bootstrap $U $F
```
(Alternativa equivalente al bootout/bootstrap: Model Manager → Descargar y luego Cargar Carlitos3.8.)

**Volver a OFF:** el mismo bloque con `'{"enable_thinking":false}'`. Registrar cada cambio en LOG_CAMBIOS.

#### C. Verificar en qué modo quedó
```bash
plutil -extract ProgramArguments.14 raw ~/Library/LaunchAgents/cl.montuschi.llama-server-carlitos38.plist
curl -s http://192.168.1.102:11505/v1/chat/completions -H 'Content-Type: application/json' \
  -d '{"model":"carlitos3-8","messages":[{"role":"user","content":"17*23? solo el numero"}]}' \
  | python3 -c "import json,sys;m=json.load(sys.stdin)['choices'][0]['message'];print('thinking ON' if m.get('reasoning_content') else 'thinking OFF')"
```

### 4.2 llama-schema-proxy — clientes con esquemas de tools que rompen la gramática (2026-11-30)

llama.cpp b10280 rechaza con HTTP 400 `Failed to initialize samplers: failed to parse grammar` toda petición cuyas tools tengan un string **anidado en un objeto** con `maxLength` ≥ ~2000 (regla `char{1,2000}`; 1000 pasa, 2000 falla). Caso real: la tool `task` de Nod. Para esos clientes se usa el proxy local, que elimina `maxLength` > 1000 y reenvía:

| Proxy | Backend | LaunchAgent |
|---|---|---|
| `http://127.0.0.1:11514/v1` | carlitos3-6 :11504 | `cl.montuschi.llama-schema-proxy-36` |
| `http://127.0.0.1:11515/v1` | carlitos3-8 :11505 | `cl.montuschi.llama-schema-proxy-38` |

Solo loopback (clientes en el propio Mac Studio). Código, prueba y criterio de retiro: `docs/NOD_N8N.md` §5. Si otro cliente muestra el mismo error, primero revisar el log del modelo (`/tmp/llama-server-<x>.err`) buscando `error parsing grammar` antes de apuntarlo al proxy.

## 5. Agregar un modelo nuevo (checklist)

1. GGUF en `/Users/montu/models/`.
2. Copiar un plist existente → `cl.montuschi.llama-server-<x>.plist`; ajustar `-m`, `--port` (siguiente libre), `--alias`, `-c`, `Label`, rutas de log. Dejar `RunAtLoad=false` y `KeepAlive=false` salvo que deba arrancar al iniciar.
3. Agregar la entrada a `MODELS` en `server.py` del Model Manager y reiniciarlo: `launchctl kickstart -k gui/$(id -u)/cl.montuschi.model-manager`.
4. Actualizar este documento (tabla §2), `INVENTARIO_MAESTRO.md` y, si corresponde, `/srv/librechat/librechat.yaml` y Dify.

## 6. Consumidores actuales de los LLM locales

| Consumidor | Dónde se configura | Primario | Respaldo |
|---|---|---|---|
| Hermes Rabín (`hermes-gateway.service`) | `/home/x/.hermes/config.yaml` | carlitos3-6 :11504 | carlitos3-8 :11505 → OpenRouter |
| Hermes Nacho (`hermes-gateway-nacho.service`) | `/home/x/.hermes/profiles/nacho/config.yaml` | carlitos3-6 :11504 | OpenRouter |
| Hermes Risko (`hermes-risko.service`) | `/home/x/.hermes/profiles/risko/config.yaml` | carlitos3-6 :11504 | OpenRouter |
| LibreChat: agentes Aurora y Nacho | MongoDB `chat-mongodb`, colección `agents` | endpoint Mac-Carlitos36 (carlitos3-6) | — |
| LibreChat: endpoints | `/srv/librechat/librechat.yaml` (Mac-Flash…Mac-Carlitos38) | según el endpoint elegido | — |
| La Biblioteca | `biblioteca/clasificar_directo.py` | carlitos3-6 :11504 | — |
| Estudio de Video (MCP `estudio-video`, post-app, `ev-traducir`) | `~/apps/estudio-video/config.env` (`LLM_URL`, `LLM_MODEL`) | carlitos3-6 :11504, `enable_thinking=false` por petición | Sin LLM: usa el prompt original y avisa (no bloquea) |
| Jan.app (Mac Studio) | `~/Library/Application Support/Jan/data/settings.json` | proveedores `llama_server_carlitos36/38` | — |
| Nod (app desktop, Mac Studio) | Nod → Settings → Models (OpenAI-compatible) | carlitos3-8 vía proxy `127.0.0.1:11515` | carlitos3-6 vía proxy `127.0.0.1:11514` |

Si un modelo "manual" (Flash, Pro, Lite, Coder-Flash, VL) se pone como primario de algún consumidor, ese consumidor falla o cae a la nube cuando el modelo no está cargado.

## 7. Ollama: DADO DE BAJA (2026-11-15)

Por decisión de Montu, Ollama se desinstaló del Mac Studio el 2026-11-15:
- `brew services stop ollama` + `brew uninstall ollama`. El autoremove de Homebrew retiró también sus dependencias huérfanas `mlx` y `mlx-c`. No afecta a Phosphene, que usa su propio MLX dentro de `phosphene/src/ltx-2-mlx/env`.
- Se borró `~/.ollama` (28 GB: `qwen3.6:35b-a3b`, duplicado de Carlitos3.6, y `rabin-gateway`, un Qwen 3.5 de 6,6 GB con parámetros propios).
- LaunchAgents `sh.brew.ollama`, `cl.montuschi.ollama-env` y `cl.montuschi.ollama-warmup` (más sus .bak) se movieron fuera de `~/Library/LaunchAgents`. Se ejecutó `launchctl unsetenv OLLAMA_HOST`.
- Respaldo: `~/backups/ollama_retirado_20261115/` (Modelfiles de `rabin-gateway` y `qwen3.6:35b-a3b`, `ollama_list.txt`, plists). Los pesos no se respaldaron.

Consumidores migrados a llama-server (todos verificados con llamadas reales):

| Dónde | Antes | Ahora |
|---|---|---|
| `biblioteca/clasificar_directo.py` | Ollama `/api/chat` | `carlitos3-6`, timeout 120 s |
| Estudio de Video: MCP (`mcp/nucleo.py`, `server.py`, `videos.py`) — traducción del prompt de video | Ollama `qwen3.6:35b-a3b` | `carlitos3-6`, sin thinking. Variables renombradas `EV_LLM_URL` / `LLM_URL`; `estudio_estado` reporta la clave `llm` (antes `ollama`) |
| Estudio de Video: `post-app/prompt_en.py` (prompt de música) y `bin/ev-traducir` (subtítulos) | Ollama (`format` = JSON schema) | `carlitos3-6`, sin thinking, `response_format: json_schema` |
| Estudio de Video: `config.env`, salud de post-app y UI | `OLLAMA_URL`, chip "Ollama apagado" | `LLM_URL=http://192.168.1.102:11504`, chip "LLM local apagado" |
| `harness/aurora/HARNESS.md`, `skill_infra_serverx.md`, Jan.app | Referencias a Ollama | Retirado / corregido / proveedor desactivado |

El Estudio de Video exigía URLs `127.0.0.1` ("100% local"). Ahora acepta además `192.168.1.102`, la IP propia del Mac Studio: el tráfico no sale de la máquina.

**Si aparece código que apunte a `:11434`, `/api/chat` u `ollama`, es un bug:** se migra a llama-server. Antes de cada deploy:
```bash
grep -rnE "11434|ollama|/api/(chat|generate)" <ruta_del_proyecto>
```
