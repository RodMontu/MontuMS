"""Clasificacion directa via API OpenAI de llama-server (Carlitos3.6, Mac Studio),
sin bucle agentico de Claude Code. Migrado desde Ollama el 2026-11-15
(ver docs/LLM_LOCALES_COMO_ACCEDER.md).

Causa raiz del colgado de 9+ horas: invocar el modelo local a traves del bucle
agentico de Claude Code (--model aurora sobre ANTHROPIC_BASE_URL->Ollama) no tiene
timeout. Este modulo evita ese camino: llama directo a POST /v1/chat/completions
con requests.post(..., timeout=timeout), sin tool-calling y sin bucle agentico.
La lectura de archivos y la escritura al catalogo las hace siempre el orquestador
(Bash/Read + mcp_tools.registrar_cambio), nunca el modelo.
"""

import json
import re
import time

import requests

LLM_URL = "http://192.168.1.102:11504/v1/chat/completions"  # Carlitos3.6 (llama-server)
MODELO = "carlitos3-6"

SYSTEM_PROMPT = """Eres un clasificador de documentacion tecnica para MontuMS.
Reglas:
- Nunca inventes datos que no esten en el texto recibido.
- Responde EXCLUSIVAMENTE con un JSON valido, sin texto extra, sin markdown:
  {"resumen": "resumen breve en espanol de 1-2 lineas", "tags": ["tag1", "tag2"]}
- Los tags deben ser palabras o frases cortas relevantes al contenido
  (nombres de servicios, IPs, proyectos, tecnologias mencionadas).
- No agregues explicaciones ni comentarios fuera del JSON.

REGLA CRITICA PARA TABLAS Y LISTAS:
Si el contenido es una tabla (filas con |), lista bullets, o enumeracion con multiples items:
el resumen DEBE describir en 1-2 frases de que trata la tabla y que compara o enumera.
Ejemplo: "Tabla con 5 alias SSH (sshi3, sshx, sshto) y sus destinos correspondientes".
NUNCA copies las filas, ni |---|, ni contenido crudo. El resumen es SINTESIS en prosa."""


def _extraer_json(texto: str) -> dict:
    """Extrae el primer objeto JSON valido de un texto que puede traer
    ```json ... ``` o texto alrededor."""
    match = re.search(r"\{.*\}", texto, re.DOTALL)
    if not match:
        raise ValueError("no se encontro un objeto JSON en la respuesta")
    return json.loads(match.group(0))


def clasificar_seccion(texto: str, timeout: int = 120) -> dict:
    """Pide a llama-server (API OpenAI, sin tool-calling) un resumen + tags
    en JSON estricto para una seccion de texto.

    Devuelve {"resumen": str, "tags": [str, ...]} o {"error": str} -- nunca
    lanza una excepcion sin capturar.
    """
    payload = {
        "model": MODELO,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": texto},
        ],
        "stream": False,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
    }

    inicio = time.monotonic()
    try:
        resp = requests.post(LLM_URL, json=payload, timeout=timeout)
        duracion = time.monotonic() - inicio
        print(f"[clasificar_seccion] llamada real: {duracion:.2f}s (timeout={timeout}s)")
        resp.raise_for_status()
    except requests.exceptions.Timeout:
        duracion = time.monotonic() - inicio
        print(f"[clasificar_seccion] TIMEOUT tras {duracion:.2f}s")
        return {"error": f"timeout tras {timeout}s esperando a llama-server"}
    except requests.exceptions.ConnectionError as e:
        return {"error": f"error de conexion con llama-server (Carlitos3.6 cargado?): {e}"}
    except requests.exceptions.RequestException as e:
        return {"error": f"error HTTP llamando a llama-server: {e}"}

    try:
        cuerpo = resp.json()
        contenido = cuerpo["choices"][0]["message"]["content"]
    except (ValueError, KeyError) as e:
        return {"error": f"respuesta de llama-server con formato inesperado: {e}"}

    try:
        resultado = _extraer_json(contenido)
    except (ValueError, json.JSONDecodeError) as e:
        return {"error": f"JSON invalido en la respuesta del modelo: {e}"}

    if "resumen" not in resultado or "tags" not in resultado:
        return {"error": f"JSON valido pero le faltan claves resumen/tags: {resultado}"}

    return resultado


if __name__ == "__main__":
    texto_prueba = (
        "OptiFierro es el cliente Torres Ocaranza, corre en un servidor Windows 11 "
        "en 192.168.1.65 con Docker en C:/Users/OptiFierro/Desktop/optifierro/. "
        "El acceso SSH usa la key ~/.ssh/id_optifierro."
    )
    print(clasificar_seccion(texto_prueba))
