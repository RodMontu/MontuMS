"""
Scraper Evergreen / ShipmentLink (ct.shipmentlink.com). Selectores
encontrados via recon manual: banner de cookies con boton id
btn_cookie_accept_all, radio "Container No." (#s_cntr), input #NO,
boton Submit (hay 2 en el DOM, mismo value -- filtrar por visible).

Extraccion de nave/eta (verificada 2026-08-18 con EGSU1495148): el
resultado son dos tablas (class "ec-table"), no texto plano. La primera
tiene un th "Vessel Voyage on B/L" con nave+voyage pegados en el td
siguiente. La segunda ("Container(s) information on B/L and Current
Status") repite nave+voyage en la columna "Vessel Voyage" de la fila del
contenedor, junto con la columna "Date" (fecha del ultimo movimiento) y
"Container Moves" (ej. "Discharged (FCL)"). A diferencia de PIL, este
sitio NO marca si la fecha es estimada o real -- se toma tal cual la
entrega el sitio (puede ser un evento ya ocurrido, no una ETA futura).
"""
import re
from playwright.sync_api import sync_playwright

URL = "https://ct.shipmentlink.com/servlet/TDB1_CargoTracking.do"
TIMEOUT_MS = 30000

RE_NAVE_VOYAGE = re.compile(r"^(.*?)\s+([A-Z0-9]+-[A-Z0-9]+)$")


def _separar_nave_voyage(texto):
    texto = texto.strip()
    m = RE_NAVE_VOYAGE.match(texto)
    return m.group(1).strip() if m else texto


def _extraer_nave_eta(page, identificador):
    tablas = page.query_selector_all("table.ec-table")
    for tabla in tablas:
        encabezados = tabla.query_selector_all("th")
        textos_encabezado = [th.inner_text().strip() for th in encabezados]
        if "Container No." not in textos_encabezado:
            continue
        filas = tabla.query_selector_all("tr")
        for fila in filas:
            celdas = fila.query_selector_all("td")
            if len(celdas) < 6:
                continue
            contenedor = celdas[0].inner_text().strip()
            if contenedor.upper() != identificador.upper():
                continue
            fecha = celdas[2].inner_text().strip()
            nave_voyage = celdas[5].inner_text().strip()
            return _separar_nave_voyage(nave_voyage), fecha
    return None, None


def buscar(identificador: str) -> dict:
    resultado = {"encontrado": False, "nave": None, "eta": None, "raw_text": "", "error": None}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            page.goto(URL, wait_until="networkidle", timeout=TIMEOUT_MS)
            page.wait_for_timeout(2000)

            try:
                page.click("#btn_cookie_accept_all", timeout=3000)
            except Exception:
                pass
            page.wait_for_timeout(500)

            page.check("#s_cntr", timeout=5000)
            page.fill("#NO", identificador)
            page.wait_for_timeout(300)
            page.locator("input[type=button][value=Submit]:visible").first.click(timeout=5000)
            page.wait_for_timeout(4000)

            texto = page.inner_text("body")
            resultado["raw_text"] = texto

            if "no information on" in texto.lower():
                resultado["encontrado"] = False
            else:
                resultado["encontrado"] = identificador.upper() in texto.upper()

            if resultado["encontrado"]:
                nave, eta = _extraer_nave_eta(page, identificador)
                resultado["nave"] = nave
                resultado["eta"] = eta

            browser.close()
    except Exception as e:
        resultado["error"] = str(e)

    return resultado


if __name__ == "__main__":
    import json
    print(json.dumps(buscar("TEST1234567"), indent=2, ensure_ascii=False))
