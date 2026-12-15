"""Análisis de G32 con datos abiertos por imagen. No requiere pesos ni GPU."""
from argparse import ArgumentParser
from collections import Counter
import csv
from functools import lru_cache
from pathlib import Path

import numpy as np

from scripts.window_input import save, sha
from vida_forge.rates import ALL, CANDIDATES, budget

SEED = 321589
DRAWS = 20_000
FIXED = ("fixed", 10)
SOURCES = {"gb82":8, "bowl":4, "seashell":4, "synthetic":4}
BRANCHES = ("mean", "flux")
METRICS = ("mse", "mae", "exact", "worse", "better", "different", "violations")


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


@lru_cache(maxsize=8)
def bootstrap(groups):
    """Cada fila da el peso de los originales de una réplica con fuentes fijas."""
    rng = np.random.default_rng(SEED)
    weights = np.zeros((DRAWS, len(groups)), float)
    members = np.asarray(groups)
    for kind in sorted(set(groups)):
        ids = np.flatnonzero(members == kind)
        chosen = rng.choice(ids, size=(DRAWS, len(ids)), replace=True)
        for i in ids:
            weights[:, i] = np.count_nonzero(chosen == i, axis=1) / len(groups)
    weights.setflags(write=False)
    return weights


def load_rows(path):
    scene, data = {}, {}
    with path.open(encoding="utf8", newline="") as f:
        for row in csv.DictReader(f):
            rid, branch = row["id"], row["branch"]
            key = (row["family"], int(row["b"]))
            check(key in ALL and branch in BRANCHES, "Candidato desconocido")
            check(scene.setdefault(rid, row["group"]) == row["group"], "Cambió la procedencia")
            item = rid, branch, key
            check(item not in data, "Fila repetida")
            values = np.array([float(row[k]) for k in METRICS])
            check(np.isfinite(values).all() and min(values) >= 0 and max(values[2:]) <= 1,
                  "Métrica fuera de rango")
            data[item] = values
    check(Counter(scene.values()) == Counter(SOURCES), "Faltan imágenes")
    check(len(data) == len(scene)*len(ALL)*len(BRANCHES), "Faltan resultados")
    return scene, data


def reduction(x, control):
    check(np.all(control > 0), "Control con error nulo, razón no definida")
    return 100 * (1 - x/control)


def interval(draws):
    return np.quantile(draws, [.025, .975], method="linear")


def pair(mse, boot, a, b):
    ia, ib = ALL.index(a), ALL.index(b)
    new = mse[:, ia]
    ref = mse[:, ib]
    delta = new-ref
    lo, hi = interval(boot[:, ia]-boot[:, ib])
    p, q = interval(reduction(boot[:, ia], boot[:, ib]))
    return dict(candidate=float(new.mean()), control=float(ref.mean()), delta=float(delta.mean()),
                delta_lo=float(lo), delta_hi=float(hi),
                reduction=float(reduction(new.mean(), ref.mean())), lo=float(p), hi=float(q),
                better=int((delta < 0).sum()), tied=int((delta == 0).sum()),
                worse=int((delta > 0).sum()))


def assess(ids, scene, data, subset, branch):
    weights = bootstrap(tuple(scene[r] for r in ids))
    matrix = np.array([[data[r, branch, a] for a in ALL] for r in ids])
    avg = matrix.mean(axis=0)
    mse = matrix[:, :, 0]
    boot = weights @ mse
    control = ALL.index(FIXED)
    candidates = [ALL.index(a) for a in CANDIDATES]
    ratio = reduction(mse.mean(axis=0), mse[:, control].mean())
    scores = reduction(boot, boot[:, control:control+1])
    # Radio simultáneo sobre los 28 candidatos declarados. Incluye los empates de 9 bits.
    maximum = np.abs(scores[:, candidates]-ratio[candidates]).max(axis=1)
    radius = float(np.quantile(maximum, .95, method="linear"))
    table = []
    for i, (f, b) in enumerate(ALL):
        a = (f,b)
        cost = budget(f,b)
        v = avg[i]
        q = pair(mse, boot, a, FIXED)
        is_candidate = a in CANDIDATES
        sim_lo = q["reduction"] - radius if is_candidate else None
        sim_hi = q["reduction"] + radius if is_candidate else None
        m = pair(mse, boot, a, ("matched", b)) if is_candidate else None
        base = pair(mse, boot, a, ("none", 0))
        values = dict(zip(METRICS, map(float,v), strict=True))
        row = dict(set=subset, branch=branch, family=f, b=b, n=len(ids),
                   bits=cost["payload_bits"], reserved=cost["reserved_bits"],
                   **values, fixed_mse=q["control"], delta=q["delta"],
                   delta_lo=q["delta_lo"], delta_hi=q["delta_hi"], reduction=q["reduction"],
                   lo=q["lo"], hi=q["hi"], sim_lo=sim_lo, sim_hi=sim_hi,
                   wins=q["better"], ties=q["tied"], losses=q["worse"],
                   vs_none=base["reduction"], matched_mse=m["control"] if m else None,
                   vs_matched=m["reduction"] if m else None, matched_lo=m["lo"] if m else None,
                   matched_hi=m["hi"] if m else None)
        table.append(row)
    cuts = {}
    for f in ("field","sparse","group","ideal","packet"):
        chosen = sorted((r for r in table if r["family"] == f), key=lambda r: r["b"])
        def lowest(metric):
            return next((r["b"] for r in chosen if r[metric] >= 20), None)
        reversals = [v["b"] for u,v in zip(chosen, chosen[1:]) if v["mse"] > u["mse"]]
        cuts[f] = dict(point=lowest("reduction"), marginal=lowest("lo"),
                       simultaneous=lowest("sim_lo"), increases_at=reversals)
    pairs = {}
    for a, b in ((("group",1),("sparse",1)), (("packet",1),("ideal",1)),
                 (("packet",1),("sparse",1)), (("field",3),("ideal",1)),
                 (("field",2),("none",0)), (("field",9),("matched",9))):
        pairs[a[0]+str(a[1])+"-"+b[0]+str(b[1])] = pair(mse, boot, a, b)
    return table, dict(n=len(ids), radius=radius, crossings=cuts, specific=pairs)


def analyze(path, out):
    scene, data = load_rows(path)
    table, results = [], {}
    for label in ("photos", "charts", "gb82", "bowl", "seashell"):
        ids = [rid for rid, g in sorted(scene.items())
               if (label == "photos" and g != "synthetic") or (label == "charts" and g == "synthetic")
               or label == g]
        results[label] = {}
        for branch in BRANCHES:
            report, summary = assess(ids, scene, data, label, branch)
            table.extend(report)
            results[label][branch] = summary
    write_rows(out / "contrasts.csv", table)
    save(out / "summary.json", dict(protocol="G32", seed=SEED, samples=DRAWS, candidates=len(CANDIDATES),
          scenes=sha(path), contrasts=sha(out / "contrasts.csv"), sets=results))
    print(len(table), "contrastes · SHA-256", sha(out / "summary.json"))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--scenes", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    a = parser.parse_args()
    analyze(a.scenes, a.out)
