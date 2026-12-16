"""Calificación de R38 con un evaluador del daño distinto del decisor."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import json
import numpy as np

from scripts.band_decisions import (SOURCES, METHODS, ROOT, SEEDS, WINDOW, TAGS, TARGET,
                                    digest, load, measurement, original_predictions, queue,
                                    read, save, sha, validate)
from review.safe_scores import fields, as_rows, DRAWS, SEED, GROUPS
from vida_forge.windows import blocks


EARLIER = ROOT / "results/rounding-safe"
COMPARED = ("native", "projected", "certified", "common", "hybrid")


def csv_rows(path):
    with path.open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def read_choices(folder, name, records):
    with np.load(folder / (name + ".npz"), allow_pickle=False) as z:
        outputs = {k: z[k] for k in records[name]}
    for k, x in outputs.items():
        validate(x.shape == (256, 256, 3) and x.dtype == np.uint8 and
                 digest(x) == records[name][k], "Registro alterado")
    return outputs


def evaluate(exam, recon, prior, outputs, out):
    validate(not out.resolve().is_relative_to(ROOT), "Elige una salida fuera del repositorio")
    out.mkdir(exist_ok=False, parents=True)
    registration = read(outputs / "lock.json")
    validate(sha(outputs / "lock.json") == sha(TARGET / "lock.json") and
             sha(prior / "lock.json") == sha(EARLIER / "lock.json"), "Cierre modificado")
    validate(registration["plan"] == sha(TARGET / "prediction.md") and
             {f: sha(ROOT / f) for f in SOURCES} == registration["code"], "Código cambiado")
    validate(registration["g28"] == sha(WINDOW / "outputs.json") and
             registration["inbox"] == sha(exam / "inbox/index.json"), "Cambió la primera lectura")
    old = original_predictions(recon)
    r37 = read(prior / "lock.json")["outputs"]
    new = registration["outputs"]
    ids = queue(exam / "inbox")
    validate(set(new) == set(r37) == {f"{x}-{s}-{m}" for x in ids for s in SEEDS for m in METHODS},
             "Falta alguna propuesta")
    for label in new:
        validate(tuple(new[label]) == TAGS, "Orden de variantes inesperado")
        read_choices(outputs, label, new)
    # Fuentes conocidas de G28. El decisor no tiene esta ruta.
    reference = read(WINDOW / "tables/evaluation.json")["scene_map"]
    values = []
    for i, rid in enumerate(ids):
        source = exam / "vault" / (rid + ".npy")
        validate(sha(source) == reference[rid]["reference"], "Cambió la referencia")
        x = blocks(np.load(source, allow_pickle=False)).astype(np.int64)
        y = measurement(exam / "inbox", rid)
        validate(np.max(abs(x.sum(-1)-y)) <= 1, "Referencia fuera de la banda")
        for seed in SEEDS:
            for method in METHODS:
                label = f"{rid}-{seed}-{method}"
                p = blocks(load(recon, old, rid, seed, method, "native")).astype(np.int64)
                before = read_choices(prior, label, r37)
                qs = read_choices(outputs, label, new)
                previous = blocks(before["hybrid"]).astype(np.int64)
                was_wrong = np.abs(previous.sum(-1)-y) > 1
                bound, bad = {}, {}
                for k in TAGS:
                    q = blocks(qs[k]).astype(np.int64)
                    stats, bound[k], bad[k] = fields(x, p, q, y, "projected" if k=="forced" else "certified")
                    unchanged = int((q == previous).all(-1).sum())
                    values.append(dict(id=rid, scene=reference[rid]["name"],
                                       group=reference[rid]["group"], seed=seed, method=method,
                                       stage=k, **stats, same_hybrid=unchanged,
                                       new_matches=int((was_wrong & ~bad[k]).sum()),
                                       lost_matches=int((~was_wrong & bad[k]).sum())))
                validate(not bad["forced"].any(), "La salida obligatoria incumplió una lectura")
                validate(np.array_equal(bad["prudent"], bound["forced"] > 0),
                         "La evaluación independiente contradice la regla prudente")
                validate(not (bad["prudent"] & ~was_wrong).any(),
                         "Se dejó de respetar una lectura que la híbrida podía satisfacer")
                needed = np.where(bad["prudent"][..., None], blocks(before["common"]),
                                  blocks(qs["forced"]))
                validate(np.array_equal(needed, blocks(qs["prudent"])), "Se alteró la abstención")
        print(i+1, "/", len(ids), flush=True)
    as_rows(out, values)
    save(out / "summary.json", summarize(out))


def summarize(source):
    prior = EARLIER / "cases.csv"
    validate(sha(prior) == read(EARLIER / "summary.json")["sha256_cases"], "Cambió R37")
    rows = [r for r in csv_rows(prior) if r["stage"] in COMPARED]
    rows.extend(csv_rows(source / "cases.csv"))
    db = {(r["id"], r["method"], int(r["seed"]), r["stage"]): r for r in rows}
    validate(len(db) == len(rows) == 20*13*2*7, "Filas faltantes o repetidas")
    groups = {r["id"]: r["group"] for r in rows}
    report = dict(protocol="R38", known_inputs=True, draws=DRAWS, seed=SEED,
                  sha256_cases=sha(source/"cases.csv"), prior_cases=sha(prior), samples={})
    totals = ("groups", "changed", "wrong", "increased", "pixel_harm", "exact",
              "same_hybrid", "new_matches", "lost_matches")
    for pop, strata in (("photos", GROUPS[:3]), ("charts", GROUPS[3:])):
        names = [i for g in strata for i in sorted(groups) if groups[i] == g]
        sizes = [sum(groups[i] == g for i in names) for g in strata]
        validate(sizes == ([8, 4, 4] if pop=="photos" else [4]), "Lote inesperado")
        rng = np.random.default_rng(SEED)
        weights = np.hstack([rng.multinomial(n, np.repeat(1/n, n), size=DRAWS)
                             for n in sizes]).astype(float)
        records = {}
        for method in METHODS:
            sample = dict(metrics={}, paired={})
            avg, error = {}, {}
            for k in (*COMPARED, *TAGS):
                sel = [db[i, method, seed, k] for i in names for seed in SEEDS]
                d = {a: sum(int(r[a]) for r in sel) for a in totals if a in sel[0]}
                def by_scene(key):
                    return np.array([float(row[key]) for row in sel]).reshape(len(names), 2).mean(1)
                avg[k] = by_scene("mse")
                error[k] = 100 * by_scene("wrong") / by_scene("groups")
                d["mse"] = float(avg[k].mean())
                d["wrong_pct"] = float(error[k].mean())
                d["gain_floor_mse"] = sum(int(r["guaranteed"]) for r in sel) / (4*d["groups"])
                sample["metrics"][k] = d
            for candidate in TAGS:
                for control in COMPARED:
                    a, b = avg[candidate], avg[control]
                    bottom = weights @ b
                    ok = bottom > 0
                    ratio = 100 * (1 - (weights @ a)[ok] / bottom[ok])
                    less = error[control] - error[candidate]
                    row = dict(wins=int((a<b).sum()), losses=int((a>b).sum()),
                               ties=int((a==b).sum()), undefined_draws=int((~ok).sum()),
                               pct=float(100 * (1 - a.mean()/b.mean())) if b.mean() else None,
                               pct_ci=np.percentile(ratio, [2.5, 97.5]).tolist() if ratio.size else None,
                               fewer_wrong_pp=float(less.mean()),
                               pp_ci=np.percentile((weights @ less)/len(names), [2.5, 97.5]).tolist())
                    sample["paired"][candidate + "-" + control] = row
            records[method] = sample
        report["samples"][pop] = records
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--tables", type=Path)
    for k in ("exam", "recon", "prior", "outputs", "out"):
        cli.add_argument("--"+k, type=Path)
    a = cli.parse_args()
    if a.tables:
        print(json.dumps(summarize(a.tables), indent=2))
    elif all((a.exam, a.recon, a.prior, a.outputs, a.out)):
        evaluate(a.exam, a.recon, a.prior, a.outputs, a.out)
    else:
        cli.error("Elige --tables o indica los cinco directorios")
