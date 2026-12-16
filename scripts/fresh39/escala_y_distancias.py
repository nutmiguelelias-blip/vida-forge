"""Análisis descriptivo después del cierre R39. No elige variantes ni redefine la muestra.

Distingue el ahorro en unidades absolutas de MSE del porcentaje frente a G.
También muestra qué ocurre al omitir las distancias perceptuales pequeñas.
"""
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path
import csv
import json
import math
import numpy as np


def read(p):
    with p.open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def pilot(path):
    cases = defaultdict(list)
    for folder in ("rounding-safe", "rounding-band"):
        for r in read(path / folder / "cases.csv"):
            if r["group"] != "synthetic" and r["method"] == "protected":
                if r["stage"] in ("prudent", "certified"):
                    cases[(r["group"], r["id"], r["stage"])].append(float(r["mse"]))
    assert len(cases) == 32 and all(len(x) == 2 for x in cases.values())
    return [dict(group=g, id=i, certified=np.mean(cases[(g, i, "certified")]),
                 prudent=np.mean(cases[(g, i, "prudent")]))
            for g, i in sorted({(g, i) for g, i, _ in cases})]


def strengths(rows, seed):
    n = len(rows)
    m = np.array([[float(r[x]) for x in ("certified", "prudent")] for r in rows])
    groups = sorted({r["group"] for r in rows})
    sample = np.zeros((200000, 2), dtype=float)
    rng = np.random.default_rng(seed)
    for g in groups:
        ix = sorted((i for i in range(n) if rows[i]["group"] == g), key=lambda j: rows[j]["id"])
        count = len(ix)
        sample += rng.multinomial(count, np.full(count, 1/count), size=len(sample)) @ m[ix]
    sample /= n
    G, T = m.mean(axis=0)
    gains = sample[:, 0] - sample[:, 1]
    boot = 100 * gains / sample[:, 0]
    return dict(n=n, G=G, T=T, saving=G-T, pct=100*(G-T)/G,
                ci_saving=np.percentile(gains, [2.5, 97.5]).tolist()), gains, boot


def check(root, previous):
    rows = read(root / "photos.csv")
    summary = json.loads((root / "summary.json").read_bytes())
    sources = json.loads((root / "sources.json").read_bytes())
    assert len(rows) == len(sources["entries"]) == 144 and sources["threshold"] == 9
    data = {s["id"]: min(s["nearest_panel"], s["nearest_prior"]) for s in sources["entries"]}
    assert min(data.values()) > 9
    old, a, ra = strengths(pilot(previous), 39161217)
    new, b, rb = strengths(rows, 39161216)
    assert math.isclose(old["pct"], 9.554302252029522, abs_tol=1.e-10)
    assert math.isclose(new["pct"], summary["primary"]["pct"], abs_tol=1.e-10)
    np.testing.assert_allclose(np.percentile(rb-ra, [2.5, 97.5]),
                               summary["sensitivity"]["difference_ci"], atol=1.e-9, rtol=0)
    cuts = []
    for threshold in (9, 10, 12, 14, 16):
        q = [v for v in rows if data[v["id"]] > threshold]
        g = math.fsum(float(v["certified"]) for v in q)
        t = math.fsum(float(v["prudent"]) for v in q)
        cuts.append(dict(exclude_at_or_below=threshold, count=len(q), pct=100*(g-t)/g))
    return dict(exploratory=True, pilot=old, R39=new, change_in_absolute_saving=new["saving"]-old["saving"],
                interval95=np.percentile(b-a, [2.5, 97.5]).tolist(),
                baseline_ratio=new["G"]/old["G"], distances=cuts)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("results/fresh39"))
    parser.add_argument("--previous", type=Path, default=Path("results"))
    args = parser.parse_args()
    print(json.dumps(check(args.data, args.previous), indent=2, sort_keys=True))
