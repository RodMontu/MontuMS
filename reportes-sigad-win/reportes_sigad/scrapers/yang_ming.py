"""
Scraper Yang Ming (yangming.com/en). Selectores encontrados via recon
manual: dialogo de "Fraud Prevention" se cierra con Escape, luego banner
de cookies con boton "Agree". Campo de busqueda por placeholder, acepta
contenedor/BL/booking segun el mismo input.

Extraccion de nave/eta (verificada 2026-08-18 con YMMU1089860): el
resultado es una tabla real (<table aria-label="Container Status
Information">) con columnas Date/Time | Event | At Facility |
To Facility | Mode. El ETA viene embebido como texto dentro de la celda
"To Facility" ("ETA at SAN ANTONIO: 2026/08/27 13:00") y la nave viene
en la celda "Mode" como link ("KOTA PURI" + salto de linea + voyage
entre parentesis). Se toma la primera fila (mas reciente) que tenga
texto "ETA at" en su celda de destino.
"""
import re
from playwright.sync_api import sync_playwright

URL = "https://www.yangming.com/en"
TIMEOUT_MS = 30000


def _extraer_nave_eta(page):
    filas = page.query_selector_all("table[aria-label='Container Status Information'] tbody tr")
    for fila in filas:
        celdas = fila.query_selector_all("td")
        if len(celdas) < 5:
            continue
        destino_texto = celdas[3].inner_text()
        m = re.search(r"ETA at .*?:\s*(.+)", destino_texto)
        if not m:
            continue
        eta = m.group(1).strip()
        nave_texto = celdas[4].inner_text().strip()
        nave = nave_texto.splitlines()[0].strip() if nave_texto else None
        return nave, eta
    return None, None


def buscar(identificador: str) -> dict:
    resultado = {"encontrado": False, "nave": None, "eta": None, "raw_text": "", "error": None}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            page.goto(URL, wait_until="networkidle", timeout=TIMEOUT_MS)
            page.wait_for_timeout(2000)

            page.keyboard.press("Escape")
            page.wait_for_timeout(500)
            try:
                page.get_by_role("button", name="Agree").click(timeout=2000)
            except Exception:
                pass
            page.wait_for_timeout(500)

            campo = page.get_by_placeholder("Input max 12 items, space or comma separated.")
            campo.fill(identificador)
            page.wait_for_timeout(500)
            page.get_by_role("button", name="Search").click(timeout=5000)
            page.wait_for_timeout(5000)

            texto = page.inner_text("body")
            resultado["raw_text"] = texto

            if "can't identify" in texto.lower() or "sorry" in texto.lower():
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
    print(json.dumps(buscar("TEST1234567"), indent=2, ensure_ascii=False))
