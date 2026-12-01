# INVENTARIO_PROTOCOLOS.md — Metodología, Reglas y Seguridad
**Fecha de consolidación:** 2026-08-25
**Fuentes documentales revisadas:** `REGLAS_CARDINALES_FLUJO_ORQUESTADO.md`, `AGENTES_ECOSISTEMA.md`, `INVENTARIO_MAESTRO.md`, `LOG_CAMBIOS_2026.md`, `carlitos-sp.md`, `aurora-sp.md`, `CLAUDE.md`, y configuraciones activas en disco.

---

## 1. Metodología Sinérgica (Versión Actual: MS v3.0 — Harness Engineering)

### 1.1 Arquitectura de 4 Capas
1. **Arquitecto:** **Claude (Miaude)** — Planificación de alto nivel, visión estratégica, RCA (Root Cause Analysis), decisiones binarias complejas y redacción de especificaciones.
2. **Subgerentes / Líderes de Apoyo:** **Gemini Chat / ChatGPT / QRO** — Análisis multimodal, red-teaming de arquitectura, deep research y contexto masivo (1M+ tokens).
3. **Coordinador / Orquestador de Ejecución:** **CCa (Claude Code CLI)** — Puente operativo de ejecución en servidores, orquestación de tareas de desarrollo y supervisión documental.
4. **Ejecutores Especializados:**
   - **agy (Antigravity CLI):** Ejecución frontend, automatización y análisis de primer nivel sin costo de API.
   - **Carlitos (`pi` + `qwen3-coder-next`):** Implementación atómica de código, completion mecánico y edición guiada por diffs.
   - **Aurora (`pi` + `qwen3-coder-next`):** Clasificación, etiquetado y resúmenes para La Biblioteca (MontuMS) bajo supervisión de CCa.
   - **Hermes Gateways (Rabín / Risko):** Asistentes ejecutivos y mensajería en serverX (Telegram).

### 1.2 Jerarquía y Reglas de Invocación
- **Principio de Desintermediación Humana:** Montu no actúa como mensajero copiando y pegando prompts entre agentes. La coordinación y el paso de contexto ocurren de forma directa y estructurada entre capas.
- **Ruta de Instrucción Correctiva:** Las instrucciones correctivas y de cambio de diseño van de Montu directamente a Miaude (Arquitecto). Los ejecutores no alteran especificaciones por iniciativa propia.
- **Separación de Roles (Generator vs Evaluator):**
  - El agente **Generator (D1)** nunca evalúa su propio trabajo.
  - La evaluación adversarial **(D2)** la realiza un modelo o agente independiente antes de integrar cambios.
- **Routing Determinista:** Prohibido el enrutamiento de tareas basado en decisiones probabilísticas de LLMs pequeños; todo routing responde a configuraciones explícitas y scripts verificados.

---

## 2. Protocolo "Miaude-sin-Montu"

### 2.1 Activación y Filosofía
El protocolo "Miaude-sin-Montu" se activa cuando Miaude (Claude) o CCa deben orquestar sesiones de ejecución técnica autónoma o semi-autónoma para resolver tareas complejas, benchmarks o refactorizaciones sin requerir la presencia sincrónica continua de Montu en cada paso atómico.

### 2.2 Matriz de Autonomía vs. Confirmación Explícita

| Tipo de Acción / Operación | Nivel de Autonomía | Requisito Previo / Regla de Ejecución |
|---|---|---|
| **Lectura, diagnóstico e inspección de estado en vivo** | **Autonomía Total** | Ejecución obligatoria antes de cualquier modificación. Prohibido asumir estado. |
| **Ejecución de tests locales y benchmarks** | **Autonomía Total** | Uso de timeouts explícitos y loops de espera síncronos controlados. |
| **Edición de código dentro del sandbox/proyecto asignado** | **Autonomía Total** | Respetar constraints del proyecto; generar diffs limpios. |
| **Reinicio de servicios Docker / Microservicios locales** | **Autonomía Controlada** | Backup previo con timestamp de archivos de configuración antes de reiniciar. |
| **Git Commit local (staging y commit)** | **Autonomía Controlada** | Mensajes de commit estructurados y trazables. |
| **Git Push a rama `main` / Repositorios remotos** | **Confirmación Explícita Requerida** | **PROHIBIDO** el push automático sin revisión y aprobación previa de Montu. |
| **Envío de correos electrónicos externos** | **Confirmación Explícita Requerida** | Siempre generados como borrador (`draft`). Nunca envío directo desatendido. |
| **Conexión a VPN / Red de Clientes (Torres Ocaranza)** | **Confirmación Explícita Requerida** | Prohibido ejecutar scripts de conexión VPN (`conectar_to_vpn.sh`) sin instrucción directa. |
| **Modificación de reglas de firewall o eliminación masiva** | **Confirmación Explícita Requerida** | Riesgo de bloqueo de acceso remoto; requiere validación humana. |

---

## 3. Reglas Cardinales del Flujo Orquestado

1. **Montu no es canal de retransmisión:** Los ejecutores y coordinadores intercambian artefactos directamente.
2. **Control de Producción (No Push sin PR/Validación):** Ningún agente realiza `git push` a `main` sin revisión explícita de Montu.
3. **Carga Obligatoria de Contexto:** Antes de cualquier intervención, se lee el estado real de la infraestructura y el código en disco.
4. **Regla Hashimoto (Zero Residual Failures):** Todo error documentado en los registros de fallo (`FAILURE_LOG`) debe originar una regla técnica o guardrail preventivo que impida su repetición.
5. **Evaluación Adversarial Independiente:** El evaluador (D2) siempre es un agente o modelo diferente al generador (D1).
6. **Manejo Seguro de Comunicaciones:** Toda salida hacia plataformas externas (correo, mensajes a terceros) se formula en estado de borrador/revisión.

---

## 4. Reglas Sagradas Operacionales Dispersas

- **RCA (Root Cause Analysis) Obligatorio antes de Parchar:** Prohibido aplicar parches ciegos o soluciones reactivas sin aislar la causa raíz real del fallo.
- **Disciplina de Backups con Timestamp:** Antes de modificar cualquier archivo de configuración (`config.yml`, `librechat.yaml`, plists, `config.yaml`), se debe generar una copia de seguridad fechada (ej. `archivo.bak.YYYYMMDD_HHMMSS`).
- **Timeouts Explícitos en Procesos Locales:** Toda invocación a modelos locales o subprocesos debe contar con un timeout definido para prevenir bloqueos silenciosos o cuelgues indefinidos.
- **Blindaje de `stdin` en Invocaciones Headless:** Todo comando de agente ejecutado en segundo plano o modo one-shot debe desacoplar o redirigir `stdin` (`< /dev/null`) para evitar esperas infinitas de fin de archivo.
- **Aislamiento Estricto de Datos de Clientes:** La información sensible, código fuente de clientes (ej. Torres Ocaranza / OptiFierro) y datos nominados nunca deben salir del perímetro local o cuentas empresariales autorizadas.

---

## 5. Protocolos de Seguridad y Acceso a Clientes (Torres Ocaranza)

- **Separación de Identidades SSH:** Llave dedicada `~/.ssh/id_optifierro` configurada con `IdentitiesOnly yes` y `StrictHostKeyChecking accept-new` para el host remoto `192.168.1.65` (usuario `OptiFierro`).
- **Protocolo de Conexión VPN:** Controlado por el script `/Users/montu/conectar_to_vpn.sh`.
  - *Estado operativo actual:* **Pendiente de verificación manual en vivo** (no ejecutado durante el levantamiento por requerimiento de seguridad).
- **Aislamiento Perimetral:** Los entornos de desarrollo y evaluación de clientes operan en contenedores o redes Docker aisladas sin visibilidad hacia el tráfico general de serverX.

---

## 6. Plan Maestro de Seguridad y Estado de Avance

| Fase / Capa de Seguridad | Componente / Control | Estado Actual según Documentación y Evidencia en Vivo |
|---|---|---|
| **Capa 1: Perímetro Externo** | Cloudflare Zero Trust (Tunnels) | **100% Operativo**. IP pública GTD sin puertos expuestos (0 abiertos). Tráfico filtrado por Cloudflare. |
| **Capa 2: Red Interna y DNS** | Pi-hole DNS perimetral | **Operativo** en serverX (`192.168.1.111:53`). Bloqueo de telemetría y dominios maliciosos. |
| **Capa 3: Aislamiento de Secretos** | Directorio Vault (`/home/x/.vault/`) | **Operativo**. Credenciales y llaves de servicio (`service-account.json`) restringidas con permisos de usuario. |
| **Capa 4: Zero Trust Access (IdP)** | Políticas Cloudflare Access | **Parcialmente Implementado**. Configurado en subdominios críticos; pendiente aplicación de reglas para `gauth.montuschi.cl`. |
| **Capa 5: Respaldo y Continuidad** | Rutinas ARCA / Sincronización NAS | **Operativo**. Respaldos en discos permanentes y montajes NFS automáticos en Mac Studio. |

---

## 7. Flujo Documental del Ecosistema

- **Quién Redacta y Registra:**
  - **CCa / Aurora:** Responsables operativos de escribir bitácoras, registrar entradas en `LOG_CAMBIOS_2026.md` y actualizar índices técnicos.
  - **Miaude (Claude):** Redacta especificaciones arquitectónicas, análisis de causa raíz y directrices metodológicas.
- **Quién Supervisa y Valida:**
  - **Miaude:** Supervisa la coherencia técnica entre documentos, el inventario maestro y los requerimientos del ecosistema.
- **Quién Autoriza y Commitea:**
  - **Montu:** Validación final indispensable antes de integrar cambios en ramas principales (`main`) o consolidar versiones de producción.\n