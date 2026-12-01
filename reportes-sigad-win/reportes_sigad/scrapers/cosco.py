"""
Scraper COSCO (elines.coscoshipping.com/ebusiness/cargoTracking).
Selectores encontrados via recon manual (no estaban documentados):
el formulario real vive en un IFRAME (scct/public/ct/base), no en la
pagina principal. Dropdown Ant Design (elegir "Container No.") + input
de texto + boton Search. Acepta numero de contenedor directamente.
"""
import re
from playwright.sync_api import sync_playwright

URL = "https://elines.coscoshipping.com/ebusiness/cargoTracking"
TIMEOUT_MS = 30000
RE_FECHA_ETA = re.compile(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\s*\n\s*(Last Pod Ata|Last Pod Eta)")


def buscar(identificador: str) -> dict:
    resultado = {"encontrado": False, "nave": None, "eta": None, "raw_text": "", "error": None}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            page.goto(URL, wait_until="networkidle", timeout=TIMEOUT_MS)
            page.wait_for_timeout(2000)

            try:
                page.get_by_role("button", name="Allow All").click(timeout=3000)
            except Exception:
                pass
            page.wait_for_timeout(4000)

            frame = page.frame(url=lambda u: "scct/public/ct/base" in u)
            if frame is None:
                resultado["error"] = "no se encontro el iframe de tracking"
                browser.close()
                return resultado

            frame.click(".ant-select-selection-item", timeout=5000)
            frame.wait_for_timeout(500)
            frame.get_by_text("Container No.", exact=True).click(timeout=3000)
            frame.wait_for_timeout(500)

            frame.fill("input.ant-input", identificador)
            frame.wait_for_timeout(500)
            frame.click("button:has-text('Search')", timeout=5000)
            frame.wait_for_timeout(6000)

            texto = frame.inner_text("body")
            resultado["raw_text"] = texto
            resultado["encontrado"] = identificador.upper() in texto.upper()

            # COSCO no muestra nombre de nave en esta vista resumen (solo
            # eventos de terminal/entrega); si aparece Last Pod Ata/Eta lo
            # tomamos como referencia de eta, pero puede ser fecha real ya
            # pasada (Ata = Actual, no estimada).
            m = RE_FECHA_ETA.search(texto)
            if m:
                resultado["eta"] = m.group(1)

            browser.close()
    except Exception as e:
        resultado["error"] = str(e)

    return resultado


if __name__ == "__main__":
    import json
    print(json.dumps(buscar("CCLU7953541"), indent=2, ensure_ascii=False))
