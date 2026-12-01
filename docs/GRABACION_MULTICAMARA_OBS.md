# Grabación multicámara con OBS — Mac Studio ("Estudio Bajo")

**Creado:** 2026-11-26 · **Responsable:** Miaude (Mi TI) · **Estado:** en configuración (pausado tras fase de audio)

Proyecto personal de Montu: grabar videos para sus canales de YouTube (arreglos de línea de bajo; canal de neurodivergencia) con varias cámaras simultáneas y audio de calidad, controlado por Claude vía MCP.

## Objetivo y arquitectura

- Grabar en OBS varias cámaras en un solo archivo, en un lienzo 4K "en grilla": cada cámara ocupa una celda de 1920×1080 y en edición se recorta la celda del ángulo que convenga. Sincronía garantizada por construcción (un solo reloj), sin plugins.
- Audio en pistas separadas dentro del mismo archivo (mezcla, bajo, mic, GarageBand).
- Para el canal musical, el audio maestro es el bounce de GarageBand; el audio de OBS sirve como referencia de sincronía en edición.
- El iPad Pro 12.9" (3ª gen) graba localmente con su app Cámara y se sincroniza en edición por audio.
- Edición: ffmpeg orquestado por Claude (sincronía, cortes por ángulo, export) + DaVinci Resolve gratis para retoque visual. iMovie descartado (sin multicámara ni scripting).

## Restricciones verificadas (no repetir el análisis)

- Mac Studio no tiene cámara integrada: en macOS Tahoe, Continuity Camera inalámbrica no aparece si no hay al menos una cámara física conectada (bug de Apple reportado en foros, sin corrección a nov-2026). Solución: webcam USB conectada permanentemente o iPhone por cable.
- Continuity Camera como webcam de Mac es solo para iPhone. El iPad no se puede usar como webcam del Mac de forma nativa (Apple solo lo permite hacia Apple TV).
- Plugin Source Record descartado: reportes de inestabilidad en macOS Tahoe. Se usa la grilla 4K en su lugar.

## Componentes instalados

| Componente | Detalle |
|---|---|
| OBS Studio | 33.0.3 vía `brew install --cask obs` → /Applications/OBS.app |
| obs-websocket | Integrado en OBS. localhost:4455, autenticación activa. Password en `~/Library/Application Support/obs-studio/plugin_config/obs-websocket/config.json` (no copiarla a documentos). Escucha en todas las interfaces (*:4455); pendiente evaluar restringir a localhost |
| obs-mcp | 0.2.0 (github.com/xDarkzx/OBS_MCP, Apache-2.0, 148 herramientas). `uv tool install obs-mcp --python 3.12 --with "mcp<2"` → `~/.local/bin/obs-mcp`. Registrado como `obs` en `claude_desktop_config.json` |
| obscall | `~/.local/bin/obscall`: cliente stdio de obs-mcp para operar OBS desde sesiones donde el MCP no está cargado. Uso: `obscall '[{"name":"get_input_list"}]'` |

## Perfil de OBS ("Sin_título")

| Parámetro | Valor |
|---|---|
| Lienzo y salida | 3840×2160 (sin reescalado) |
| FPS | 60 |
| Modo de salida | Simple (multipista vía `SimpleOutput.RecTracks`) |
| Codificador | `apple_h264` (hardware VideoToolbox) |
| Calidad | HQ |
| Formato | hybrid_mov |
| Pistas grabadas | RecTracks=15 → pistas 1 a 4 |
| Carpeta | ~/Movies/EstudioBajo (capturas de control en `_qa/`) |

Codificadores por hardware disponibles (log de OBS): H.264 (`com.apple.videotoolbox.videoencoder.ave.avc`), HEVC (`...ave.hevc`), ProRes 422 (`...appleproreshw.422`). El modo Avanzado trae x264 por software como codificador: no usarlo a 4K60.

## Escena "Estudio Bajo"

| Fuente | Tipo | Dispositivo | Formato real | Ubicación / pistas |
|---|---|---|---|---|
| Cam iPhone | macos-avcapture | iPhone 12 Pro Max por cable (UID 635BA47D-…-6B8B00000001) | Máx. 1920×1080@60 o 1920×1440@30 | Celda (0,0) |
| Cam Webcam | macos-avcapture | UVC Camera VID 4817 / PID 17185 (UID 0x833000012d14321) | Máx. 1920×1080@30 | Celda (1920,0) |
| Bajo Scarlett | coreaudio_input_capture | Focusrite Scarlett 2i2 4ª gen, 44,1 kHz | 2 canales | Pistas 1 + 2 |
| Mic Voz | coreaudio_input_capture (global, ex "Mic/Aux") | Trust GXT 232, 44,1 kHz | 1 canal | Pistas 1 + 3 |
| GarageBand | sck_audio_capture (audio de app) | `com.apple.garageband10` | — | Pistas 1 + 4 |

Fila inferior del lienzo libre para una tercera cámara en vivo.

"Capture Inactive" (AppleUSBAudioEngine:Huawei:HiCamera) es el micrófono de la webcam; no funciona y no se usa.

No unificar a 48 kHz: la Scarlett la comparte GarageBand a 44,1 kHz; OBS remuestrea internamente.

## Incidentes y lecciones

1. **obs-mcp no arrancaba** (`ModuleNotFoundError: mcp.server.fastmcp`): obs-mcp 0.2.0 no fija versión del SDK `mcp`; uv instaló 2.x, que renombró FastMCP. Corrección: `--with "mcp<2"` (mcp 1.30.0). Ante una reinstalación, mantener ese pin.
2. **OBS se cerró** al pedir por WebSocket la lista de la propiedad `application` de una fuente sck_audio_capture. Regla: no enumerar esa propiedad; asignar el bundle id directo con `set_input_settings`.
3. **Formato de cámara no aplicado** (`Configured format not found on device` en el log): las claves de formato personalizado (`use_preset:false`, `resolution`, `frame_rate`) puestas por WebSocket no bastan. Las propiedades de formato no son consultables por WebSocket. Método acordado: fijar el formato una vez en la interfaz de OBS, leer los settings resultantes y replicarlos.

## Pendientes

- [ ] Montu fija en la interfaz el formato del iPhone (sin preajuste, 1920×1080, 60 fps); Miaude lee los settings y replica en la webcam (1080p30).
- [ ] Confirmar en qué entrada de la Scarlett va el bajo (1 o 2) y forzar mono si corresponde (casilla "Mono" en Propiedades de audio avanzadas).
- [ ] Prueba con GarageBand abierto: verificar que la captura de audio de la app engancha.
- [ ] Grabación de prueba de 30 s + verificación con ffprobe (4 pistas de audio, 3840×2160, 60 fps).
- [ ] Reencuadrar el iPhone hacia Montu y el bajo.
- [ ] Pipeline de edición con ffmpeg (sincronía por audio, cortes por ángulo, audio maestro de GarageBand); evaluar integrarlo al MCP Estudio-Video. Evaluar también el editor "weftcut" (cask de Homebrew descrito como controlable por MCP; no validado).
- [ ] Evaluar restringir obs-websocket a localhost.
