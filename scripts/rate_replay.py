"""Comprueba las cifras del barrido con dos agregadores. No lee fotos ni descarga pesos."""
from argparse import ArgumentParser
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import numpy as np

from review.ratecheck import audit
from scripts.rate_summary import analyze, check, write_rows
from scripts.rate_score import merge
from scripts.window_input import sha, save


def table(file):
    with file.open("r", encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def replay(folder):
    checks = json.loads((folder/"checks.json").read_text(encoding="utf8"))
    mandatory = {"rows.csv", "scenes.csv", "budget.csv", "summary.json", "contrasts.csv", "costs.json"}
    check(set(checks["hashes"]) == mandatory, "Faltan huellas")
    for name in sorted(mandatory):
        check(sha(folder/name) == checks["hashes"][name], "Cambió " + name)
    observations = table(folder/"rows.csv")
    check(len(observations) == 2340, "Filas faltantes")
    for r in observations:
        r["seed"], r["b"] = int(r["seed"]), int(r["b"])
        for m in ("mse", "mae", "exact", "worse", "better", "different", "violations"):
            r[m] = float(r[m])
        if r["branch"] == "mean":
            check(int(r["max_increase"]) <= 0, "Se publicó un daño inesperado")
        check(r["violations"] == 0, "Aparece incompatibilidad")
    expected = table(folder/"contrasts.csv")
    with TemporaryDirectory() as d:
        temp = Path(d)
        write_rows(temp/"scenes.csv", merge(observations))
        check(sha(temp/"scenes.csv") == checks["hashes"]["scenes.csv"], "Cambió la media por escena")
        analyze(temp/"scenes.csv", temp)
        computed = table(temp/"contrasts.csv")
        check(len(computed) == len(expected) == 390, "Tabla incompleta")
        worst = 0.
        for a,b in zip(expected, computed, strict=True):
            for col, value in a.items():
                if value != b[col]:
                    gap = abs(float(value) - float(b[col]))
                    check(gap < 1e-8, "Diferencia fuera de tolerancia")
                    worst = max(worst, gap)
        exact = all(sha(temp / fn) == checks["hashes"][fn]
                    for fn in ("scenes.csv", "contrasts.csv", "summary.json"))
    index = {(r["set"],r["branch"],r["family"],int(r["b"])):r for r in expected}
    with (folder / "scenes.csv").open("r", encoding="utf8", newline="") as f:
        independent = audit(f)
    check(len(index) == 390 and len(independent) == 112, "Verificación parcial")
    discrepancies = []
    for subset, branch, family, b, *m in independent:
        record = index[subset, branch, family, b]
        actual = [float(record[k]) for k in ("reduction", "lo", "hi", "sim_lo", "sim_hi")]
        discrepancies.extend(np.abs(np.asarray(actual) - m).tolist())
    check(all(gap < 1e-8 for gap in discrepancies), "Los verificadores no coinciden")
    return dict(scenes=checks["hashes"]["scenes.csv"], contrasts=len(computed), byte_exact=exact,
                max_delta=worst, independent=len(independent), independent_numbers=len(discrepancies),
                max_independent_delta=max(discrepancies), tolerance=1e-8)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    result = replay(a.source)
    if a.out:
        save(a.out, result)
    print(json.dumps(result))
