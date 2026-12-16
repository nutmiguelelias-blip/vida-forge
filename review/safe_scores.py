"""R37. Segundo lector, separado de las decisiones. Solo abre escenas ya calificadas."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path
import numpy as np

from scripts.rounding_decisions import (ROOT, WINDOW, PLAN, CODE, SEEDS, METHODS, NEW,
                                        validate, read, sha, save, digest,
                                        load, original_predictions, queue, measurement)
from vida_forge.windows import blocks

OLD = ("native", "continuous", "projected", "certified")
GROUPS = ("gb82", "bowl", "seashell", "synthetic")
CONTRASTS = (("common", "certified"), ("common", "projected"), ("common", "native"),
             ("common", "continuous"), ("common", "down"), ("hybrid", "common"),
             ("hybrid", "certified"), ("hybrid", "projected"), ("balanced", "projected"))
STATS = ("mse", "wrong", "changed", "increased", "decreased", "pixel_harm", "exact")
DRAWS = 100_000
SEED = 370016


def second_bound(p, q, y):
    """Enumera las tres sumas posibles y usa sus vértices de menor coste.

    A diferencia del emisor, no toma el nivel común ni la suma preferida.
    Calcula los cuatro coeficientes ordenados mediante mínimos y máximos.
    """
    a, b, c, d = np.moveaxis(q - p, -1, 0)
    a, b = np.minimum(a, b), np.maximum(a, b)
    c, d = np.minimum(c, d), np.maximum(c, d)
    a, c = np.minimum(a, c), np.maximum(a, c)
    b, d = np.minimum(b, d), np.maximum(b, d)
    b, c = np.minimum(b, c), np.maximum(b, c)
    vals = np.stack((a, b, c, d), axis=-1)
    min_cost = np.full(y.shape, 2**30, dtype=np.int64)
    for e in (-1, 0, 1):
        s = y + e
        vertex = np.clip(s[..., None] - np.arange(4) * 255, 0, 255)
        price = (vertex * vals).sum(-1)
        min_cost = np.minimum(min_cost, np.where((0 <= s) & (s <= 1020), price, 2**30))
    return (q*q-p*p).sum(-1) - 2 * min_cost


def fields(orig, start, q, y, stage):
    se = (q - orig)**2
    loss = se.sum(-1)
    initial_se = (start - orig)**2
    delta = loss - initial_se.sum(-1)
    eps = 1e-7 if stage == "continuous" else 0
    incompatible = abs(q.sum(-1) - y) > 1 + eps
    changed = np.any(abs(q - start) > eps, axis=-1)
    if stage in ("certified", "continuous", "common", "down", "hybrid"):
        validate(delta.max() <= eps, "Hay daño en una rama protegida")
    bound = None
    if stage != "continuous":
        bound = second_bound(start, q, y) if stage != "native" else np.zeros_like(y)
        validate(np.all(delta <= bound), "La cota no protege la verdad")
        if stage not in ("balanced", "projected"):
            validate(bound.max() <= 0, "Falta la garantía")
    if stage in ("continuous", "projected", "balanced"):
        validate(not incompatible.any(), "El control debe satisfacer la suma")
    stats = dict(mse=float(se.mean()), wrong=int(incompatible.sum()),
                 changed=int(changed.sum()), increased=int((delta > eps).sum()),
                 decreased=int((delta < -eps).sum()), pixel_harm=int((se > initial_se + eps).sum()),
                 exact=int((loss < 1e-16).sum()), groups=y.size,
                 guaranteed=None if bound is None else int(-bound.sum()),
                 max_increase=None if bound is None else int(bound.max()))
    return stats, bound, incompatible


def as_rows(folder, result):
    with (folder / "cases.csv").open("x", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(result[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(result)


def old_numbers():
    values = {}
    for group in GROUPS:
        with (WINDOW / "tables" / ("rows-" + group + ".csv")).open(encoding="utf8") as f:
            for row in csv.DictReader(f):
                if row["method"] in METHODS and row["stage"] in OLD:
                    key = row["id"], int(row["seed"]), row["method"], row["stage"]
                    validate(key not in values, "Duplicado en los controles")
                    values[key] = float(row["mse"])
    return values


def evaluate(exam, recon, outputs, out):
    validate(not out.resolve().is_relative_to(ROOT), "Guarda la revisión fuera del repositorio")
    out.mkdir(exist_ok=False, parents=True)
    registration = read(outputs / "lock.json")
    validate(sha(outputs / "lock.json") == sha(ROOT / "results/rounding-safe/lock.json"),
             "La evaluación debe coincidir con el cierre de las salidas")
    validate(registration["plan"] == sha(PLAN) and
             registration["code"] == {p: sha(ROOT / p) for p in CODE}, "Regla distinta")
    validate(sha(exam / "inbox/index.json") == registration["inbox"] and
             registration["g28"] == sha(WINDOW / "outputs.json"), "El sensor cambió")
    names = queue(exam / "inbox")
    older = original_predictions(recon)
    control = old_numbers()
    locked = registration["outputs"]
    validate(set(locked) == {f"{r}-{s}-{m}" for r in names for s in SEEDS for m in METHODS},
             "Faltan predicciones")
    for k, hs in locked.items():
        with np.load(outputs / (k + ".npz"), allow_pickle=False) as z:
            validate(set(z.files) == set(hs) == set(NEW), "Falta una variante")
            for tag in NEW:
                x = z[tag]
                validate(x.shape == (256, 256, 3) and x.dtype == np.uint8 and
                         digest(x) == hs[tag], "Huella de la salida distinta")
    # Las referencias se abren aquí, después de verificar las decisiones.
    meta = read(WINDOW / "tables/evaluation.json")["scene_map"]
    result = []
    for i, rid in enumerate(names):
        ref = exam / "vault" / (rid + ".npy")
        validate(sha(ref) == meta[rid]["reference"], "Verdad de G28 distinta")
        orig = blocks(np.load(ref, allow_pickle=False)).astype(np.int64)
        y = measurement(exam / "inbox", rid)
        validate(np.abs(orig.sum(-1) - y).max() <= 1, "El original está fuera de la banda")
        for seed in SEEDS:
            for method in METHODS:
                label = f"{rid}-{seed}-{method}"
                x = {k: load(recon, older, rid, seed, method, k) for k in OLD}
                with np.load(outputs / (label + ".npz"), allow_pickle=False) as z:
                    x.update({k: z[k] for k in NEW})
                p = blocks(x["native"]).astype(np.int64)
                b, v = {}, {}
                for stage in (*OLD, *NEW):
                    if stage in NEW:
                        validate(digest(x[stage]) == locked[label][stage], "Salida cambiada")
                    q = blocks(x[stage]).astype(np.float64 if stage == "continuous" else np.int64)
                    stats, b[stage], v[stage] = fields(orig, p, q, y, stage)
                    if stage in OLD:
                        expected = control.pop((rid, seed, method, stage))
                        validate(abs(expected - stats["mse"]) < 1e-9, "No se reprodujo el control")
                    result.append(dict(id=rid, scene=meta[rid]["name"], group=meta[rid]["group"],
                                       seed=seed, method=method, stage=stage, **stats))
                validate(np.array_equal(b["common"], b["down"]), "Desempates distintos en riesgo")
                for tag in ("certified", "projected", "balanced", "hybrid", "native"):
                    validate((b["common"] <= b[tag]).all(), "Otro método mejora el límite")
                validate((b["balanced"] <= b["projected"]).all(), "Falló la comparación por orden")
                validate(not (v["hybrid"] & (~v["common"] | ~v["certified"])).any(),
                         "La híbrida dejó pasar una corrección segura disponible")
        print(i + 1, "/", len(names), "escenas", flush=True)
    validate(not control, "Controles sin recuperar")
    as_rows(out, result)
    save(out / "summary.json", summarize(result, sha(out / "cases.csv")))

def summarize(rows, digest_csv):
    groups = {r["id"]: r["group"] for r in rows}
    shots = {(r["id"], int(r["seed"]), r["method"], r["stage"]): r for r in rows}
    validate(len(shots) == len(rows) == 20 * 2 * 13 * 8, "Número de resultados distinto")
    result = dict(protocol="R37", known_inputs=True, draws=DRAWS, seed=SEED,
                  sha256_cases=digest_csv, rows=len(rows), samples={})
    for subset, strata in (("photos", GROUPS[:3]), ("charts", GROUPS[3:])):
        names = [rid for g in strata for rid in sorted(groups) if groups[rid] == g]
        sizes = [sum(groups[i] == g for i in names) for g in strata]
        validate(sizes == ([8, 4, 4] if subset == "photos" else [4]), "Estratos diferentes")
        rng = np.random.default_rng(SEED)
        weights = np.hstack([rng.multinomial(n, np.repeat(1/n, n), size=DRAWS)
                             for n in sizes]).astype(float)
        records = {}
        for m in METHODS:
            sample = dict(metrics={}, paired={})
            means = {}
            for k in (*OLD, *NEW):
                sel = [shots[i, s, m, k] for i in names for s in SEEDS]
                a = np.array([float(row["mse"]) for row in sel]).reshape(len(names), len(SEEDS))
                means[k] = a.mean(axis=1)
                z = {field: sum(int(row[field]) for row in sel) for field in STATS[1:] + ("groups",)}
                g = z["groups"]
                z["mse"] = float(means[k].mean())
                z["wrong_pct"] = 100 * z["wrong"] / g
                z["gain_floor_mse"] = (sum(int(r["guaranteed"]) for r in sel)/(4*g)
                                       if k != "continuous" else None)
                sample["metrics"][k] = z
            for candidate, control in CONTRASTS:
                u, v = means[candidate], means[control]
                top, bot = weights @ u, weights @ v
                check = bot > 0
                pct = 100 * (1 - top[check] / bot[check])
                d = np.percentile((top - bot)/len(names), [2.5, 97.5])
                ci = np.percentile(pct, [2.5, 97.5]).tolist() if pct.size else None
                sample["paired"][candidate + "-" + control] = dict(
                    n=len(names), wins=int((u<v).sum()), ties=int((u==v).sum()),
                    losses=int((u>v).sum()), mse_diff=float((u-v).mean()), mse_diff_ci=d.tolist(),
                    pct=float(100*(1-u.mean()/v.mean())) if v.mean() else None,
                    pct_ci=ci, undefined_draws=int((~check).sum()))
            records[m] = sample
        result["samples"][subset] = records
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--tables", type=Path, help="Revisar el resumen desde cases.csv")
    for k in ("exam", "recon", "outputs", "out"):
        cli.add_argument("--"+k, type=Path)
    a = cli.parse_args()
    if a.tables:
        with (a.tables / "cases.csv").open(encoding="utf8") as f:
            data = list(csv.DictReader(f))
        print(json.dumps(summarize(data, sha(a.tables / "cases.csv")), indent=2))
    elif all((a.exam, a.recon, a.outputs, a.out)):
        evaluate(a.exam, a.recon, a.outputs, a.out)
    else:
        cli.error("Elige --tables o los cuatro directorios de la evaluación")
