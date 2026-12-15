"""Genera las escenas didácticas públicas del visor, ajenas al examen."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

from vida_forge.evaluator import evaluate
from vida_forge.patterns import ambiguous_pair, make_chart
from vida_forge.restore import baseline, degrade, forward


DEMO = Path(__file__).resolve().parents[1] / "web" / "demo"
SEED = 4711
COLORS = ["101936", "4a46aa", "c14a99", "fa875a", "ffef90"]


def save(name, data):
    pixels = np.rint(np.clip(data, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(pixels).save(DEMO / f"{name}.png")


def heatmap(name, values):
    palette = np.array([list(bytes.fromhex(c)) for c in COLORS]) / 255
    x = np.linspace(0, 0.25, len(COLORS))
    save(name, np.stack([np.interp(values, x, c) for c in palette.T], axis=-1))


def main():
    DEMO.mkdir(exist_ok=True, parents=True)
    chart, _ = make_chart(SEED, 256)
    save("chart", chart)
    data = {"seed": SEED, "palette": ["#" + c for c in COLORS]}
    for kind in ("blur", "noise", "down2", "missing"):
        y, params = degrade(chart, kind, SEED + 1)
        before = baseline(y, params)
        after = baseline(y, params, "classic")
        # Tres configuraciones de un mismo método. El rango no es una probabilidad.
        alternatives = [baseline(y, params, k) for k in ("weak", "strong")] + [after]
        spread = np.ptp(alternatives, axis=0).mean(axis=-1)
        heatmap(kind + "-spread", spread)
        data[kind] = {}
        for mode, image in (("before", before), ("after", after)):
            save(kind + "-" + mode, image)
            metrics, maps = evaluate(chart, image)
            data[kind][mode] = {k: metrics[k] for k in ("mae", "psnr", "ssim")}
            if mode == "after":
                heatmap(kind + "-error", maps["error"])

    a, b, y = ambiguous_pair(SEED)
    params = dict(kind="down2", height=128, width=128)
    # Igualdad exacta en las matrices originales, antes del redondeo para mostrar.
    np.testing.assert_array_equal(forward(a, params), y)
    np.testing.assert_array_equal(forward(b, params), y)
    data["pair"] = {"different": float(np.mean(np.any(a != b, axis=-1))),
                    "delta": float(np.abs(forward(a, params) - forward(b, params)).max())}
    save("a", a)
    save("b", b)
    save("observed", y)
    (DEMO / "data.js").write_text(
        "window.demo = " + json.dumps(data, indent=2, allow_nan=False) + ";\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
