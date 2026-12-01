"""
Scraper ONE (ecomm.one-line.com). Adaptado de prueba_one_extractor.py.

Correccion 2026-08-18 (antes se creia que ONE no aceptaba numero de
contenedor): la URL nueva (one-ecom/manage-shipment/cargo-tracking) no
tiene forma obvia de cambiar el modo de busqueda, pero la URL LEGACY
https://ecomm.one-line.com/ecom/CUP_HOM_3301.do carga la misma app con
un dropdown junto al campo de busqueda ("BL No. or Booking No." con
flecha) que SI tiene una opcion "Container No." -- probada con
ONEU9090022 y funciono (Total 1 result). Las opciones reales del
dropdown son: "BL No. or Booking No.", "Container No.",
"Purchase Order No.", "All".

Se detecta automaticamente si el identificador tiene forma de numero de
contenedor ISO 6346 (4 letras + 7 digitos) y en ese caso se selecciona
la opcion "Container No." del dropdown antes de buscar; si no, se deja
el modo default ("BL No. or Booking No."). Confirmado que la parte
"(H)..." pegada al campo "Conocimiento de Embarque" es un House BL
separado -- probado con ambos fragmentos del BL real
"EYNB6BF9545300(H)NGXSE26070953" (antes y despues de "(H)") y ninguno
dio resultado ("No Data Found" / "Total 0 results" los dos); el sitio
mismo advierte "Our system does not accept House BL number assigned by
NVOCC or Freight Forwarder", asi que puede que ninguno de los dos
fragmentos sea el Master BL real -- de confirmarse un container real
alcanza, no fue necesario seguir insistiendo con el BL para el caso de
prueba.

Extraccion de nave/eta: tabla "Sailing Information" (divs con clases
SailingTable_vessel-td / SailingTable_arrival-time-td, no es un <table>
nativo pero es una fila estructurada, no texto libre). La celda de nave
trae "NOMBRE NAVE VOYAGE (CODIGO)" pegado, ej. "MSC CANDIDA FA625A
(KDDT)" -- se separa con regex el nombre de nave del voyage/codigo.
"""
import re
from playwright.sync_api import sync_playwright

URL = "https://ecomm.one-line.com/ecom/CUP_HOM_3301.do"
TIMEOUT_MS = 30000

RE_CONTENEDOR = re.compile(r"^[A-Z]{4}\d{7}$")
RE_NAVE_VOYAGE = re.compile(r"^(.*?)\s+[A-Z0-9]+\s*\([A-Z0-9]+\)\s*$")


def _separar_nave(texto):
    texto = texto.strip()
    m = RE_NAVE_VOYAGE.match(texto)
    return m.group(1).strip() if m else texto


def _extraer_nave_eta(page):
    nave_el = page.query_selector('[class*="SailingTable_vessel-td"] a span')
    nave = _separar_nave(nave_el.inner_text()) if nave_el else None

    eta_el = page.query_selector('[class*="SailingTable_arrival-time-td"]')
    eta = None
    if eta_el:
        spans = eta_el.query_selector_all("span")
        partes = [s.inner_text().strip() for s in spans if s.inner_text().strip()]
        if partes:
            eta = " ".join(partes[:2])

    return nave, eta


def buscar(identificador: str) -> dict:
    resultado = {"encontrado": False, "nave": None, "eta": None, "raw_text": "", "error": None}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            page.goto(URL, wait_until="domcontentloaded", timeout=TIMEOUT_MS)
            page.wait_for_timeout(4000)

            try:
                page.get_by_role("button", name="Accept All").first.click(timeout=3000)
                page.wait_for_timeout(500)
            except Exception:
                pass

            try:
                page.get_by_role("button", name="Skip").first.click(timeout=3000)
                page.wait_for_timeout(500)
            except Exception:
                pass

            if RE_CONTENEDOR.match(identificador.upper()):
                page.click("text=BL No. or Booking No.", timeout=5000)
                page.wait_for_timeout(500)
                page.click("text=Container No.", timeout=3000)
                page.wait_for_timeout(500)

            campo = page.locator("[data-testid='tnt-search-multiple-input']").first
            campo.fill(identificador)
            page.wait_for_timeout(500)
            page.click("#cargo-tracking-search-btn", timeout=5000)
            page.wait_for_timeout(6000)

            texto = page.inner_text("body")
            resultado["raw_text"] = texto

            if "no data found" in texto.lower() or "total 0 results" in texto.lower():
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
    print(json.dumps(buscar("ONEU9090022"), indent=2, ensure_ascii=False))
