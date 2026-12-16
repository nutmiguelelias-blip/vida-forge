"""Reproducir R37 y R38 sin fotos ni modelos. Comprobar también registros y conteos."""
from argparse import ArgumentParser
from collections import defaultdict
from itertools import product
from math import fsum, isclose, isfinite
import json
import os

for label in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[label] = "1"

from review import safe_finite, band_finite, safe_scores, band_scores
from scripts.rounding_decisions import ROOT, METHODS, SEEDS, CODE, WINDOW, read, sha, validate
from scripts.band_decisions import SOURCES

FOLDER = ROOT / "results"
R37 = FOLDER / "rounding-safe"
R38 = FOLDER / "rounding-band"


def compare(a, b, path="result"):
    if isinstance(a, dict):
        validate(isinstance(b, dict) and a.keys() == b.keys(), path)
        for k in a:
            compare(a[k], b[k], path + "." + k)
    elif isinstance(a, list):
        validate(isinstance(b, list) and len(a) == len(b), path)
        for i, (x, y) in enumerate(zip(a, b, strict=True)):
            compare(x, y, path + f"[{i}]")
    elif isinstance(a, float):
        validate(isinstance(b, (int, float)) and isfinite(a) and isfinite(b)
                 and isclose(a, b, abs_tol=1e-9, rel_tol=1e-9), path)
    else:
        validate(a == b, path)


def source(folder, files, stages):
    record = read(folder / "lock.json")
    validate(record["plan"] == sha(folder/"prediction.md"), "Cambió el pronóstico")
    validate(record["code"] == {f: sha(ROOT / f) for f in files}, "Cambió la regla")
    validate(record["inbox"] == read(WINDOW/"commitment.json")["inbox"], "Buzón distinto")
    validate(record["g28"] == sha(WINDOW/"outputs.json"), "Falta el registro anterior")
    scenes = read(WINDOW/"tables/evaluation.json")["scene_map"]
    records = set(product(scenes, SEEDS, METHODS))
    validate(set(record["outputs"]) == {f"{i}-{s}-{m}" for i,s,m in records}, "Faltan casos")
    for output in record["outputs"].values():
        validate(set(output) == set(stages) and
                 all(len(v)==64 and int(v,16) >= 0 for v in output.values()), "Huellas incompletas")
    rows = read(folder / "times.json")
    validate(len(rows) == len(records) and {(r["id"], r["seed"], r["method"]) for r in rows} == records,
             "Tiempos sin pareja")
    for row in rows:
        for k, value in row.items():
            if k.endswith("_s") or k == "seconds":
                validate(isfinite(value) and value > 0, "Tiempo inválido")
    return len(stages) * len(records)


def independent(rows):
    # Otra ruta para las cifras principales, agregando por escena sin NumPy.
    values = defaultdict(lambda:defaultdict(dict))
    old = safe_scores.old_numbers()
    for row in rows:
        k = (row["id"], int(row["seed"]), row["method"], row["stage"])
        if row["stage"] in safe_scores.OLD:
            compare(old.pop(k), float(row["mse"]), str(k))
        if row["method"] == "protected" and row["group"] != "synthetic":
            values[row["stage"]][row["id"]][int(row["seed"])] = float(row["mse"])
    validate(not old, "Control incompleto")
    scenes = {}
    for k,table in values.items():
        validate(len(table) == 16 and all(set(t)==set(SEEDS) for t in table.values()), k)
        scenes[k] = {i: fsum(t.values())/len(t) for i,t in table.items()}
    sums = {k: fsum(t.values())/len(t) for k,t in scenes.items()}
    answers = {}
    for target, folder in (("common",R37), ("prudent", R38)):
        published = read(folder / "summary.json")["samples"]["photos"]["protected"]
        for k in ("native", "certified", "projected", target):
            compare(sums[k], published["metrics"][k]["mse"])
        for rival in ("certified","projected"):
            name = target + "-" + rival
            change = 100 * (1 - sums[target] / sums[rival])
            wins = sum(x < scenes[rival][i] for i,x in scenes[target].items())
            compare(change, published["paired"][name]["pct"])
            compare(wins, published["paired"][name]["wins"])
            answers[name] = {"percent": change, "wins": wins}
    return answers


def check(finite=True):
    a = source(R37, CODE, safe_scores.NEW)
    b = source(R38, SOURCES, band_scores.TAGS)
    x = band_scores.csv_rows(R37/"cases.csv")
    y = band_scores.csv_rows(R38/"cases.csv")
    va, vb = read(R37/"summary.json"), read(R38/"summary.json")
    compare(va, safe_scores.summarize(x, sha(R37/"cases.csv")), "R37")
    compare(vb, band_scores.summarize(R38), "R38")
    primary = independent(x + y)
    rows = [r for r in y if r["stage"]=="prudent"]
    validate(all(int(r["increased"])==0 and int(r["lost_matches"])==0 for r in rows),
             "Se agravó un grupo o se perdió una lectura segura")
    triples = []
    if finite:
        for folder, module in ((R37, safe_finite), (R38, band_finite)):
            computed = module.report()
            compare(read(folder/"finite.json"), computed)
            field = "tested_triples" if folder == R37 else "triples"
            triples.append(computed["total"][field])
    return dict(forecast_files=2, output_hashes=[a,b], rows=[len(x),len(y)],
                prudent_groups=sum(int(r["groups"]) for r in rows),
                new_matches=sum(int(r["new_matches"]) for r in rows),
                finite_triples=triples, primary=primary)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--skip-finite", action="store_true")
    args = cli.parse_args()
    print(json.dumps(check(not args.skip_finite), indent=2))
