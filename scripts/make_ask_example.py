"""Ejemplo público procedural para el módulo de segunda lectura. Sin fotos ni claves del examen."""
from base64 import b64encode
from io import BytesIO
from pathlib import Path

from PIL import Image
from vida_forge.window_chart import layout


def source():
    stream=BytesIO()
    Image.fromarray(layout(604681)[0]).save(stream,format="PNG")
    encoded=b64encode(stream.getvalue()).decode("ascii")
    return ('// Ejemplo de scripts/make_ask_example.py con semilla 604681.\n'
            'document.getElementById("askChart").src="data:image/png;base64,'+encoded+'";\n')


if __name__=="__main__":
    target=Path(__file__).resolve().parents[1]/"web"/"ask-example.js"
    target.write_text(source(),encoding="utf-8",newline="\n")
