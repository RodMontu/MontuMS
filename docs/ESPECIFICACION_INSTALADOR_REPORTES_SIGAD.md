# Especificación del instalador «Reportes Automáticos SIGAD» (Windows)

**Fecha:** 2026-10-23 · **Estado:** diseño aprobado por Montu (dictados del 23-10-2026) · **Responsables:** Mi TI y Montu

## 1. Objetivo
Entregar a la Agencia de Aduanas (cliente de Montuschi Consultores SpA) los 3 reportes automáticos (Tracking ETA, ParaFM y Operaciones x Estado) como programa instalable para Windows 11, usable por una persona no técnica (Gastón Pizarro). serverX sigue operando hasta el corte.

## 2. Decisiones acordadas
- **Sistema operativo:** Windows 11, en el PC de Gastón (el mismo donde corre Cartera SAC). Es temporal: más adelante se migra al Mac Studio de la Agencia, por lo que el código debe quedar portable a macOS.
- **Instalador:** asistente en español, sin lenguaje técnico, con barra de progreso. Nombre por defecto «Reportes Automáticos SIGAD», publicado por Montuschi Consultores SpA. Instalación por usuario (sin pedir administrador).
- **Datos que ingresa Gastón (nada va incrustado en el instalador):** correo emisor y su contraseña de aplicación; usuario y clave de SIGAD; destinatarios de cada reporte; destinatarios de avisos de falla.
- **Secretos:** en el Administrador de credenciales de Windows. La configuración no secreta (destinatarios, horarios) va en un archivo local editable desde el panel.
- **Panel local «Configuración y estado»:** estado por reporte con semáforo; destinatarios editables; cuentas con botón Probar; horarios (solo lectura); enviar correo de prueba; ejecutar ahora (con aviso de sesión única de SIGAD); copiar información para soporte (registros sin secretos). Solo escucha en 127.0.0.1.
- **Correo:** smtp.gmail.com con contraseña de aplicación (requiere verificación en 2 pasos; se revoca si cambia la clave de la cuenta). Límites de Workspace: 2.000 mensajes diarios y 25 MB por mensaje.
- **Horarios:** lunes a viernes 06:05, 11:05, 13:05, 15:05 y 17:05 mediante tareas programadas de Windows.
- **SIGAD:** un solo login por horario (Tracking reutiliza la descarga de ParaFM); reintento rápido con sesión nueva; más intentos en Operaciones; registro de evidencia cuando fallan los frames. Con la plataforma, entre el 33 % y el 52 % de los logins sirven (medición 6 al 23 de octubre).
- **Contrato con Cartera SAC:** remitente, asuntos y adjuntos no cambian respecto de serverX. Ajuste automático y opcional del filtro de Cartera SAC (config.py en el PC de Gastón), con respaldo previo, para agregar el remitente nuevo. Autorizado por Montu.
- **Corte con rollback:** no se opera en paralelo (SIGAD permite una sesión por usuario). Se pausan los timers de serverX, se activan las tareas de Windows el mismo día, y serverX se reactiva con un comando si algo falla. Apagado definitivo tras 3 días hábiles completos.
- **Pruebas:** VM Windows 11 Pro en serverX (internet y capturas disponibles). La ejecuta Montu a mano, con snapshot antes de cada prueba y guiado por Mi TI. SIGAD real solo en ventana supervisada con serverX pausado.
- **Avisos de falla (decisión del 23-10, 13:50):** van solo a la dirección que indique Gastón. La copia a soporte (Montuschi Consultores) es opcional y viene desactivada. Cartera SAC lee la bandeja de Gastón, por lo que los avisos no pueden contener las palabras que usa para identificar reportes: lo verifica una guardia en tiempo de ejecución (`contrato.armar_aviso`) y una prueba automática.

## 3. Arquitectura
Núcleo portable en Python 3.12 (extractores y scrapers existentes, conversión, correo por SMTP), configuración en archivo más credenciales del sistema, panel local con FastAPI, ejecutores por horario, e instalador Inno Setup con Python embebido y navegadores de Playwright incluidos. Se compila en la VM con un solo script.

**Alcance medido del código de serverX:** unas 3.150 líneas; solo `sigad_lock.py` (candado POSIX) y `mail_gmail.py` (Gmail API) dependen de Linux; los extractores no tienen rutas fijas. Dependencias a conservar: pandas, openpyxl, xlrd, python-dateutil, python-dotenv, playwright, requests, y fastapi con uvicorn para el panel. Se descartan google-auth y google-api-python-client.

## 4. Pendientes
- Gastón define la cuenta emisora y los destinatarios.
- serverX sigue entrando a SIGAD con el usuario de Pecas, que se desactiva el 23-10-2026: cambiar al usuario de Gastón (bóveda, prueba aislada y cambio en .env).
- Decisiones abiertas: PIN del panel (sin PIN por defecto) y si la copia a soporte debe venir activada.

## 5. Avance
- **2026-10-23, Hito A completo:** núcleo portable en `/home/x/MontuMS/reportes-sigad-win/` con 20 pruebas automáticas aprobadas (configuración, secretos, candado, correo, estado y contrato de salida). Detalle en la entrada del 23-10-2026 de `LOG_CAMBIOS_2026.md`.
- **Hallazgo:** los avisos de falla y el resumen diario no pueden contener las palabras que usa Cartera SAC para identificar reportes; queda cubierto por una prueba automática.
- **Siguiente, Hito B:** runners con reintento rápido, un solo login por horario, y panel local.
- **2026-10-23, versión 0.1.0 (mínima):** ParaFM y Operaciones, panel y asistente de Windows listos para la primera prueba en la VM. 50 pruebas aprobadas en Linux; la parte Windows se verifica en la VM. Detalle en el LOG.
- **2026-10-23 (noche), versión 0.1.0 verificada en Windows 11:** instalador, asistente, panel, tareas, correo real y desinstalación limpia probados en la VM. Falta Tracking para poder reemplazar a serverX. Detalle en el LOG.
- **2026-10-23 (noche), versión 0.2.0:** reporte Tracking portado (extraído de producción por AST, funciones idénticas), validado con datos reales contra la salida de producción, con un solo login por horario. Falta verificarlo en Windows (`tracking-ejemplo`), el ajuste de Cartera SAC, el resumen diario y la guía. Detalle en el LOG.
