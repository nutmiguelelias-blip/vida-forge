"""Calificación independiente. No se importa desde el reconstructor."""
from functools import lru_cache
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .evaluator import evaluate
from .restore import forward
from .verifier import ambiguity_floor

LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ"
DIGITS = "0123456789"


def edit_distance(a, b):
    row = list(range(len(b)+1))
    for i, left in enumerate(a, 1):
        last, row = row, [i]
        for j, right in enumerate(b, 1):
            row.append(min(row[-1]+1, last[j]+1, last[j-1]+(left != right)))
    return row[-1]


def _entropy(counts):
    if np.sum(counts) == 0:
        return None
    prob = counts[counts > 0]/np.sum(counts)
    return float(-(prob*np.log2(prob)).sum())


def cell_score(image, uncertainty, key, params, *, margin=.15):
    """Información empírica por celda. La abstención también es una salida."""
    box = key["binary"]["box"]
    x, y, right, bottom = box
    n = key["binary"]["n"]
    d = (bottom-y)//n
    gold = np.asarray([[int(c) for c in row] for row in key["binary"]["bits"]])
    def average(a):
        return a[y:bottom, x:right].reshape(n, d, n, d).mean((1, 3))
    values = average(image.mean(-1))
    keep = (np.abs(values-.5) >= margin) & (average(uncertainty) < .5)
    if params["kind"] == "missing":
        top, left, end, last = params["rect"]
        absent = np.zeros_like(uncertainty)
        absent[top:end, left:last] = 1
        keep &= average(absent) < 1
    guess = np.where(keep, (values < .5).astype(int), 2)
    table = np.bincount((gold*3+guess).ravel(), minlength=6).reshape(2, 3)
    h = _entropy(table.sum(1))
    mutual = h+_entropy(table.sum(0))-_entropy(table.ravel())
    wrong = int(((gold != guess) & keep).sum())
    right_count = int(((gold == guess) & keep).sum())
    return dict(bit_total=gold.size, bit_correct=right_count, bit_wrong=wrong,
                bit_unknown=int((~keep).sum()), bit_coverage=float(keep.mean()),
                bit_risk=wrong/int(keep.sum()) if keep.any() else None,
                bit_mi=float(max(0., mutual)), bit_conditional_h=float(max(0., h-mutual)))


@lru_cache(maxsize=2)
def _templates(alphabet):
    font = ImageFont.load_default()
    result = []
    for ch in alphabet:
        patch = Image.new("L", (20, 20), 255)
        ImageDraw.Draw(patch).text((3, 0), ch, font=font, fill=0)
        result.append(1-np.asarray(patch, np.float32)/255)
    return np.stack(result)


def decode_chart(image, key):
    """Lectura con posición y segmentación conocidas. La letra se decide por plantilla."""
    chars = key["text"]["value"]
    x, y, right, bottom = key["text"]["box"]
    font = ImageFont.load_default()
    x0, y0, x1, y1 = font.getbbox(chars)
    scale = (right-x)//(x1-x0)
    dark = 1-image[y:bottom, x:right].mean(-1)
    tile = dark.reshape(y1-y0, scale, x1-x0, scale).mean((1, 3))
    result = ""
    for i in range(len(chars)):
        # El protocolo proporciona el origen de cada celda de texto al lector.
        start = int(round(font.getlength(chars[:i])))-x0
        end = int(round(font.getlength(chars[:i+1])))-x0
        alphabet = LETTERS if i % 2 == 0 else DIGITS
        templates = _templates(alphabet)
        patch = tile[:, max(0, start):min(tile.shape[1], end)]
        w = patch.shape[1]
        if not w or np.ptp(patch) < .08:
            result += "?"
            continue
        scores = []
        for lag in (-1, 0, 1):
            expected = templates[:, y0:y1, 3+lag:3+lag+w]
            scores.append(((patch[None]-expected)**2).mean((1, 2)))
        result += alphabet[int(np.argmin(np.min(scores, axis=0)))]
    return result


def grade(reference, obs, params, prediction, baseline, key=None):
    """Separa calidad media, regresiones, incertidumbre y consistencia del sensor."""
    image, uncertainty = prediction.image, prediction.uncertainty
    m, maps = evaluate(reference, image, uncertainty=uncertainty)
    error = maps["error"]
    base = np.abs(reference.astype(np.float64)-baseline).mean(-1)
    changed = (image != baseline).any(-1)
    m.update(measurement_mae=float(np.abs(forward(image, params)-obs).mean()),
             damage=float(((base <= .025) & (error > .05)).mean()),
             repairs=float(((base > .05) & (error <= .025)).mean()),
             changed=float(changed.mean()),
             protected_initial=float((base <= .025).mean()),
             accepted_wrong=float(((uncertainty < .5) & (error > .1)).mean()))
    # En empates se mantiene el orden de lectura para tener un presupuesto fijo.
    order = np.argsort(uncertainty.ravel(), kind="stable")
    for fraction in (.5, .8, .95):
        k = max(1, int(fraction*len(order)))
        m[f"risk_at_{int(100*fraction)}"] = float((error.ravel()[order[:k]] > .1).mean())
    floor = ambiguity_floor(obs, params)
    m["ambiguous_fraction"] = None if floor is None else float((floor > .1).mean())
    if key is not None:
        m.update(cell_score(image, uncertainty, key, params))
        code = key["text"]["value"]
        m["cer"] = edit_distance(decode_chart(image, key), code)/len(code)
        m["reference_cer"] = edit_distance(decode_chart(reference, key), code)/len(code)
    if not all(x is None or math.isfinite(x) for x in m.values()):
        raise ArithmeticError("Valor no finito al calificar")
    return m
