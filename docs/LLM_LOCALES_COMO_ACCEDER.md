# LLM locales — cómo se accede (referencia canónica)

**Vigente desde:** 2026-11-15 · **Actualizado:** 2026-12-04 (Carlitos4 reemplaza a Carlitos3.6 en :11504; Flash, Pro y Lite retirados) · **Mantiene:** Miaude (bibliotecario) · **Reemplaza:** las menciones sueltas a Ollama en otros documentos.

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
| **Carlitos4** | `carlitos4` (acepta también el heredado `carlitos3-6`) | 11504 | `qwen4/Qwen4-35B-A3B-Q4_K_M` (+ mmproj + MTP) | **Sí** (RunAtLoad+KeepAlive) | Conversacional general, código, tools, visión. **Default para desarrollo.** Thinking OFF (§4.1). Detalle §8 |
| **Carlitos3.8** | `carlitos3-8` | 11505 | qwen3.8-27b-Q4_K_M | **Sí** (RunAtLoad+KeepAlive) | Conversacional general, Pi, LibreChat, Dify. **Thinking OFF por defecto** (§4.1) |
| Coder-Flash | `coder-flash` | 11503 | coder-flash-Q4_K_M (llama.cpp Homebrew b10280) | No, manual | Coding rutinario. Se mantiene: en el benchmark de código superó a Carlitos4 (33/33 en 3/3, ~84 t/s) |

Retirados el 2026-12-04 (GGUF borrados, plists `*.disabled-20261204`): Flash (11500), Pro (11501), Lite (11502), VL (11506; la visión la cubre Carlitos4) y Carlitos3.6 (cuyo puerto 11504 hoy atiende Carlitos4). Siguiente puerto libre por convención: **11507**. Todos se enlazan a la IP LAN (no a loopback), así que serverX los alcanza directamente.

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
  -d '{"model":"carlitos4","messages":[{"role":"user","content":"hola"}],"max_tokens":200}'
```

**Python (SDK `openai`)** — patrón obligatorio con timeout explícito (lección del colgado de 9 h de Aurora, ver COMO_USAR_LA_BIBLIOTECA.md §6):
```python
from openai import OpenAI
cli = OpenAI(base_url="http://192.168.1.102:11504/v1", api_key="local", timeout=120)
r = cli.chat.completions.create(model="carlitos4",
        messages=[{"role": "user", "content": "hola"}])
print(r.choices[0].message.content)
```

**Python (`requests`, sin SDK):** `POST {base_url}/chat/completions` con el mismo JSON y `timeout=` obligatorio.

**Métricas de rendimiento:** la API nativa `POST http://192.168.1.102:<puerto>/completion` devuelve el objeto `timings` (`prompt_per_second`, `predicted_per_second`).

**Herramientas que consumen la API OpenAI** (LibreChat, Dify, AnythingLLM, Pi/Carlitos, Jan): proveedor "OpenAI compatible / Generic OpenAI" con la `base_url` y el `model` de la tabla. **Nunca** el proveedor "Ollama".

## 4. Arranque, carga y descarga

- Cada modelo es un LaunchAgent: `~/Library/LaunchAgents/cl.montuschi.llama-server[-<x>].plist`. Logs en `/tmp/llama-server-<x>.log|.err`.
- **Al reiniciar el Mac Studio solo arrancan Carlitos4 y Carlitos3.8** (los únicos con `RunAtLoad=true` + `KeepAlive=true`). Los demás tienen ambos en `false`. Ojo: `KeepAlive=true` por sí solo también hace que el modelo arranque, así que para dejar uno en "manual" hay que poner **los dos** en `false`.
- **Model Manager:** `http://192.168.1.102:8091` (código en `/Users/montu/apps/model-manager/server.py`, LaunchAgent `cl.montuschi.model-manager`). Carga = `launchctl bootstrap` (si hace falta) + `kickstart -k`. Descarga = `launchctl bootout` (asíncrona: el proceso muere unos segundos después).
- Desde 2026-11-15, el Model Manager considera "cargado" un modelo **solo si tiene un PID vivo**. Antes usaba el código de salida de `launchctl list`, que da OK para cualquier plist que launchd haya cargado al iniciar sesión (aunque no esté corriendo), y eso inflaba la RAM comprometida tras cada reinicio.
- RAM: el número del Model Manager es la suma de tamaños nominales. Para la salud real se usa `memory_pressure` o Monitor de Actividad, nunca el RSS de `ps` (el GGUF va por mmap; ver INVENTARIO_MAESTRO §inferencia local).

**Cambiar qué modelos arrancan al iniciar** (ejemplo: dejar coder-flash automático):
```bash
cd ~/Library/LaunchAgents
cp -p cl.montuschi.llama-server-coderflash.plist cl.montuschi.llama-server-coderflash.plist.bak.$(date +%Y%m%d_%H%M%S)
plutil -replace RunAtLoad -bool true cl.montuschi.llama-server-coderflash.plist
plutil -replace KeepAlive -bool true cl.montuschi.llama-server-coderflash.plist
```

### 4.1 Modo thinking (razonamiento) — Carlitos3.8 en OFF por defecto

**Forma recomendada desde 2026-12-04: Model Manager → columna "Thinking"** (Carlitos3.8: off/on; Carlitos4: off/low/high/xhigh). Cambia el default del servidor en el plist, respalda en `~/apps/model-manager/backups/` y, si el modelo está cargado, lo reinicia (~30 s, corta peticiones en curso). API: `POST http://192.168.1.102:8091/api/thinking` con `{"label": "cl.montuschi.llama-server-carlitos4", "modo": "high"}`. Los bloques A-C siguen siendo válidos para hacerlo a mano.

**Estado vigente (desde 2026-11-15):**

| Modelo | Thinking por defecto | Cómo está fijado |
|---|---|---|
| Carlitos3.8 (`carlitos3-8`, :11505) | **OFF** | Argumento `--chat-template-kwargs {"enable_thinking":false}` en `cl.montuschi.llama-server-carlitos38.plist` (posición `ProgramArguments.14`) |
| Carlitos4 (`carlitos4` / `carlitos3-6`, :11504) | **OFF** (desde 2026-12-04) | Flag `--reasoning off` en `cl.montuschi.llama-server-carlitos4.plist`. Distinto a Carlitos3.8: ver §4.1.D |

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

#### D. Carlitos4 (Qwen4) — reglas propias de thinking

La plantilla oficial de Qwen4 acepta dos llaves: `enable_thinking` (bool, compatible con Qwen3.x) y `reasoning_effort` (`xhigh`, `high`, `low`, `off`; default `high`), y **lanza excepción (HTTP 500) si se contradicen**. Por eso Carlitos4 usa una **plantilla parcheada**: `~/models/qwen4/chat_template_montu.jinja` (`--chat-template-file`; la oficial queda en `chat_template_oficial.jinja`), donde en conflicto **manda el `enable_thinking` de la petición** (true → effort high; false → off). Modos de servidor: `off` = `--reasoning off`; `low|high|xhigh` = `--reasoning on --reasoning-effort <nivel>`. Con el parche, los 4 modos funcionan con todos los clientes (16/16 combinaciones verificadas). Si se actualiza el GGUF o llama.cpp, re-extraer la plantilla (`curl -s :11504/props`) y reaplicar el parche: son 2 líneas `raise_exception` de "Conflicting thinking settings".

| Petición a :11504 | Resultado (verificado 2026-12-04) |
|---|---|
| Sin parámetros | Sin thinking |
| `chat_template_kwargs: {"enable_thinking": false}` (Nod, Estudio de Video, Pi) | Sin thinking |
| `chat_template_kwargs: {"enable_thinking": true}` | **Con thinking** (forma correcta de activarlo a pedido) |
| `chat_template_kwargs: {"enable_thinking": true, "reasoning_effort": "low"}` | Thinking con esfuerzo acotado |
| `reasoning_effort: "high"` suelto en el cuerpo | Ignorado con el servidor en `off` (con la plantilla oficial daba HTTP 500). Para pedir un nivel, usar `chat_template_kwargs` |

**Errores ya ocurridos (RCA 2026-12-04):** (1) con la plantilla oficial, el servidor en `--reasoning-effort high|xhigh` devolvía HTTP 500 a todo cliente con `enable_thinking:false` (Nod, Estudio de Video): resuelto con la plantilla parcheada. (2) Arrancar con `--chat-template-kwargs {"reasoning_effort":"off"}` hace fallar **todas** las peticiones con `Conflicting thinking settings: enable_thinking=true with reasoning_effort=off`. Para Qwen4 se usa `--reasoning off`, nunca `reasoning_effort` como default del servidor.

### 4.2 llama-schema-proxy — clientes con esquemas de tools que rompen la gramática (2026-11-30)

**Estado 2026-12-04: ya no es necesario.** Carlitos4 y Carlitos3.8 corren en llama.cpp b12977, que acepta `maxLength` 2000 y 5000 anidado (verificado directo y vía proxy). Los proxies siguen corriendo solo porque Nod apunta a ellos; para retirarlos: en Nod (Settings → Models) cambiar a `http://192.168.1.102:11504/v1` y `:11505/v1`, verificar, y hacer bootout + `.disabled` de `cl.montuschi.llama-schema-proxy-36/38`.

Historia: llama.cpp b10280 rechaza con HTTP 400 `Failed to initialize samplers: failed to parse grammar` toda petición cuyas tools tengan un string **anidado en un objeto** con `maxLength` ≥ ~2000 (regla `char{1,2000}`; 1000 pasa, 2000 falla). Caso real: la tool `task` de Nod. Para esos clientes se usa el proxy local, que elimina `maxLength` > 1000 y reenvía:

| Proxy | Backend | LaunchAgent |
|---|---|---|
| `http://127.0.0.1:11514/v1` | :11504 (Carlitos4 desde 2026-12-04; antes carlitos3-6) | `cl.montuschi.llama-schema-proxy-36` |
| `http://127.0.0.1:11515/v1` | carlitos3-8 :11505 | `cl.montuschi.llama-schema-proxy-38` |

Solo loopback (clientes en el propio Mac Studio). Código, prueba y criterio de retiro: `docs/NOD_N8N.md` §5. Si otro cliente muestra el mismo error, primero revisar el log del modelo (`/tmp/llama-server-<x>.err`) buscando `error parsing grammar` antes de apuntarlo al proxy.

## 5. Agregar un modelo nuevo (checklist)

1. GGUF en `/Users/montu/models/`.
2. Copiar un plist existente → `cl.montuschi.llama-server-<x>.plist`; ajustar `-m`, `--port` (siguiente libre), `--alias`, `-c`, `Label`, rutas de log. Dejar `RunAtLoad=false` y `KeepAlive=false` salvo que deba arrancar al iniciar.
3. Agregar la entrada a `MODELS` en `server.py` del Model Manager y reiniciarlo: `launchctl kickstart -k gui/$(id -u)/cl.montuschi.model-manager`. Para que aparezca el selector de thinking, agregar `"thinking": "qwen3"` (enable_thinking on/off) o `"qwen4"` (off/low/high/xhigh).
4. Actualizar este documento (tabla §2), `INVENTARIO_MAESTRO.md` y, si corresponde, `/srv/librechat/librechat.yaml` y Dify.

## 6. Consumidores actuales de los LLM locales

**Desde 2026-12-04, todo consumidor que diga `carlitos3-6 :11504` es atendido por Carlitos4** (llama-server acepta el `model` heredado). Diferencia de comportamiento: Carlitos3.6 tenía thinking ON por defecto; Carlitos4 lo tiene OFF.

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
| Nod (app desktop, Mac Studio) | Nod → Settings → Models (OpenAI-compatible) | carlitos3-8 vía proxy `127.0.0.1:11515` | carlitos3-6 → Carlitos4 vía proxy `127.0.0.1:11514` |

Si un modelo "manual" (Coder-Flash, VL) se pone como primario de algún consumidor, ese consumidor falla o cae a la nube cuando el modelo no está cargado.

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

## 8. Carlitos4 (Qwen4-35B-A3B) — ficha técnica (2026-12-04)

- **Modelo:** Qwen4-35B-A3B (Alibaba, 04-12-2026, Apache 2.0). MoE de 256 expertos (8 + 1 compartido por token, ~3.8B activos); atención 3× Gated DeltaNet + 1× Qwen Sparse Attention; tabla n-gram (PLE) de ~20B; cabezal MTP; contexto nativo 1M; visión.
- **Archivos:** `~/models/qwen4/` — `Qwen4-35B-A3B-Q4_K_M-0000{1,2,3}-of-00003.gguf` (32,9 GB; se pasa el shard 1 a `-m`), `mmproj-Qwen4-35B-A3B-Q8_0.gguf`, `mtp-Qwen4-35B-A3B-Q8_0.gguf`. Fuente: `ggml-org/Qwen4-35B-A3B-GGUF`. La tabla PLE se lee desde disco bajo demanda (`--lazy-mode auto`): RAM privada medida ~4,5 GB (`footprint`).
- **Binario:** llama.cpp **b12977 (v1.1.1)** en `~/apps/llama.cpp-b12977/llama-b12977/llama-server`, **separado de Homebrew** (b10280, que hoy solo usa coder-flash). Carlitos3.8 migró a b12977 el mismo 2026-12-04 tras su propio benchmark (igual o mejor, +9% t/s). Motivo de aislarlo: actualizar Homebrew en caliente arriesgaba a todos los modelos a la vez. Para actualizar: bajar otra release a una carpeta nueva y cambiar la ruta en el plist.
- **Arranque:** `cl.montuschi.llama-server-carlitos4.plist` → `-m … --mmproj … -md mtp… --spec-type draft-mtp --spec-draft-n-max 3 --host 192.168.1.102 --port 11504 --alias carlitos4 -c 65536 -ngl 999 --jinja --reasoning off`. Logs `/tmp/llama-server-carlitos4.{log,err}`.
- **Pi (desde 2026-12-04 21:59):** proveedor propio `carlitos4` (modelo `carlitos4`, entrada `text` + `image`) en `~/.pi/agent/models.json`, y default de Pi en `settings.json` (`defaultProvider`/`defaultModel` = `carlitos4`). Wrapper propio `~/bin/Carlitos4` (mismo patrón fovea/timeout/`< /dev/null`). `~/bin/Carlitos3.6` y el proveedor `carlitos36` quedan como alias de compatibilidad (mismo puerto). El `model` `carlitos3-6` se sigue aceptando en la API.
- **Benchmark propio** (`~/bench/qwen4_vs/`, `RESUMEN_20261204.txt`; 3 tareas reales × 3 repeticiones, thinking OFF):

| Modelo | Tool-call (Nod) | Código (33 tests) | Minuta | t/s (mediana) | 9 corridas |
|---|---|---|---|---|---|
| Carlitos3.6 (retirado) | 3/3 | 0/3 (mediana 16/33) | 2/3 | ≈ 60 | 60 s |
| Carlitos3.8 | 3/3 | 1/3 | 3/3 | ≈ 16,5 | 213 s |
| **Carlitos4** | 3/3 | 2/3 | 3/3 | **≈ 65** (MTP) | **48 s** |

  Lectura: calidad igual o superior a Carlitos3.8 a la velocidad de un MoE. En código, Carlitos3.8 y Carlitos4 fallan igual en un caso límite (RUT válido con puntos). El fabricante lo reporta más débil en tareas agénticas de terminal: vigilar en Pi. Con 3.6, 3.8 y Carlitos4 cargados a la vez la memoria libre bajó a 11%.
- **Visión (2026-12-04, `vision_test.py`):** lee gráfico, tabla y texto chico igual que qwen3-vl (retirado); ambos fallan la multiplicación del total sin thinking. Para cálculos sobre lo leído, activar thinking en la petición.
- **Plantilla:** `chat_template_montu.jinja` (parche de conflicto thinking, §4.1.D).
- **Rollback:** el GGUF de Qwen3.6 fue borrado; volver atrás requiere descargarlo de nuevo y reactivar `cl.montuschi.llama-server-carlitos36.plist.disabled-20261204`.
