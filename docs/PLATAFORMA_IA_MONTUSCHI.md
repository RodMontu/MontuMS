# Plataforma IA Montuschi (Dify + modelos locales) — estado y pendientes

**Última actualización:** 2026-10-09. **Responsable técnico:** Mi TI / Miaude. **Sin credenciales en este archivo** (ver sección Topología).

## Qué es y decisiones de arquitectura

Plataforma web de chat y flujos agénticos para uso personal de Montu y, a futuro, producto white-label B2B para clientes de Montuschi Consultores y OP Risk. Decisiones vigentes:

- **Backend headless:** Dify CE (Community Edition), usado solo como motor de lógica, RAG y enrutamiento agéntico por API REST. No se expone su interfaz nativa a clientes finales por restricciones de licencia sobre white-labeling multi-tenant.
- **Frontend propio (pendiente de construir):** diseño limpio (paleta Tailwind slate/indigo, barra lateral de proyectos/chats) más un editor visual de nodos con React Flow que se traduce al DSL (YAML/JSON) nativo de Dify.
- **Herramientas:** todo por MCP (streamable-http), con Dify como único punto de entrada que decide cuándo invocarlas.
- **Inferencia:** en el laboratorio, modelos locales llama-server en el Mac Studio (corrección 2026-10-09: no es Ollama, ver sección Modelos). En clientes finales se planea vLLM on-premise.
- **Separación de capas:** el Mac Studio es nodo de cómputo y NO corre Docker (un intento de Antigravity de instalar Docker/Colima/Lima ahí se revirtió por completo en septiembre). Los contenedores viven solo en serverX.

## Topología y endpoints

- **Dify CE 1.17.1** en serverX (192.168.1.111): `/home/x/docker/dify/docker/` (docker compose), contenedores con restart `always`. Nginx en :80/:443, plugin daemon :5003, Postgres con bases `dify` y `dify_plugin`.
- **Panel de administración:** `http://192.168.1.111/apps`. Admin: `admin@montuschi.cl`. La clave está solo en `/Users/montu/Projects/plataforma_ia_montuschi/CREDENTIALS.md` (Mac Studio); nunca copiarla a documentación.
- **MCPs registrados en Dify (3 proveedores):** La Biblioteca `192.168.1.111:8813/mcp`, OP Risk RAG `192.168.1.111:8814/mcp`, Graphify `192.168.1.102:8815/mcp` (Mac Studio, LaunchAgent `cl.montuschi.graphify-mcp`, solo lectura).
- **Inferencia:** Mac Studio 192.168.1.102, servida por Model Manager (`http://192.168.1.102:8091`).

## Modelos locales conectados a Dify

- Plugin `langgenius/openai_api_compatible` 0.0.68 instalado el 2026-10-09 (el plugin `langgenius/ollama` 1.0.2 sigue instalado pero sin uso).
- `carlitos3-6` (qwen3.6:35b-a3b) en `http://192.168.1.102:11504/v1` y `carlitos3-8` (qwen3.8:27b) en `http://192.168.1.102:11505/v1`. Contexto 65536, tool-calling activado, sin visión. Default LLM del workspace: `carlitos3-6` (desde 2026-12-04 el puerto 11504 lo atiende Carlitos4, Qwen4-35B-A3B).
- **Apps creadas:** "Chat Qwen3.6 35B-A3B" y "Chat Qwen3.8 27B" (chatbots simples, un modelo cada una). La URL de uso se obtiene en Dify, app, Run App.
- **Operación:** Dify no arranca modelos. Montu los habilita en Model Manager; si un modelo está descargado, su chat falla hasta que se cargue.
- **Si cambia el puerto de un modelo** hay que actualizar el endpoint en Dify (Ajustes, Proveedores de modelos) y `/srv/librechat/librechat.yaml`.
- **Aprovisionamiento reproducible:** `/Users/montu/Projects/plataforma_ia_montuschi/provision_dify.py` (Mac Studio), idempotente. Se autentica con la clave de admin leída localmente. Ojo: Cloudflare del marketplace de Dify bloquea el User-Agent por defecto de Python (error 1010); el script envía User-Agent de curl.
- **Verificación de punta a punta (2026-10-09):** ambas apps respondieron por la web API en unos 4 s. En Dify 1.17.1 el token de la web API va en el header `X-App-Passport` (más `X-App-Code`), no en `Authorization`.

## Cambio de puerto: qwen3-vl de 11504 a 11506 (2026-10-09)

- **Problema:** Model Manager definía VL y Carlitos3.6 en el mismo puerto 11504 con `grupo_puerto` (exclusión mutua): no podían estar cargados a la vez.
- **Cambio:** plist `cl.montuschi.llama-server-vl.plist` con `--port 11506`; en `/Users/montu/apps/model-manager/server.py` el VL pasa a `puerto` 11506 y `grupo_puerto` queda en None para VL y Carlitos3.6; reinicio solo del proceso `cl.montuschi.model-manager` (los llama-server no se tocaron).
- **Consumidores afectados:** ninguno. LibreChat en 11504 es Carlitos3.6, y Dify tampoco usa el VL.
- **Verificación:** VL cargado con Carlitos3.6 y Carlitos3.8 corriendo: 11504, 11505 y 11506 respondieron `/v1/models` simultáneamente. Después el VL se descargó (estado final igual al previo: VL apagado).
- **Respaldos y rollback:** `server.py.bak.20261009_224137` y `cl.montuschi.llama-server-vl.plist.bak.20261009_224137` (ver LOG_CAMBIOS_2026.md, entrada 2026-10-09). Siguiente puerto libre: 11507.

## Pendientes (estado al 2026-10-09)

1. **Frontend propio y editor React Flow:** hito siguiente, no iniciado. Antes definir si el uso diario (que hoy cubren las dos apps de chat de Dify) hace urgente el frontend.
2. **Agentes con MCP:** las dos apps son chatbots simples sin herramientas. Falta crear un app tipo Agente que use La Biblioteca, OP Risk RAG y Graphify, y probar cada tool de punta a punta. El contexto original hablaba de 12 tools (4 + 1 + 7); solo está verificado que los 3 proveedores MCP existen en la base de Dify, no el conteo ni su funcionamiento.
3. **Ollama solo en 127.0.0.1:11434:** contradice la decisión del 2026-10-02 de exponerlo a la LAN (verificado 2026-10-09: no responde por 192.168.1.102:11434). Impacto: `biblioteca/clasificar_directo.py` usa esa URL y hoy fallaría; el plugin Ollama de Dify tampoco alcanzaría. Decidir entre exponer Ollama o apuntar el clasificador a un llama-server por `/v1`.
4. **Registrar más modelos en Dify** si se quieren usar: VL (qwen3-vl-30b-a3b en 11506, con soporte de visión activado), Flash 11500, Lite 11502, coder-flash 11503, Pro 11501.
5. **Decidir reemplazo de Jan.app y LibreChat:** hoy coexisten. LibreChat sigue operativo (Mac-Carlitos36 y Mac-Carlitos38 apuntan bien a 11504 y 11505). Jan.app mantiene el backlog BACKLOG-JAN-PRO-PROVIDER.
6. **Copia de código de Dify en el Mac:** existe `/Users/montu/Projects/plataforma_ia_montuschi/dify-backend` y también `/home/x/docker/dify/api` en serverX. Revisar si la del Mac es necesaria (la ejecución real es solo en serverX).
7. **Credenciales:** la clave de admin de Dify quedó visible en el log de una sesión de Claude el 2026-10-09 por un enmascarado fallido. Evaluar rotarla y actualizar CREDENTIALS.md.
8. **Versionar `provision_dify.py`:** vive solo en el Mac, fuera del repo MontuMS.
9. **Producción en cliente:** empaquetado on-premise y vLLM no iniciados.
