"""Auditar las tablas de G32R sin imágenes. Comparación independiente del estadístico."""
from argparse import ArgumentParser
from collections import Counter
import csv
import json
from pathlib import Path

import numpy as np

from review.ratecheck import analyze, CATALOG
from scripts.window_input import sha, save

GROUPS = {"basket":4,"mineral":4,"orchid":4,"quilt":4,"teapot":4}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(folder):
    checks = json.loads((folder/"checks.json").read_text(encoding="utf8"))
    for file in ("scenes.csv","contrasts.csv","summary.json","costs.json"):
        require(sha(folder/file) == checks["hashes"][file], "Cambió " + file)
    groups, values = {}, {}
    with (folder/"scenes.csv").open(encoding="utf8", newline="") as f:
        for row in csv.DictReader(f):
            key = row["family"], int(row["b"])
            rid = row["id"]
            require(row["branch"] == "mean" and key in CATALOG, "Rama inválida")
            require(groups.setdefault(rid, row["group"]) == row["group"], "Grupo cambiado")
            k = rid, "mean", key
            v = float(row["mse"])
            require(k not in values and np.isfinite(v) and v >= 0, "MSE ausente o duplicado")
            require(int(row["max_increase"]) <= 0 and float(row["violations"]) == 0, "Daño")
            values[k] = v
    require(Counter(groups.values()) == Counter(GROUPS) and len(values) == 780, "Faltan objetos")
    results = analyze(groups, values, "photos", "mean")
    with (folder/"contrasts.csv").open(encoding="utf8", newline="") as f:
        pairs = {(r["family"],int(r["b"])):r for r in csv.DictReader(f) if r["set"] == "transfer"}
    require(len(results) == 28 and set(pairs) == CATALOG, "Faltan comparaciones")
    errs = []
    for _, _, family, b, *independent in results:
        published = [float(pairs[family,b][c]) for c in ("reduction","lo","hi","sim_lo","sim_hi")]
        errs.extend(np.abs(np.array(published)-independent).tolist())
    require(all(e < 1e-8 for e in errs), "Los intervalos no coinciden")
    return dict(digest=checks["hashes"]["scenes.csv"], objects=len(groups),
                values=len(values), independent_numbers=len(errs), max_gap=max(errs), tolerance=1e-8)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    a = parser.parse_args()
    result = verify(a.source)
    if a.out:
        save(a.out, result)
    print(json.dumps(result))
