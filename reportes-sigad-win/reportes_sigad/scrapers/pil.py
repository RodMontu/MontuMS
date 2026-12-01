"""
Scraper PIL (pilship.com). El formulario del homepage (id soContainNoHome)
detectado en el recon original YA NO EXISTE -- el sitio se rediseno entre
el recon (2026-08-12) y esta implementacion (2026-08-17): el widget de
busqueda desaparecio del homepage. El formulario real ahora vive en
/digital-solutions/?tab=customer&id=track-trace&label=containerTandT,
seccion "Track and Trace" -> tab "Container T&T" -> input "Enter
Reference Number" (id refNo) con el modulo ya fijo en "Container Number".
Requiere cerrar banner de cookies (Cybot) primero.

Extraccion de nave/eta (verificada 2026-08-18 con PCIU8672824): el
resultado NO es texto plano "Vessel: X", es una tabla de eventos
(div.mypil-table table.table) con columnas Vessel | Voyage | Event Date |
Event Name | Event Place. El nombre de nave solo aparece en la fila
donde cambia (celdas vacias en las filas siguientes del mismo tramo), y
las fechas estimadas (vs. reales) vienen marcadas con un "*" al inicio
("* 13-Aug-2026 10:00:00"). Tomamos la nave/voyage vigente en el momento
de la primera fila marcada con "*" (evento futuro estimado = ETA util).
Si ninguna fila tiene "*", no hay ETA estimado -- devolvemos None en vez
de inventar un valor con la ultima fila real.
"""
from playwright.sync_api import sync_playwright

URL = "https://www.pilship.com/digital-solutions/?tab=customer&id=track-trace&label=containerTandT"
TIMEOUT_MS = 30000


def _extraer_nave_eta(page):
    filas = page.query_selector_all("div.mypil-table table.table tbody tr")
    nave_vigente = None
    nave_eta = None
    eta = None
    for fila in filas:
        celdas = fila.query_selector_all("td")
        if len(celdas) < 5:
            continue
        vessel = celdas[0].inner_text().strip()
        event_date = celdas[2].inner_text().strip()
        if vessel:
            nave_vigente = vessel
        if event_date.startswith("*") and eta is None:
            eta = event_date.lstrip("*").strip()
            nave_eta = nave_vigente
    return nave_eta, eta


def buscar(identificador: str) -> dict:
    resultado = {"encontrado": False, "nave": None, "eta": None, "raw_text": "", "error": None}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            page.goto(URL, wait_until="networkidle", timeout=TIMEOUT_MS)
            page.wait_for_timeout(3000)

            try:
                page.click("#CybotCookiebotDialogBodyButtonDecline", timeout=3000)
                page.wait_for_timeout(500)
            except Exception:
                pass

            page.fill("#refNo", identificador)
            page.wait_for_timeout(500)
            page.click("button:has-text('Search')", timeout=5000)
            page.wait_for_timeout(5000)

            texto = page.inner_text("body")
            resultado["raw_text"] = texto

            if "no data found" in texto.lower():
                resultado["encontrado"] = False
            else:
                resultado["encontrado"] = identificador.upper() in texto.upper()

            if resultado["encontrado"]:
                nave, eta = _extraer_nave_eta(page)
                resultado["nave"] = nave
                resultado["eta"] = eta

            browser.close()
    except Exception as e:
        resultado["error"] = str(e)

    return resultado


if __name__ == "__main__":
    import json
    print(json.dumps(buscar("PILU1234567"), indent=2, ensure_ascii=False))
