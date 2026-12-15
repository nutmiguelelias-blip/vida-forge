"""Calificación posterior al cierre de G31. Una escena sigue siendo una observación."""
from collections import Counter
import csv
from functools import lru_cache
from time import perf_counter

import numpy as np

from scripts.window_exam import verify_exam
from scripts.window_input import SEEDS, queue, measurement, save, read, sha
from scripts.small_channel import (SCHEMES, require, fingerprint, destination, check_messages,
                                   read_message, base_record, read_rgb)
from vida_forge.windows import blocks
from vida_forge.small_channel import repeated, unpack_indices
from vida_forge.window_policy import constrain

SEED = 311582
DRAWS = 10_000
BITS = 491_520
EXTRA = 149_062
METRICS = ("mse", "mae", "exact", "worse", "better", "different", "violations")
COMPARISONS = (
    ("multi_checked", "mean_edge"), ("multi_checked", "axis_checked"),
    ("multi_checked", "mean"), ("axis_checked", "mean"),
    ("multi_checked", "multi"), ("axis_checked", "axis"),
    ("multi_checked", "mean_random"), ("multi_checked", "mean_minimax"),
    ("guided", "protected"), ("guided", "protected_edge"),
    ("guided", "protected_random"), ("guided", "protected_minimax"),
    ("guided", "multi_checked"),
)


def sse(x, ref):
    return ((blocks(x).astype(np.int64) - blocks(ref))**2).sum(axis=(-2, -1))


def measures(x, baseline, ref, y):
    loss = sse(x, ref)
    delta = loss - sse(baseline, ref)
    bad = np.abs(blocks(x).sum(-1, dtype=np.int64) - y) > 1
    changed = (blocks(x) != blocks(baseline)).any(axis=(-2, -1))
    return dict(mse=float(loss.mean() / 12), mae=float(np.abs(x.astype(float) - ref).mean()),
                exact=float((loss == 0).mean()), worse=float((delta > 0).mean()),
                better=float((delta < 0).mean()), different=float(changed.mean()),
                violations=float(bad.mean()), max_increase=int(delta.max()))


@lru_cache(maxsize=10)
def samples(groups):
    rng = np.random.default_rng(SEED)
    idx = []
    for g in sorted(set(groups)):
        members = np.flatnonzero(np.asarray(groups) == g)
        idx.append(rng.choice(members, size=(DRAWS, len(members))))
    return np.hstack(idx)


def interval(value, draws):
    lo, hi = np.quantile(draws, [.025, .975])
    return dict(mean=float(value), lo=float(lo), hi=float(hi))


def compare(a, b, groups):
    idx = samples(tuple(groups))
    da, db = a[idx].mean(axis=1), b[idx].mean(axis=1)
    change = interval((a - b).mean(), da - db)
    reduction = None
    if np.all(db > 0):
        reduction = interval(100 * (1 - a.mean() / b.mean()), 100 * (1 - da / db))
    return dict(candidate=float(a.mean()), control=float(b.mean()), delta=change,
                reduction_pct=reduction, less=int((a < b).sum()), ties=int((a == b).sum()),
                more=int((a > b).sum()), scenes=len(groups))


def report(rows, scene_map):
    """No agregar dos semillas como si fueran dos originales."""
    cells = {}
    methods = {"mean", "mean_edge", "mean_random", "mean_minimax", *SCHEMES,
               "protected", "protected_edge", "protected_random", "protected_minimax", "guided"}
    for row in rows:
        label = row["id"], row["stage"]
        require(row["stage"] in methods and row["id"] in scene_map, "Fila inesperada")
        require(row["group"] == scene_map[row["id"]]["group"], "Procedencia inconsistente")
        cell = cells.setdefault(label, {})
        require(row["seed"] not in cell, "Fila duplicada")
        cell[row["seed"]] = row
    groups = Counter(s["group"] for s in scene_map.values())
    require(groups == Counter(gb82=8, bowl=4, seashell=4, synthetic=4), "Muestra incorrecta")
    for rid in scene_map:
        for method in methods:
            seeds = set(SEEDS) if method.startswith("protected") or method == "guided" else {0}
            require(set(cells.get((rid, method), {})) == seeds, "Faltan semillas")

    def group_result(ids):
        groups = tuple(scene_map[r]["group"] for r in ids)
        panels = {}
        for method in sorted(methods):
            panels[method] = {
                metric: np.array([np.mean([float(row[metric]) for row in cells[r, method].values()])
                                  for r in ids]) for metric in METRICS
            }
        means = {tag: {m: float(vals[m].mean()) for m in METRICS} for tag, vals in panels.items()}
        comparisons = {a+"-"+b: {m: compare(panels[a][m], panels[b][m], groups)
                                  for m in ("mse", "mae", "exact")}
                       for a, b in COMPARISONS}
        return dict(n=len(ids), means=means, paired=comparisons)

    results = {}
    for source in ("photos", "gb82", "bowl", "seashell", "synthetic"):
        ids = [key for key, scene in sorted(scene_map.items())
               if scene["group"] == source or (source == "photos" and scene["group"] != "synthetic")]
        results[source] = group_result(ids)
    return results


def grade(exam, messages, recon, predictions, out, lock):
    t = perf_counter()
    path = destination(out, "summary.json")
    require(sha(predictions / "predictions.json") == lock, "Predicciones modificadas")
    closing = read(predictions / "predictions.json")
    require(closing["protocol"] == "G31" and closing["spec"] == fingerprint(), "Reglas distintas")
    inbox = exam / "inbox"
    receipt = check_messages(inbox, messages, closing["receipt"])
    require(sha(exam / "commitment.json") == receipt["source"], "Examen distinto")
    info = verify_exam(exam)["scenes"]
    saved = base_record(inbox, recon, closing["carrier"])
    outputs = closing["predictions"]
    names, rows, codes = queue(inbox), [], {}
    expected = {r+"-"+k+".npy" for r in names for k in SCHEMES} | {
        f"{r}-guided-{s}.npy" for r in names for s in SEEDS}
    require(set(outputs) == expected, "Lista de predicciones no válida")
    for rid in names:
        ref = np.load(exam / "vault" / (rid + ".npy"), allow_pickle=False)
        y = measurement(inbox, rid)
        control = constrain(repeated(y), y)

        def add(tag, seed, x, before, cost=EXTRA):
            vals = measures(x, before, ref, y)
            require(not vals["violations"], "Una salida incumple la primera lectura")
            if tag in ("multi_checked", "axis_checked"):
                require(vals["max_increase"] <= 0, "Daño en el canal con protección")
            rows.append(dict(id=rid, scene=info[rid]["name"], group=info[rid]["group"],
                             stage=tag, seed=seed, bits=BITS + cost, **vals))

        def prior(method, stage, seed):
            return read_rgb(recon, saved, f"{rid}/{seed}/{method}-{stage}.npy")

        for stage in ("projected", "edge", "random", "minimax"):
            versions = [prior("nearest", stage, s) for s in SEEDS]
            require(np.array_equal(*versions), "El control cambió entre semillas")
            if stage == "projected":
                require(np.array_equal(versions[0], control), "Las medias no coinciden")
                add("mean", 0, control, control, 0)
            else:
                add("mean_" + stage, 0, versions[0], control)
        codes[rid] = {}
        for tag in SCHEMES:
            data = read_message(messages, receipt, rid, tag)
            idx = unpack_indices(data, (128, 128))
            codes[rid][tag] = dict(zero=int((idx == 0).sum()), symbols=len(np.unique(idx)))
            arr = read_rgb(predictions, outputs, rid + "-" + tag + ".npy")
            add(tag, 0, arr, control)
        for seed in SEEDS:
            before = prior("protected", "projected", seed)
            add("protected", seed, before, before, 0)
            for stage in ("edge", "random", "minimax"):
                add("protected_" + stage, seed, prior("protected", stage, seed), before)
            result = read_rgb(predictions, outputs, f"{rid}-guided-{seed}.npy")
            add("guided", seed, result, before)

    result = report(rows, info)
    csv_path = out / "rows.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    sender, receiver = read(messages / "timing-sender.json"), read(predictions / "timing-receiver.json")
    costs = dict(sender_seconds=sender, receiver_seconds=receiver,
                 grading_seconds=perf_counter() - t)
    save(out / "costs.json", costs)
    save(path, dict(protocol="G31", lock=lock, csv=sha(csv_path), count=len(rows),
                    bootstrap_seed=SEED, draws=DRAWS, sets=result, codes=codes))
    print(len(rows), "filas, SHA-256", sha(path))
