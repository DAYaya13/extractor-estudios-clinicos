"""
Lectura de cuestionarios escaneados con modelo de visión.

A diferencia del informe del equipo (que trae texto digital y se lee con
una librería de PDF), los cuestionarios en papel son fotografías: hay que
MIRARLAS para saber qué marcó el paciente. Eso lo hace un modelo de visión.

REQUISITOS
    pip install anthropic pdf2image
    sudo apt install poppler-utils        (en Windows: instalar poppler)
    Variable de entorno ANTHROPIC_API_KEY con tu llave.

USO
    python leer_cuestionario.py escaneo.pdf 5      (5 = número de página)
"""

import os
import sys
import json
import base64
from io import BytesIO

from pdf2image import convert_from_path
import anthropic


# ---------------------------------------------------------------------------
# INSTRUCCIÓN AL MODELO
# La clave está en dos cosas: describirle el instrumento con precisión, y
# obligarlo a declarar cuándo NO está seguro. Un lector que nunca duda es
# peligroso: siempre entrega una respuesta, aunque esté mal.
# ---------------------------------------------------------------------------

INSTRUCCION = """Eres un asistente que transcribe cuestionarios clínicos escaneados.

En la imagen hay un cuestionario de Epworth: 8 reactivos, cada uno con
cuatro opciones posibles (0, 1, 2, 3). El paciente marcó una opción por
renglón, a mano.

Devuelve ÚNICAMENTE un objeto JSON con esta forma exacta, sin texto
adicional y sin marcas de código:

{
  "instrumento": "Epworth",
  "reactivos": [
    {"numero": 1, "valor": 2, "confianza": "alta", "nota": ""},
    ...
  ]
}

Reglas que debes seguir sin excepción:
- "valor" debe ser 0, 1, 2, 3, o null si no puedes determinarlo.
- "confianza" debe ser "alta", "media" o "baja".
- Usa "baja" siempre que haya dos marcas, una marca corrida entre dos
  opciones, un tachón, o el renglón esté en blanco. Explica por qué en "nota".
- NUNCA adivines. Si dudas, es preferible null con confianza "baja".
- No calcules el total: eso lo hace el sistema."""


def imagen_de_pagina(ruta_pdf, pagina):
    """Convierte una página del PDF en imagen y la codifica para enviarla."""
    paginas = convert_from_path(ruta_pdf, dpi=200,
                                first_page=pagina, last_page=pagina)
    buffer = BytesIO()
    paginas[0].save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode()


def leer(ruta_pdf, pagina):
    cliente = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    respuesta = cliente.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1500,
        messages=[{
            "role": "user",
            "content": [
                {"type": "image",
                 "source": {"type": "base64", "media_type": "image/png",
                            "data": imagen_de_pagina(ruta_pdf, pagina)}},
                {"type": "text", "text": INSTRUCCION},
            ],
        }],
    )

    texto = "".join(b.text for b in respuesta.content if b.type == "text")
    texto = texto.replace("```json", "").replace("```", "").strip()
    return json.loads(texto)


def mostrar(datos):
    """Imprime el resultado marcando lo que necesita revisión humana."""
    print(f"\n{datos['instrumento']}\n{'-'*54}")
    total, dudosos = 0, 0

    for r in datos["reactivos"]:
        marca = " " if r["confianza"] == "alta" else "!"
        valor = "—" if r["valor"] is None else r["valor"]
        print(f" {marca} Reactivo {r['numero']}: {valor}"
              f"   ({r['confianza']}) {r.get('nota','')}")
        if r["valor"] is not None:
            total += r["valor"]
        if r["confianza"] != "alta":
            dudosos += 1

    print("-" * 54)
    if dudosos:
        print(f" {dudosos} reactivo(s) requieren revisión antes de guardar.")
        print(" El total se calculará una vez validados.")
    else:
        print(f" Total: {total} de 24 — sin campos dudosos.")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    mostrar(leer(sys.argv[1], int(sys.argv[2])))
