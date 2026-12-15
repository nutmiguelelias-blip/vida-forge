"""Uso: python scripts/blind_review.py UNO DOS SALIDA --seed 12

Usa carpetas de PNG RGB sRGB ya orientados, sin etiquetas visibles en los píxeles.
SALIDA debe ser nueva y externa al repositorio. Comparte solo review.html.
Conserva la semilla y key.csv en privado. scene es el índice desde 1 del nombre
en sorted() de Python. A y B indican carpeta 1 (UNO) o 2 (DOS). Une respuestas
por batch y pair. La preferencia visual por sí sola no demuestra fidelidad.
"""
import argparse
import base64
import csv
import hashlib
import io
import random
from pathlib import Path

from PIL import Image


PAGE = """<!doctype html>
<html lang="es"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; form-action 'none'; base-uri 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Preferencia visual / Visual preference</title>
<style>
body{background:#14171c;color:#fafafa;font:1rem/1.5 system-ui;max-width:1350px;margin:auto;padding:1rem}
fieldset{margin:2rem 0;border:1px solid #697684;text-align:center;min-width:0}
section{display:grid;grid-template-columns:1fr 1fr;gap:1rem}
figure{margin:0;min-width:0}img{width:100%}
label,button{display:inline-block;padding:.75rem;cursor:pointer;font:inherit}
button{background:#a0ebda;color:#142121;border:none;border-radius:.5rem}
</style>
<h1>¿Qué imagen prefieres? / Which image do you prefer?</h1>
<p>Elige una respuesta por par. Descarga el CSV antes de cerrar. Nada se envía.
<br>Choose one answer per pair. Download the CSV before closing. Nothing is sent.</p>
<noscript>Activa JavaScript para descargar. / Enable JavaScript to download.</noscript>
<form>
"""
END = """
<button>Descargar respuestas / Download answers (CSV)</button>
</form>
<script>
const form = document.querySelector('form');
form.addEventListener('submit', event => {
  event.preventDefault();
  const rows = ['batch,pair,choice'];
  for (const [pair, choice] of new FormData(form)) {
    rows.push('BATCH_ID,' + pair + ',' + choice);
  }
  const file = new Blob([rows.join('\\r\\n') + '\\r\\n'], {type:'text/csv'});
  const link = document.createElement('a');
  link.href = URL.createObjectURL(file);
  link.download = 'answers.csv';
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 10000);
});
</script></html>
"""


def clean_png(path):
    with Image.open(path, formats=["PNG"]) as image:
        if image.mode != "RGB" or image.n_frames != 1 or "transparency" in image.info:
            raise ValueError("Se necesita un PNG RGB opaco y estático")
        # Copiar solo píxeles evita conservar perfiles, EXIF y notas del autor.
        clean = Image.frombytes("RGB", image.size, image.tobytes())
    buffer = io.BytesIO()
    clean.save(buffer, format="PNG")
    return clean.size, base64.b64encode(buffer.getvalue()).decode("ascii")


def build(first, second, out, seed):
    roots = [first.resolve(), second.resolve()]
    destination = out.resolve()
    for root in [Path(__file__).resolve().parents[1], *roots]:
        if destination.is_relative_to(root):
            raise ValueError("La salida debe quedar fuera del repositorio y de las entradas")
    names = [sorted(p.name for p in root.iterdir() if p.is_file() and p.suffix.lower() == ".png")
             for root in roots]
    if not names[0] or names[0] != names[1]:
        raise ValueError("Las dos carpetas deben contener los mismos nombres de PNG")
    rng = random.Random(seed)
    scenes = list(enumerate(names[0], 1))
    rng.shuffle(scenes)
    parts, key = [PAGE], []
    choices = [("A", "A"), ("B", "B"), ("tie", "Empate / Tie"), ("unsure", "No sé / Unsure")]
    for pair, (scene, name) in enumerate(scenes, 1):
        left = rng.randrange(2)
        key.append((pair, scene, left + 1, 2 - left))
        a, b = [clean_png(roots[i] / name) for i in (left, 1 - left)]
        if a[0] != b[0]:
            raise ValueError("Cada par necesita las mismas dimensiones")
        parts.append(f"<fieldset><legend>Par / Pair {pair} · {len(scenes)}</legend><section>")
        for side, (_, data) in zip("AB", (a, b)):
            parts.append(f'<figure><figcaption>{side}</figcaption>'
                         f'<img alt="{side}" src="data:image/png;base64,{data}"></figure>')
        parts.append("</section>")
        for value, label in choices:
            parts.append(f'<label><input type="radio" required name="{pair}" '
                         f'value="{value}"> {label}</label>')
        parts.append("</fieldset>")
    body = "\n".join(parts)
    batch = "v" + hashlib.sha256((body + str(key)).encode()).hexdigest()[:20]
    destination.mkdir(parents=True, exist_ok=False)
    with (destination / "key.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["batch", "pair", "scene", "A", "B"])
        writer.writerows((batch, *row) for row in key)
    (destination / "review.html").write_text(body + END.replace("BATCH_ID", batch), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("first", "second", "out"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--seed", type=int, required=True)
    build(**vars(parser.parse_args()))
