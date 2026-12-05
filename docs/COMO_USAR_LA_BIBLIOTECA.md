# La Biblioteca — Referencia canónica de uso

**Audiencia:** Miaude (en cualquier chat futuro), CCa, Rabín, Carlitos, agy, los agentes de LibreChat y cualquier agente nuevo del ecosistema de Montu. También Montu, si necesita repasar el diseño.

**Última actualización:** 2026-12-04 — el LLM de `clasificar_directo.py` (:11504, `carlitos3-6`) ahora lo atiende Carlitos4 (Qwen4-35B-A3B). Antes: 2026-11-15, Miaude es el bibliotecario responsable; `clasificar_directo.py` migrado de Ollama a llama-server.

---

## 1. Qué es La Biblioteca

Un catálogo/índice sobre la documentación técnica de MontuMS. No reemplaza los documentos fuente: vive **junto a ellos** como capa de búsqueda rápida, para que ningún agente (ni Miaude) tenga que cargar un archivo completo en contexto solo para encontrar un dato puntual.

Ubicación técnica: `/home/x/MontuMS/biblioteca/` en serverX (192.168.1.111, usuario `x`).

## 2. Roles — quién escribe y quién lee

| Rol | Quién | Alcance |
|---|---|---|
| **Bibliotecario responsable** | **Miaude** (Claude, chat del proyecto Mi TI) | Decide qué se documenta, en qué archivo y sección; escribe en `docs/` y en el catálogo (`registrar_cambio`); mantiene LOG_CAMBIOS e INVENTARIO_MAESTRO al día sin esperar a que Montu lo pida. |
| Escritor delegado | **CCa** (Claude Code) | Autorizado de forma general (Montu, 14-09-2026) cuando Miaude le delega una tarea de documentación. Miaude revisa el resultado. |
| Consulta | Agentes de **LibreChat** (p. ej. Aurora, Nacho), Rabín, Carlitos, agy | Solo lectura (`buscar_tema`, `obtener_ultima_version`, `buscar_credencial`). Montu los usa ocasionalmente para consultar. No escriben en el catálogo salvo instrucción explícita de Montu para ese caso; si lo hacen, Miaude lo revisa después. |
| Supervisor | **Montu** | Recibe en pantalla lo documentado, solo para tomar conocimiento. No es un paso de aprobación. |

**Historia:** Aurora fue la bibliotecaria hasta el 2026-08-25 (se colgaba sin salida en invocaciones reales). Hoy "Aurora" es solo el nombre de un agente de consulta en LibreChat (modelo carlitos3-6, atendido por Carlitos4 desde 2026-12-04), sin rol de escritura. El wrapper CLI `~/bin/aurora` y `harness/aurora/HARNESS.md` quedan retirados.

## 3. Principio arquitectónico central: escritura con criterio, lectura rápida

- **Escritura (lenta, con criterio):** la hace el bibliotecario (Miaude) o su delegado. Clasifica, decide destino, sintetiza el resumen y registra.
- **Lectura (rápida, directa, sin LLM de por medio):** cualquier consulta se hace **directo contra el catálogo SQLite** (FTS5): milisegundos, no una conversación con un agente.

**Regla dura:** ningún agente debe pedirle a otro agente o modelo "¿dónde está tal cosa?" para una lectura simple. Se consulta el catálogo.

## 4. Componentes técnicos

| Componente | Ubicación | Función |
|---|---|---|
| `catalogo.db` | `biblioteca/catalogo.db` | SQLite con FTS5. Tablas: `documentos`, `documentos_fts`, `credenciales`, `relaciones`. WAL activado. |
| `indexador.py` | `biblioteca/indexador.py` | Escaneo mecánico de `.md` en `MontuMS/` y `MontuMS/docs/` (recursivo), divide por headers `##`/`###`, upsert idempotente, limpia huérfanos. `--solo-archivo docs/<x>.md` para uno. Su resumen es mecánico (corta texto): para secciones con tablas hay que sobrescribirlo con `registrar_cambio`. |
| `clasificador.py` | `biblioteca/clasificador.py` | Heurística de tags por palabras clave. |
| `clasificar_directo.py` | `biblioteca/clasificar_directo.py` | Resumen + tags en volumen con un LLM local: `POST http://192.168.1.102:11504/v1/chat/completions`, `model=carlitos3-6` (llama-server; desde 2026-12-04 lo atiende Carlitos4), JSON estricto, timeout 120 s. Requiere el modelo de :11504 cargado. Nunca pasa por el bucle agéntico de Claude Code. |
| `mcp_tools/` | `biblioteca/mcp_tools/` | `buscar_tema`, `obtener_ultima_version`, `registrar_cambio`, `buscar_credencial`. Importan `pysqlite3`, disponible en el contenedor `biblioteca-mcp`, no en el Python del host. **Nunca** abrir `catalogo.db` con el `sqlite3` estándar en el mismo proceso que `mcp_tools`: dos librerías SQLite en un proceso no comparten los bloqueos y pueden corromper la base (incidente 2026-11-15, sin daño: `integrity_check` ok). Usar solo `pysqlite3`. |
| `biblioteca-mcp` | contenedor Docker, puerto 8813, path `/mcp`; `biblioteca.montuschi.cl` | Expone las 4 herramientas por MCP. Monta `MontuMS/biblioteca` en `/app/biblioteca` (rw). |

## 5. Cómo consultar (lectura, el 95% del uso)

- **`buscar_tema(query)`**: búsqueda de texto completo sobre archivo, sección, resumen y tags. Sanitiza el query solo (desde 2026-08-29): texto natural, con guiones o fechas, funciona directo.
- **`obtener_ultima_version(archivo, seccion)`**: fecha de actualización y resumen de una sección puntual.
- **`buscar_credencial(query)`**: **solo metadata** (servicio, variable, `.env`, fecha de rotación). Nunca el valor.

Vía MCP (`biblioteca-mcp`, :8813) cuando el agente lo tiene conectado. Por SSH:
```bash
docker exec biblioteca-mcp python -c "import sys; sys.path.insert(0,'/app/biblioteca'); from mcp_tools.buscar_tema import buscar_tema; print(buscar_tema('llama-server'))"
```

## 6. Cómo archivar información nueva (escritura: protocolo del bibliotecario)

1. **Destino:** decidir archivo y sección en `docs/` (fuente de verdad, §8). Cambios de infraestructura → entrada nueva al inicio de `LOG_CAMBIOS_2026.md` + actualizar la sección de `INVENTARIO_MAESTRO.md`. Temas con identidad propia → documento propio en `docs/`.
2. **Respaldo** antes de editar: `cp -p <archivo> <archivo>.bak_pre_<tema>_<YYYYMMDD_HHMMSS>`.
3. **Escribir el `.md`.** Toda entrada del LOG lleva su bloque "Changelog/GitHub".
4. **Indexar:** `python3 indexador.py --solo-archivo docs/<archivo>.md` (desde `biblioteca/`, en el host). El indexador **no borra** las secciones que se eliminaron o renombraron dentro del archivo: hay que borrar esas filas a mano (con `pysqlite3`, dentro del contenedor).
5. **Resumen:** para secciones nuevas o con tablas, sobrescribir el resumen mecánico con una síntesis en prosa vía `registrar_cambio(archivo, seccion, resumen, tags, tipo)`, ejecutado dentro del contenedor `biblioteca-mcp`. En volumen se usa `clasificar_directo.py`.
6. **Verificar** con `buscar_tema` que la entrada aparece bajo la ruta correcta.
7. **Informar a Montu en pantalla** (en el chat): qué se documentó, dónde y el texto o resumen registrado. Es solo para que tome conocimiento; no se espera aprobación.
8. **Git:** el commit a MontuMS se hace solo cuando Montu lo pide. Si el árbol tiene cambios ajenos sin commitear, se commitean solo los archivos propios.

### Convención del campo `archivo` (obligatoria)

`archivo` es la ruta **relativa a `MontuMS/`** (`docs/LOG_CAMBIOS_2026.md`), nunca el nombre suelto. `limpiar_huerfanos` borra toda fila cuyo `archivo` no exista bajo `MontuMS/` (incidente 2026-10-22, 16 filas). `registrar_cambio` normaliza un nombre suelto a `docs/<nombre>` solo si ya está catalogado así; para un archivo nuevo, la ruta correcta es responsabilidad de quien registra.

### Criterio de granularidad (obligatorio)

- Tabla o lista con ítems independientes → una fila por ítem, o una síntesis que nombre cada ítem si la tabla vive en una sola sección.
- Prosa sobre un solo tema → una sección.
- `resumen` **siempre** es síntesis en prosa. Nunca copia literal (tablas crudas, `|---|`): ya causó un bug real (55 filas corregidas).

## 7. Advertencia crítica: incidente ya ocurrido, no repetir

Invocar un modelo local **a través del bucle agéntico de Claude Code** (`--model <x> --dangerously-skip-permissions` con `ANTHROPIC_BASE_URL` apuntando a un servidor local) para tareas largas y desatendidas **no es confiable**: una sesión quedó colgada **9+ horas** sin resultado ni error, porque esa vía no tiene timeout.

**Arquitectura correcta:** el modelo local se llama por HTTP directo a la API OpenAI de **llama-server** (nunca Ollama, ver `docs/LLM_LOCALES_COMO_ACCEDER.md`), con timeout obligatorio (`clasificar_directo.py` es la referencia). La lectura de archivos y las herramientas (`registrar_cambio`, git) las ejecuta siempre un orquestador confiable (Miaude o CCa), nunca el modelo local.

## 8. Fuente de verdad y exclusiones

- **Fuente de verdad:** `/home/x/MontuMS/docs/`. No recrear duplicados en la raíz de `MontuMS/`.
- **Exclusiones permanentes del índice:** `miau_nube_copia/`, `/mnt/extra/DOCUMENTOS_TECNICOS/` (histórico intocable), `/home/x/.vault/` (credenciales), `biblioteca/` (no se autoindexa).

## 9. Bóveda de credenciales

`/home/x/.vault/`: fuera de git, permisos 700/600, un `.env` por servicio. El catálogo solo guarda metadata. `vault_run.sh` inyecta variables al shell sin exponerlas a ningún LLM, incluido Miaude.

## 10. Estado actual

681 filas en `documentos` al 2026-11-15. `biblioteca-mcp` operativo en :8813.

## 11. Proyectos relacionados (no confundir)

- **Contrato de futuro frontend:** `biblioteca/docs/CONTRATO_FUTURO_FRONTEND.md`.
- **Risko + OP Risk:** sistema hermano (catálogo + bibliotecario) para la documentación de OP Risk en Google Drive. Separado; no comparte catálogo con La Biblioteca de MontuMS.
