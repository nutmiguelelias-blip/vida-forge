"""Figuras reproducibles del primer artículo. No carga pesos ni fotografías externas."""
import csv
from hashlib import sha256
import json
from math import cos, sin, pi
from pathlib import Path
from statistics import mean

import numpy as np
from PIL import Image

from vida_forge.patterns import make_chart
from vida_forge.restore import degrade

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
INK = "#11243B"
GRAY = "#456075"
LINE = "#D1DDE3"
TEAL = "#006A69"
RUST = "#B94721"
FONT = "Arial, sans-serif"


def fingerprint(p):
    return sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def rows(p):
    with p.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def svg(parts, height, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 {height}" '
            f'width="720" height="{height}" role="img" aria-label="{title}">\n'
            f'<title>{title}</title>\n<rect width="720" height="{height}" fill="#F3F7F9"/>\n'
            + "\n".join(parts) + "\n</svg>\n")


def label(x, y, text, size=15, weight=400, color=INK, align="start"):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{align}">{text}</text>')


def line(x1, y1, x2, y2, color=LINE, width=1):
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
            f'stroke-width="{width}"/>')


def number(x, es, digits=2, sign=False):
    v = format(x, ("+" if sign else "") + "." + str(digits) + "f").replace("-", "−")
    return v.replace(".", ",") if es else v


def star(es):
    """Esquema de motivación. La carta 000 del primer ensayo tiene 23 pares."""
    a = ['<circle cx="155" cy="146" r="121" fill="white"/>']
    for j in range(72):
        points = []
        for theta in (2*pi*j/72, 2*pi*(j+.5)/72):
            points.append(f"{155+121*cos(theta):.5f},{146+121*sin(theta):.5f}")
        a.append(f'<path fill="{INK}" d="M155 146 L{points[0]} A121 121 0 0 1 {points[1]} Z"/>')
    a += ['<circle cx="155" cy="146" r="15" fill="white"/>',
          line(146, 146, 164, 146, INK, 3.8), line(155, 137, 155, 155, INK, 3.8),
          line(300, 27, 300, 265), label(333, 52, "72 PARES" if es else "72 PAIRS", 16, 700, TEAL),
          label(333, 88, "Una cruz en el centro." if es else "A cross at the center.", 26, 700),
          label(333, 117, "Una pregunta en cada borde." if es else "A question at every edge.", 24, 700),
          line(333, 143, 692, 143)]
    strings = (["¿Qué líneas conserva la imagen?", "¿Cuáles añadió el algoritmo?",
                "¿Cuáles ya no se pueden distinguir?"] if es else
               ["Which lines survived imaging?", "Which ones did the algorithm add?",
                "Which ones can no longer be resolved?"])
    for j, item in enumerate(strings):
        a.append(label(333, 176+j*32, item, 17, 400, GRAY))
    return svg(a, 292, "Estrella de Siemens" if es else "Siemens star")


def gb82(es):
    data = [r for r in rows(RESULTS / "exam-v1/rows.csv") if r["source"] == "gb82"]
    names = sorted({r["scene"] for r in data})
    if len(names) != 10 or len(data) != 480:
        raise ValueError("Muestra incompleta")
    title = "Cambio por escena en GB82" if es else "Change per scene on GB82"
    parts = [label(17, 25, "GB82", 14, 700), label(132, 25, "Δ MAE × 1 000", 14, 700),
             label(330, 25, "Δ Daño (pp)" if es else "Δ Damage (pp)", 14, 700),
             label(520, 25, "Δ Reparación (pp)" if es else "Δ Repairs (pp)", 14, 700),
             line(17, 36, 702, 36)]
    for x in (236, 430, 622):
        parts.append(line(x, 44, x, 278, GRAY))
    for i, scene in enumerate(names):
        y = 57 + 23*i
        parts.append(label(17, y+4, scene.removeprefix("gb82-"), 14))
        for x, metric, scale, unit in ((236, "mae", 21, 1000), (430, "damage", 138, 100),
                                      (622, "repairs", 86, 100)):
            def method(tag):
                vals = [float(r[metric]) for r in data if r["scene"] == scene and r["method"] == tag]
                if len(vals) != 8:
                    raise ValueError("Faltan degradaciones")
                return mean(vals)
            delta = (method("D") - method("D0")) * unit
            color = TEAL if metric != "repairs" else RUST
            parts.extend((line(x, y, x+delta*scale, y, color, 3),
                          f'<circle cx="{x+delta*scale}" cy="{y}" r="3.8" fill="{color}"/>',
                          label(x+15, y+4, number(delta, es, 3, True), 13, 400)))
    return svg(parts, 285, title)


def seeds(es):
    data = rows(RESULTS / "museum/rows.csv")
    report = read(RESULTS / "museum/report.json")["effects"]["mae"]["seed"]
    title = "Cambio medio por inicialización" if es else "Mean change per initialization"
    parts = [label(20, 27, "Semilla" if es else "Seed", 14, 700),
             label(125, 27, "Δ MAE × 1 000", 14, 700),
             line(20, 39, 695, 39), line(526, 46, 526, 191, GRAY)]
    if len(data) != 1600 or len(report) != 5:
        raise ValueError("Réplica incompleta")
    for i, seed in enumerate(sorted(report, key=int)):
        def aggregate(tag):
            v = [float(r["mae"]) for r in data if r["method"] == tag and r["seed"] == seed]
            if len(v) != 160:
                raise ValueError("Se requieren los 20 objetos con ocho versiones")
            return mean(v)
        delta = aggregate("D") - aggregate("D0")
        if abs(delta - report[seed]) > 1e-10:
            raise ArithmeticError("Las filas discrepan del informe")
        y = 60 + 29*i
        x = 526 + 146000 * delta
        color = TEAL if delta < 0 else RUST
        parts.extend([label(20, y+5, seed, 15), line(526, y, x, y, color, 6),
                      f'<circle cx="{x}" cy="{y}" r="5.5" fill="{color}"/>',
                      label(685, y+5, number(delta*1000, es, 3, True), 15, 700, color, "end")])
    return svg(parts, 202, title)


def twins(es):
    name = "Dos originales, una lectura" if es else "Two originals, one measurement"
    parts = []
    for j, values in enumerate(((5, 3, 3, 5), (3, 5, 5, 3), (4, 4, 4, 4))):
        cx = (45, 246, 510)[j]
        for i, v in enumerate(values):
            x = cx + 63 * (i % 2)
            y = 18 + 63 * (i // 2)
            parts.extend([f'<rect x="{x}" y="{y}" width="61" height="61" '
                          f'fill="{ {3:INK, 4:GRAY, 5:TEAL}[v] }"/>',
                          label(x+30, y+37, str(v)+"/8", 17, 600, "#FFFFFF", "middle")])
        tag = (("Original A", "Original B", "Media repetida") if es else
               ("Original A", "Original B", "Repeated mean"))[j]
        parts.append(label(cx+62, 168, tag, 15, 700, INK, "middle"))
    parts.extend((label(211, 88, "≠", 29, 400, INK, "middle"),
                  line(397, 80, 480, 80, GRAY, 2), line(469, 70, 480, 80, GRAY, 2),
                  line(469, 90, 480, 80, GRAY, 2)))
    return svg(parts, 188, name)


def chart(predictions, out):
    params = read(RESULTS / "exam-v1/summary.json")["config"]
    seed = bytes.fromhex(params["seed"])

    def key(t):
        return sha256(seed + b"/" + t.encode()).hexdigest()

    original, specification = make_chart(int(key("chart-000"), 16), params["size"])
    observed, _ = degrade(original, "blur", int(key("chart-000/blur"), 16))
    if specification["star_pairs"] != 23 or specification["text"]["value"] != "P1R7Y3":
        raise ValueError("La referencia no es la del ensayo 1")
    rid = key("task/chart-000/blur")[:24]
    meta, arrays = (predictions / (rid + ext) for ext in (".json", ".npz"))
    if (fingerprint(meta) != read(RESULTS / "prediction-lock.json")["submissions"][rid]
            or fingerprint(arrays) != read(meta)["sha256"]):
        raise ValueError("Cambió la respuesta cerrada")
    records = {r["method"]: r for r in rows(RESULTS / "exam-v1/rows.csv")
               if r["scene"] == "chart-000" and r["kind"] == "blur"}
    with np.load(arrays, allow_pickle=False) as batch:
        if not np.array_equal(observed, batch["A"]):
            raise ValueError("La medida difiere de la publicada")
        for tag, x in (("reference", original), ("A", observed), ("D", batch["D"])):
            if tag != "reference":
                error = np.abs(x.astype(float) - original).mean()
                if abs(error - float(records[tag]["mae"])) > 1e-9:
                    raise ArithmeticError("La imagen no reproduce el error publicado")
            Image.fromarray(np.rint(255*x).astype(np.uint8)).save(out / f"chart-{tag}.png")


def make(out, predictions=None):
    out.mkdir(parents=True, exist_ok=True)
    for code, fn in (("motivation", star), ("gb82", gb82), ("seeds", seeds), ("twins", twins)):
        for lang in ("es", "en"):
            content = fn(lang == "es")
            (out / f"{code}-{lang}.svg").write_text(content, encoding="utf8", newline="\n")
    if predictions is not None:
        chart(predictions, out)


if __name__ == "__main__":
    from argparse import ArgumentParser
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--predictions", type=Path)
    args = parser.parse_args()
    make(args.out, args.predictions)
