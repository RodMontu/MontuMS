"""Panel local de estado y configuracion. Solo escucha en 127.0.0.1 y exige un token de sesion."""
import io
import json
import platform
import secrets as _secrets
import subprocess
import sys
import zipfile
from datetime import datetime, timedelta

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response

from . import __version__, estado, mailer, paths, semaforo, tareas
from . import config as cfgmod
from . import secretos
from .runner import IMPLEMENTADOS

NOMBRES = cfgmod.NOMBRES_REPORTE


def crear_app(token=None):
    token = token or _secrets.token_urlsafe(24)
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    def _host_ok(request):
        host = (request.headers.get("host") or "").split(":")[0]
        if host not in ("127.0.0.1", "localhost"):
            raise HTTPException(status_code=403, detail="Acceso no permitido")

    def auth(request: Request, x_token: str = Header(default="")):
        _host_ok(request)
        if x_token != token:
            raise HTTPException(status_code=401, detail="Sesión no válida. Recargue la página.")

    def error(mensaje, codigo=400):
        return JSONResponse(status_code=codigo, content={"error": mensaje})

    @app.get("/", response_class=HTMLResponse)
    def inicio(request: Request):
        _host_ok(request)
        return HTMLResponse(PAGINA.replace("__TOKEN__", token).replace("__VERSION__", __version__))

    @app.get("/api/estado", dependencies=[Depends(auth)])
    def api_estado():
        cfg = cfgmod.cargar()
        ahora = datetime.now()
        items = []
        for r in IMPLEMENTADOS:
            ev = semaforo.evaluar(cfg, r, ahora, estado.hoy(r), estado.ultimo_ok(r))
            ev.update({"reporte": r, "nombre": NOMBRES[r]})
            items.append(ev)
        prox = semaforo.proxima_ejecucion(cfg, ahora)
        n_tareas = tareas.cantidad()
        glob = semaforo.resumen_global(items)
        if n_tareas is not None and n_tareas == 0:
            for it in items:
                it.update(color="gris", titulo="Ejecución automática desactivada",
                          detalle="Los reportes no se envían solos. Actívela en la pestaña Herramientas cuando corresponda.")
            glob = {"color": "gris", "mensaje": "La ejecución automática está DESACTIVADA: los reportes no se envían solos. Actívela en la pestaña Herramientas cuando quiera comenzar."}
        return {"global": glob, "reportes": items,
                "automatica": {"aplica": n_tareas is not None, "activada": bool(n_tareas)},
                "proxima": prox.strftime("%d-%m-%Y %H:%M") if prox and n_tareas != 0 else ""}

    @app.get("/api/config", dependencies=[Depends(auth)])
    def api_config():
        cfg = cfgmod.cargar()
        return {
            "correo": {"remitente": cfg["correo"]["remitente"], "clave_configurada": secretos.existe("correo_clave_app")},
            "sigad": {"usuario": cfg["sigad"]["usuario"], "clave_configurada": secretos.existe("sigad_clave")},
            "reportes": {r: {"para": cfg["reportes"][r]["para"], "cc": cfg["reportes"][r]["cc"]} for r in IMPLEMENTADOS},
            "avisos": {"para": cfg["avisos_falla"]["para"], "soporte_activo": cfg["avisos_falla"]["soporte_activo"]},
            "resumen": {"activo": cfg["resumen_diario"]["activo"], "para": cfg["resumen_diario"]["para"]},
            "horarios": cfg["horarios"],
            "dias": cfg["dias"],
        }

    @app.post("/api/destinatarios", dependencies=[Depends(auth)])
    async def api_destinatarios(request: Request):
        datos = await request.json()
        try:
            cfg = cfgmod.cargar()
            for r, v in (datos.get("reportes") or {}).items():
                if r in IMPLEMENTADOS:
                    cfg["reportes"][r]["para"] = v.get("para", "")
                    cfg["reportes"][r]["cc"] = v.get("cc", "")
            av = datos.get("avisos") or {}
            if "para" in av:
                cfg["avisos_falla"]["para"] = av["para"]
            if "soporte_activo" in av:
                cfg["avisos_falla"]["soporte_activo"] = bool(av["soporte_activo"])
            rs = datos.get("resumen") or {}
            if "activo" in rs:
                cfg["resumen_diario"]["activo"] = bool(rs["activo"])
            if "para" in rs:
                cfg["resumen_diario"]["para"] = rs["para"]
            cfgmod.guardar(cfg)
            if tareas.cantidad():
                tareas.programar()
        except cfgmod.ConfigError as e:
            return error(str(e))
        return {"ok": True}

    @app.post("/api/cuenta/correo", dependencies=[Depends(auth)])
    async def api_cuenta_correo(request: Request):
        datos = await request.json()
        try:
            cfg = cfgmod.cargar()
            cfg["correo"]["remitente"] = datos.get("remitente", "")
            cfgmod.guardar(cfg)
            if datos.get("clave_app"):
                secretos.guardar("correo_clave_app", datos["clave_app"])
        except (cfgmod.ConfigError, secretos.SecretosError) as e:
            return error(str(e))
        return {"ok": True}

    @app.post("/api/cuenta/sigad", dependencies=[Depends(auth)])
    async def api_cuenta_sigad(request: Request):
        datos = await request.json()
        try:
            cfg = cfgmod.cargar()
            cfg["sigad"]["usuario"] = datos.get("usuario", "")
            cfgmod.guardar(cfg)
            if datos.get("clave"):
                secretos.guardar("sigad_clave", datos["clave"])
        except (cfgmod.ConfigError, secretos.SecretosError) as e:
            return error(str(e))
        return {"ok": True}

    @app.post("/api/probar/correo", dependencies=[Depends(auth)])
    def api_probar_correo():
        ok, msg = mailer.probar_login()
        return {"ok": ok, "mensaje": msg}

    @app.post("/api/probar/enviar", dependencies=[Depends(auth)])
    def api_enviar_prueba():
        try:
            mailer.enviar_prueba()
        except mailer.MailError as e:
            return {"ok": False, "mensaje": e.mensaje_usuario}
        cfg = cfgmod.cargar()
        return {"ok": True, "mensaje": "Correo de prueba enviado a " + cfg["correo"]["remitente"] + ". Revise su bandeja."}

    @app.post("/api/ejecutar", dependencies=[Depends(auth)])
    async def api_ejecutar(request: Request):
        datos = await request.json()
        r = datos.get("reporte")
        if r not in IMPLEMENTADOS and r != "todos":
            return error("Reporte desconocido.")
        for rr in (IMPLEMENTADOS if r == "todos" else (r,)):
            u = estado.ultima(rr)
            if u and u["resultado"] == "en_curso" and datetime.now() - datetime.fromisoformat(u["inicio"]) < timedelta(minutes=90):
                return error("Ya hay una ejecución en curso de " + NOMBRES[rr] + ". Espere a que termine.", 409)
        kw = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "close_fds": True}
        if sys.platform == "win32":
            kw["creationflags"] = 0x00000008 | 0x08000000
        else:
            kw["start_new_session"] = True
        subprocess.Popen([sys.executable, "-m", "reportes_sigad", "run", r, "--origen", "manual"], **kw)
        return {"ok": True, "mensaje": "Ejecución iniciada. El estado se actualiza en la pestaña Estado."}

    @app.get("/api/automatica", dependencies=[Depends(auth)])
    def api_automatica_estado():
        n = tareas.cantidad()
        return {"aplica": n is not None, "activada": bool(n)}

    @app.post("/api/automatica", dependencies=[Depends(auth)])
    async def api_automatica(request: Request):
        datos = await request.json()
        codigo, mensaje = tareas.programar(quitar=not bool(datos.get("activar")))
        return {"ok": codigo == 0, "mensaje": mensaje, "activada": bool(tareas.cantidad())}

    @app.get("/api/soporte", dependencies=[Depends(auth)])
    def api_soporte():
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(paths.logs_dir().glob("*.log*")):
                z.write(str(f), "logs/" + f.name)
            z.writestr("config.json", json.dumps(cfgmod.cargar(), ensure_ascii=False, indent=2))
            hist = {r: estado.ultimas(r, 30) for r in IMPLEMENTADOS}
            z.writestr("historial.json", json.dumps(hist, ensure_ascii=False, indent=2))
            z.writestr("info.txt", "Versión %s\nPython %s\nSistema %s\nGenerado %s\n(No incluye contraseñas.)\n" % (
                __version__, sys.version.split()[0], platform.platform(), datetime.now().isoformat(timespec="seconds")))
        return Response(content=buf.getvalue(), media_type="application/zip",
                        headers={"Content-Disposition": "attachment; filename=soporte-reportes-sigad.zip"})

    return app


PAGINA = """<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Reportes Automáticos SIGAD</title>
<style>
body{font-family:Segoe UI,system-ui,sans-serif;margin:0;background:#f4f6f8;color:#1c2733}
header{background:#14365d;color:#fff;padding:16px 24px}header h1{margin:0;font-size:20px}header p{margin:4px 0 0;font-size:13px;opacity:.8}
nav{display:flex;gap:4px;padding:12px 24px 0;background:#e6ebf0}nav button{border:0;background:#d5dde6;padding:10px 18px;border-radius:8px 8px 0 0;font-size:15px;cursor:pointer}
nav button.activa{background:#fff;font-weight:600}main{max-width:860px;margin:0 auto;padding:20px 24px 40px}
section{display:none;background:#fff;border-radius:0 8px 8px 8px;padding:20px;box-shadow:0 1px 3px rgba(0,0,0,.08)}section.activa{display:block}
.banner{padding:14px 16px;border-radius:8px;font-size:17px;font-weight:600;margin-bottom:16px}
.verde{background:#dff3e4;color:#17692f}.amarillo{background:#fff3cd;color:#7a5b00}.rojo{background:#f9dcdc;color:#9b1c1c}.gris{background:#e8ecef;color:#46525e}
.tarjeta{display:flex;gap:14px;align-items:flex-start;padding:14px;border-radius:8px;margin-bottom:10px}.tarjeta h3{margin:0 0 4px;font-size:16px}
.tarjeta p{margin:2px 0}.detalle{font-size:13px;opacity:.85}.punto{width:14px;height:14px;border-radius:50%;margin-top:4px;flex:none;background:currentColor}
label{display:block;font-weight:600;margin:14px 0 4px}textarea,input[type=text],input[type=email],input[type=password]{width:100%;box-sizing:border-box;padding:9px;border:1px solid #b8c2cc;border-radius:6px;font-size:14px;font-family:inherit}
textarea{min-height:56px}.ayuda{font-size:13px;color:#52606d;margin:3px 0 0}
button.accion{background:#14365d;color:#fff;border:0;padding:10px 18px;border-radius:6px;font-size:15px;cursor:pointer;margin:14px 8px 0 0}button.sec{background:#e1e7ed;color:#1c2733}
h2{margin-top:0;font-size:18px}h4{margin:22px 0 0;font-size:15px}.msg{margin-top:14px;padding:10px 12px;border-radius:6px;display:none}.msg.ok{display:block;background:#dff3e4;color:#17692f}.msg.err{display:block;background:#f9dcdc;color:#9b1c1c}
details{margin-top:10px;font-size:14px}summary{cursor:pointer;color:#14365d;font-weight:600}ol{margin:8px 0 0 18px;padding:0}
</style></head><body>
<header><h1>Reportes Automáticos SIGAD</h1><p>Montuschi Consultores SpA · versión __VERSION__</p></header>
<nav id="tabs"><button data-t="estado" class="activa">Estado</button><button data-t="dest">Destinatarios</button><button data-t="cuentas">Cuentas</button><button data-t="herr">Herramientas</button></nav>
<main>
<section id="estado" class="activa"><div id="banner" class="banner gris">Cargando…</div><div id="tarjetas"></div><p id="proxima" class="ayuda"></p></section>
<section id="dest"><h2>¿A quién se envía cada reporte?</h2>
<p class="ayuda">Escriba una o varias direcciones separadas por coma o en líneas distintas. Los cambios rigen desde el siguiente envío.</p>
<h4>Reporte ParaFM</h4><label>Para</label><textarea id="parafm-para"></textarea><label>Con copia (opcional)</label><textarea id="parafm-cc"></textarea>
<h4>Reporte Operaciones x Estado</h4><label>Para</label><textarea id="operaciones-para"></textarea><label>Con copia (opcional)</label><textarea id="operaciones-cc"></textarea>
<h4>Reporte Tracking ETA</h4><label>Para</label><textarea id="tracking-para"></textarea><label>Con copia (opcional)</label><textarea id="tracking-cc"></textarea>
<h4>Avisos cuando un reporte falla</h4><label>Para</label><textarea id="avisos-para"></textarea>
<label style="font-weight:400"><input type="checkbox" id="soporte"> Enviar también los avisos de falla a Montuschi Consultores (soporte técnico)</label>
<h4>Resumen diario (opcional)</h4>
<label style="font-weight:400"><input type="checkbox" id="resumen-activo"> Enviar un resumen diario a las 18:30 con lo que se envió ese día</label>
<label>Para (si lo deja vacío, se usa la dirección de avisos)</label><textarea id="resumen-para"></textarea>
<button class="accion" id="guardar-dest">Guardar destinatarios</button><div id="msg-dest" class="msg"></div></section>
<section id="cuentas"><h2>Correo desde el cual se envían los reportes</h2>
<label>Dirección de correo</label><input type="email" id="c-remitente" placeholder="reportes@suempresa.cl">
<label>Contraseña de aplicación de Google</label><input type="password" id="c-clave" autocomplete="new-password"><p class="ayuda" id="c-estado"></p>
<details><summary>¿Cómo obtengo la contraseña de aplicación?</summary><ol>
<li>Ingrese a <b>myaccount.google.com</b> con la cuenta que enviará los correos.</li>
<li>En <b>Seguridad</b>, active la <b>Verificación en 2 pasos</b>. Si dice que está inhabilitada, el administrador de Google Workspace debe entrar a <b>admin.google.com</b>, Seguridad, Autenticación, <b>Verificación en 2 pasos</b>; marcar <b>«Permitir a los usuarios activar la verificación en dos pasos»</b> y dejar <b>«Implementación obligatoria»</b> en <b>«Desactivado»</b> (si se elige «Activado», Google lo rechaza hasta que el administrador la tenga activa en su propia cuenta). Luego guardar y esperar unos minutos.</li>
<li>Abra <b>myaccount.google.com/apppasswords</b>, escriba un nombre (por ejemplo «Reportes SIGAD») y pulse <b>Crear</b>.</li>
<li>Google muestra una clave de 16 letras. Cópiela y péguela arriba (con o sin espacios).</li></ol>
<p class="ayuda">Esta clave se guarda solo en este computador, protegida por Windows, y no se envía a nadie más.</p></details>
<button class="accion" id="guardar-correo">Guardar</button><button class="accion sec" id="probar-correo">Probar conexión</button><div id="msg-correo" class="msg"></div>
<h2 style="margin-top:34px">Acceso a SIGAD</h2>
<label>Usuario de SIGAD</label><input type="text" id="s-usuario"><label>Clave de SIGAD</label><input type="password" id="s-clave" autocomplete="new-password"><p class="ayuda" id="s-estado"></p>
<button class="accion" id="guardar-sigad">Guardar</button><div id="msg-sigad" class="msg"></div></section>
<section id="herr"><h2>Herramientas</h2>
<p>Enviar un correo de prueba a la dirección emisora para confirmar que todo funciona.</p><button class="accion" id="enviar-prueba">Enviar correo de prueba</button>
<h4>Ejecutar un reporte ahora</h4><p class="ayuda">Si usted está dentro de SIGAD con este mismo usuario, SIGAD cerrará su sesión mientras el sistema descarga el reporte.</p>
<button class="accion sec" data-ej="parafm">Ejecutar ParaFM</button><button class="accion sec" data-ej="operaciones">Ejecutar Operaciones x Estado</button><button class="accion sec" data-ej="tracking">Ejecutar Tracking ETA</button>
<h4>Ejecución automática</h4><p class="ayuda">Mientras esté desactivada, los reportes no se envían solos (solo con «Ejecutar ahora»). Actívela cuando Montuschi Consultores le confirme el traspaso desde el sistema anterior.</p><p id="auto-estado"></p><button class="accion" id="auto-activar">Activar ejecución automática</button><button class="accion sec" id="auto-desactivar">Desactivar</button><div id="msg-auto" class="msg"></div>
<h4>Soporte</h4><p class="ayuda">Descarga un archivo con los registros y la configuración (sin contraseñas) para enviarlo a soporte técnico.</p>
<button class="accion sec" id="soporte-zip">Descargar información para soporte</button><div id="msg-herr" class="msg"></div></section>
</main>
<script>
const TOKEN = "__TOKEN__";
async function api(ruta, metodo, cuerpo) {
  const r = await fetch(ruta, {method: metodo || "GET", headers: {"X-Token": TOKEN, "Content-Type": "application/json"}, body: cuerpo ? JSON.stringify(cuerpo) : undefined});
  let datos = {};
  try { datos = await r.json(); } catch (e) {}
  if (!r.ok) throw new Error(datos.error || datos.detail || ("Error " + r.status));
  return datos;
}
const $ = (id) => document.getElementById(id);
function aviso(id, texto, ok) { const el = $(id); el.textContent = texto; el.className = "msg " + (ok ? "ok" : "err"); }
function lista(a) { return (a || []).join(", "); }
document.querySelectorAll("#tabs button").forEach((b) => b.addEventListener("click", () => {
  document.querySelectorAll("#tabs button").forEach((x) => x.classList.remove("activa"));
  document.querySelectorAll("section").forEach((x) => x.classList.remove("activa"));
  b.classList.add("activa"); $(b.dataset.t).classList.add("activa");
}));
async function cargarEstado() {
  try {
    const d = await api("/api/estado");
    $("banner").className = "banner " + d.global.color; $("banner").textContent = d.global.mensaje;
    $("tarjetas").innerHTML = d.reportes.map((r) => `<div class="tarjeta ${r.color}"><div class="punto"></div><div><h3>${r.nombre}</h3><p>${r.titulo}</p><p class="detalle">${r.detalle || ""}</p></div></div>`).join("");
    $("proxima").textContent = d.proxima ? "Próxima ejecución programada: " + d.proxima : "";
  } catch (e) { $("banner").className = "banner rojo"; $("banner").textContent = e.message; }
}
async function cargarConfig() {
  const c = await api("/api/config");
  for (const r of ["parafm", "tracking", "operaciones"]) { $(r + "-para").value = lista(c.reportes[r].para); $(r + "-cc").value = lista(c.reportes[r].cc); }
  $("avisos-para").value = lista(c.avisos.para); $("soporte").checked = c.avisos.soporte_activo;
  $("resumen-activo").checked = c.resumen.activo; $("resumen-para").value = lista(c.resumen.para);
  $("c-remitente").value = c.correo.remitente; $("c-estado").textContent = c.correo.clave_configurada ? "Ya hay una contraseña guardada. Déjela en blanco para no cambiarla." : "Aún no hay contraseña guardada.";
  $("s-usuario").value = c.sigad.usuario; $("s-estado").textContent = c.sigad.clave_configurada ? "Ya hay una clave guardada. Déjela en blanco para no cambiarla." : "Aún no hay clave guardada.";
}
$("guardar-dest").addEventListener("click", async () => {
  try {
    await api("/api/destinatarios", "POST", {reportes: {parafm: {para: $("parafm-para").value, cc: $("parafm-cc").value}, operaciones: {para: $("operaciones-para").value, cc: $("operaciones-cc").value}, tracking: {para: $("tracking-para").value, cc: $("tracking-cc").value}}, avisos: {para: $("avisos-para").value, soporte_activo: $("soporte").checked}, resumen: {activo: $("resumen-activo").checked, para: $("resumen-para").value}});
    aviso("msg-dest", "Destinatarios guardados.", true); cargarConfig();
  } catch (e) { aviso("msg-dest", e.message, false); }
});
$("guardar-correo").addEventListener("click", async () => {
  try { await api("/api/cuenta/correo", "POST", {remitente: $("c-remitente").value, clave_app: $("c-clave").value}); $("c-clave").value = ""; aviso("msg-correo", "Correo guardado.", true); cargarConfig(); } catch (e) { aviso("msg-correo", e.message, false); }
});
$("probar-correo").addEventListener("click", async () => {
  aviso("msg-correo", "Probando…", true);
  try { const r = await api("/api/probar/correo", "POST"); aviso("msg-correo", r.mensaje, r.ok); } catch (e) { aviso("msg-correo", e.message, false); }
});
$("guardar-sigad").addEventListener("click", async () => {
  try { await api("/api/cuenta/sigad", "POST", {usuario: $("s-usuario").value, clave: $("s-clave").value}); $("s-clave").value = ""; aviso("msg-sigad", "Acceso a SIGAD guardado.", true); cargarConfig(); } catch (e) { aviso("msg-sigad", e.message, false); }
});
$("enviar-prueba").addEventListener("click", async () => {
  aviso("msg-herr", "Enviando…", true);
  try { const r = await api("/api/probar/enviar", "POST"); aviso("msg-herr", r.mensaje, r.ok); } catch (e) { aviso("msg-herr", e.message, false); }
});
document.querySelectorAll("[data-ej]").forEach((b) => b.addEventListener("click", async () => {
  if (!confirm("¿Ejecutar ahora? Si usted está dentro de SIGAD con este usuario, SIGAD cerrará su sesión.")) return;
  try { const r = await api("/api/ejecutar", "POST", {reporte: b.dataset.ej}); aviso("msg-herr", r.mensaje, true); } catch (e) { aviso("msg-herr", e.message, false); }
}));
$("soporte-zip").addEventListener("click", async () => {
  const r = await fetch("/api/soporte", {headers: {"X-Token": TOKEN}});
  const blob = await r.blob(); const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "soporte-reportes-sigad.zip"; a.click();
});
async function cargarAutomatica() {
  try {
    const a = await api("/api/automatica");
    $("auto-estado").textContent = !a.aplica ? "La programación automática solo está disponible en Windows." : (a.activada ? "ACTIVADA: los reportes se ejecutan solos en los horarios programados." : "DESACTIVADA: los reportes no se envían solos.");
    $("auto-activar").disabled = !a.aplica || a.activada;
    $("auto-desactivar").disabled = !a.aplica || !a.activada;
  } catch (e) { $("auto-estado").textContent = e.message; }
}
$("auto-activar").addEventListener("click", async () => {
  if (!confirm("¿Activar la ejecución automática? Hágalo solo cuando Montuschi Consultores le confirme que el sistema anterior ya fue pausado: SIGAD permite una sola sesión por usuario y los dos sistemas se estorbarían.")) return;
  try { const r = await api("/api/automatica", "POST", {activar: true}); aviso("msg-auto", r.mensaje, r.ok); } catch (e) { aviso("msg-auto", e.message, false); }
  cargarAutomatica(); cargarEstado();
});
$("auto-desactivar").addEventListener("click", async () => {
  try { const r = await api("/api/automatica", "POST", {activar: false}); aviso("msg-auto", r.mensaje, r.ok); } catch (e) { aviso("msg-auto", e.message, false); }
  cargarAutomatica(); cargarEstado();
});
cargarEstado(); cargarConfig(); cargarAutomatica(); setInterval(cargarEstado, 15000);
</script></body></html>"""
