"""Audita el barrido a partir de errores ya agregados por escena."""
import argparse
import csv
import math
import sys
from collections import Counter

import numpy as np

SIZES = {"gb82": 8, "bowl": 4, "seashell": 4, "synthetic": 4}
BRANCHES = ("mean", "flux")
CANDIDATES = [(f, b) for f in ("field", "sparse", "group")
              for b in range(2 if f == "field" else 1, 10)]
CANDIDATES += [("ideal", 1), ("packet", 1)]
CONTROL = ("fixed", 10)
CATALOG = set(CANDIDATES + [CONTROL, ("none", 0)] +
              [("matched", b) for b in range(1, 10)])
HEADER = "set branch family b reduction lo hi sim_lo sim_hi".split()


def read_table(stream):
    reader = csv.DictReader(stream, strict=True)
    names = reader.fieldnames or []
    if len(names) != len(set(names)) or not set("id group branch family b mse".split()) <= set(names):
        raise ValueError("Cabecera incompleta o duplicada")
    groups, values = {}, {}
    for row in reader:
        scene, group, branch = row["id"], row["group"], row["branch"]
        if (None in row or None in row.values() or not scene or scene.strip() != scene
                or not scene.isascii() or not scene.isprintable() or group not in SIZES
                or groups.setdefault(scene, group) != group or branch not in BRANCHES):
            raise ValueError(f"Fila o identidad incorrecta en línea {reader.line_num}")
        pair = row["family"], int(row["b"])
        key = scene, branch, pair
        error = float(row["mse"])
        if (key in values or pair not in CATALOG or not math.isfinite(error) or error < 0):
            raise ValueError(f"Duplicado, variante o MSE inválido en línea {reader.line_num}")
        values[key] = error
    if Counter(groups.values()) != SIZES:
        raise ValueError("Recuento de escenas incorrecto")
    for scene in groups:
        for branch in BRANCHES:
            for pair in sorted(CATALOG):
                if (scene, branch, pair) not in values:
                    raise ValueError(f"Falta {scene} {branch} {pair}")
    return groups, values


def analyze(groups, values, subset, branch):
    ids = sorted(i for i, g in groups.items() if (g == "synthetic") == (subset == "charts"))
    matrix = np.array([[values[i, branch, p] for p in [CONTROL] + CANDIDATES] for i in ids])
    rng = np.random.default_rng(321589)
    draws = []
    for g in sorted({groups[i] for i in ids}):
        indices = [j for j, i in enumerate(ids) if groups[i] == g]
        draws.append(rng.choice(indices, size=(20000, len(indices)), replace=True))
    # Una misma selección de escenas para todas las columnas, incluido el control.
    samples = np.concatenate(draws, axis=1)

    def reduction(means):
        if np.any(means[..., 0] == 0):
            raise ValueError(f"Denominador nulo en {subset} {branch}")
        return 100 * (1 - means[..., 1:] / means[..., :1])

    with np.errstate(over="raise", invalid="raise", divide="raise"):
        estimate = reduction(matrix.mean(axis=0))
        boot = reduction(matrix[samples].mean(axis=1))
        lo, hi = np.quantile(boot, [.025, .975], axis=0, method="linear")
        # Radio común en puntos porcentuales para los 28 candidatos.
        radius = np.quantile(np.abs(boot - estimate).max(axis=1), .95, method="linear")
        return [(subset, branch, f, b, estimate[j], lo[j], hi[j],
                 estimate[j] - radius, estimate[j] + radius)
                for j, (f, b) in enumerate(CANDIDATES)]


def audit(stream):
    groups, values = read_table(stream)
    return [row for subset in ("photos", "charts") for branch in BRANCHES
            for row in analyze(groups, values, subset, branch)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv")
    args = parser.parse_args()
    try:
        with open(args.csv, encoding="utf-8-sig", newline="") as source:
            rows = audit(source)
    except (OSError, ValueError, csv.Error, FloatingPointError) as exc:
        parser.error(str(exc))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(HEADER)
    writer.writerows(rows)
