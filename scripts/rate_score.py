"""G32. Verifica los cierres y publica filas sin imágenes de referencia."""
from collections import defaultdict
from time import perf_counter

import numpy as np

from scripts.window_exam import verify_exam
from scripts.window_input import SEEDS, queue, measurement, sha, read, save
from scripts.small_channel import require, destination, base_record, read_rgb
from scripts.small_report import measures
from scripts.rate_run import (SCHEMES, SEED_BRANCHES, tag, receipt_record, message, spec, expected,
                              calibration)
from scripts.rate_summary import METRICS, write_rows, analyze
from vida_forge import rates as rr
from vida_forge.windows import blocks
from vida_forge.window_policy import constrain
from vida_forge.small_channel import repeated
from vida_forge.rate16 import grouped_indices


def pixel_checks(x, original):
    # Repetir el cálculo como matriz de píxeles y como lista de bloques RGB.
    loss = np.square(x.astype(np.int64)-original)
    return int(loss.sum()), loss.reshape(128, 2, 128, 2, 3).sum(axis=(1, 3, 4))


def merge(rows):
    data = defaultdict(list)
    for item in rows:
        data[item["id"], item["branch"], item["family"], item["b"]].append(item)
    averaged = []
    for (rid, branch, family, b), items in sorted(data.items()):
        seeds = (0,) if branch == "mean" else SEEDS
        require(sorted(x["seed"] for x in items) == sorted(seeds), "Semillas incompletas")
        vals = {m: float(np.mean([x[m] for x in items])) for m in METRICS}
        record = items[0]
        averaged.append(dict(id=rid, scene=record["scene"], group=record["group"],
                             branch=branch, family=family, b=b, seeds=len(seeds), **vals))
    return averaged


def label_check(incoming, alpha):
    binary = rr.read_indices(incoming["ideal",1], "ideal", 1, alpha)[1]
    packet = rr.read_indices(incoming["packet",1], "packet", 1, alpha)[1]
    misses = binary & ~packet
    lost = misses.ravel()[grouped_indices(binary.size)].sum(axis=1)
    require(int(lost.max()) <= 1 and not (packet & ~binary).any(), "Paquete con activaciones indebidas")
    for family in ("sparse", "group"):
        require(incoming["field",9] == incoming[family,9], "Cambió el paquete común de nueve bits")
    return dict(ideal_ones=int(binary.sum()), packet_ones=int(packet.sum()),
                lost_ones=int(misses.sum()), exact_masks=int((lost == 0).sum()),
                max_dropped=int(lost.max()))


def score(exam, messages, recon, dest, small, out, lock, small_lock):
    start = perf_counter()
    report = destination(out, "checks.json")
    inbox = exam / "inbox"
    require(sha(dest / "predictions.json") == lock and sha(small / "predictions.json") == small_lock,
            "Cierre de G31 o G32 inválido")
    log, old = read(dest / "predictions.json"), read(small / "predictions.json")
    require(log["protocol"] == "G32" and old["protocol"] == "G31"
            and log["spec"] == spec() and log["carrier"] == old["carrier"], "No son los mismos controles")
    body = receipt_record(inbox, messages, log["receipt"])
    require(sha(exam / "commitment.json") == body["source"], "Examen distinto")
    record = verify_exam(exam)["scenes"]
    base = base_record(inbox, recon, log["carrier"])
    names, alpha = queue(inbox), calibration()
    require(set(log["predictions"]) == set.union(*(expected(n) for n in names)), "Cierre incompleto")
    rows, packets = [], {}
    checked_nine = 0
    for i, rid in enumerate(names):
        ref = np.load(exam / "vault" / (rid+".npy"), allow_pickle=False)
        y = measurement(inbox, rid)
        inbound = {m:message(messages, body, rid, *m) for m in SCHEMES}
        packets[rid] = label_check(inbound, alpha)
        for branch, seed in SEED_BRANCHES:
            prefix = "nearest" if branch == "mean" else "protected"
            primary = SEEDS[0] if branch == "mean" else seed

            def reference(name):
                return read_rgb(recon, base, f"{rid}/{primary}/{prefix}-{name}.npy")

            before, fixed = reference("projected"), reference("edge")
            if branch == "mean":
                require(np.array_equal(before, constrain(repeated(y), y)), "La media cambió")
            heritage = (rid+"-multi_checked.npy" if branch == "mean" else f"{rid}-guided-{seed}.npy")
            nine = read_rgb(small, old["predictions"], heritage)
            current = {}
            for family, b in rr.ALL:
                if family in ("none", "fixed"):
                    x = before if family == "none" else fixed
                else:
                    filename = f"{rid}/{branch}-{seed}-{tag(family, b)}.npy"
                    x = read_rgb(dest, log["predictions"], filename)
                if family == "field" and b in (2,3) or family in ("packet", "ideal"):
                    current[family,b] = x
                if (family,b) in rr.CANDIDATES and b == 9:
                    require(np.array_equal(nine, x), "La reconstrucción a nueve bits difiere de G31")
                    checked_nine += 1
                vals = measures(x, before, ref, y)
                total, loss = pixel_checks(x, ref)
                require(total/x.size == vals["mse"] and (loss == 0).mean() == vals["exact"],
                        "Métricas incoherentes")
                require(vals["violations"] == 0, "Se perdió la primera medición")
                if branch == "mean":
                    require(vals["max_increase"] <= 0, "El filtro causó daño")
                if family == "matched":
                    # Los bordes de presupuesto reducido son prefijos del control fijo.
                    require(np.all((blocks(x) == blocks(before)).all(axis=(-1, -2)) |
                                   (blocks(x) == blocks(fixed)).all(axis=(-1, -2))),
                            "La máscara de menor coste no anida en el control")
                rows.append(dict(id=rid, scene=record[rid]["name"], group=record[rid]["group"],
                                 branch=branch, seed=seed, family=family, b=b,
                                 total_bits=rr.budget(family,b)["total_bits"], **vals))
            if branch == "mean":
                require(np.array_equal(current["field",2], before), "Control constante alterado")
                require(np.array_equal(current["field",3], current["ideal",1]),
                        "El bit ideal difiere del campo de dos símbolos")
                require(np.all(pixel_checks(current["ideal",1], ref)[1]
                               <= pixel_checks(current["packet",1], ref)[1]), "Daño inesperado del bit ideal")
        print("Calificación G32", i+1, "/", len(names), flush=True)

    merged = merge(rows)
    require((len(rows), len(merged), checked_nine) == (2340, 1560, 180), "Tamaño del ensayo incorrecto")
    write_rows(out / "rows.csv", rows)
    write_rows(out / "scenes.csv", merged)
    write_rows(out / "budget.csv", [dict(family=f, b=b, **rr.budget(f,b)) for f,b in rr.ALL])
    analyze(out / "scenes.csv", out)
    save(out / "costs.json", dict(shared_encoder_seconds=read(messages / "encoder-times.json"),
                                   receiver_seconds=read(dest / "decoder-times.json"),
                                   grading_seconds=perf_counter()-start))
    save(report, dict(protocol="G32", source=body["source"], carrier=log["carrier"],
                      predictions=lock, supplemental=small_lock, recomputed=len(rows),
                      aggregated=len(merged), matching_nine=checked_nine, binary=packets,
                      hashes={p:sha(out / p) for p in ("rows.csv", "scenes.csv", "budget.csv",
                             "summary.json", "contrasts.csv", "costs.json")}))
    print(len(rows), "resultados · SHA-256", sha(report))
