"""Resumen pareado por escena. La colección histórica se informa como un caso."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
import json

import numpy as np

METHODS = ("A", "B", "C", "D0", "D", "E")
PAIRS = (("C", "E"), ("B", "E"), ("C", "B"), ("D", "D0"), ("D", "E"), ("E", "A"))
SEED = 418293
RESAMPLES = 10000
FIELDS = ("mae", "psnr", "ssim", "error_rate", "damage", "repairs", "measurement_mae",
          "risk", "coverage", "risk_at_80", "brier", "ece", "bit_mi", "bit_coverage",
          "bit_risk", "cer", "reference_cer", "edge_shift_px", "chroma_error", "changed",
          "hf_excess", "contrast_loss", "halo_excess", "accepted_wrong")
DELTAS = ("mae", "psnr", "ssim", "damage", "repairs", "brier", "risk_at_80", "error_rate")


def paired(differences):
    d = np.asarray(differences, dtype=float)
    if len(d) == 0 or not np.isfinite(d).all():
        raise ValueError("Se requieren pares finitos de escenas")
    bounds = [None, None]
    if len(d) > 1:
        rng = np.random.default_rng(SEED)
        indices = rng.integers(0, len(d), (RESAMPLES, len(d)))
        bounds = np.quantile(d[indices].mean(axis=1), [.025, .975]).tolist()
    return dict(delta=float(d.mean()), lo=bounds[0], hi=bounds[1],
                below=int((d < 0).sum()), above=int((d > 0).sum()), n=len(d))


def average(values):
    numbers = [x for x in values if x is not None]
    return float(np.mean(numbers)) if numbers else None


def aggregate(rows):
    by_case = defaultdict(dict)
    for r in rows:
        key = (r["scene"], r["kind"])
        if r["method"] in by_case[key]:
            raise ValueError("Se repitió un método en una observación")
        by_case[key][r["method"]] = r
    scenes = sorted({s for s, _ in by_case})
    kinds = sorted({k for _, k in by_case})
    if (len(by_case) != len(scenes)*len(kinds)
            or any(set(case) != set(METHODS) for case in by_case.values())):
        raise ValueError("Faltan observaciones o parejas")
    means, comparisons = {}, {}
    for method in METHODS:
        values = [case[method] for case in by_case.values()]
        means[method] = {f:average(r.get(f) for r in values) for f in FIELDS if f in values[0]}
        # Cada imagen tiene las mismas dimensiones. El riesgo se calcula sobre todos los aceptados.
        kept = sum(r["coverage"] for r in values)
        means[method]["pooled_risk"] = sum(r["accepted_wrong"] for r in values)/kept if kept else None
    for lhs, rhs in PAIRS:
        contrasts = {}
        for field in DELTAS:
            if any(case[m].get(field) is None for case in by_case.values() for m in (lhs, rhs)):
                continue
            contrasts[field] = paired([np.mean([by_case[s, k][lhs][field]-by_case[s, k][rhs][field]
                                                 for k in kinds]) for s in scenes])
        comparisons[lhs+"-"+rhs] = contrasts
    return dict(scenes=len(scenes), count=len(by_case), averages=means, paired=comparisons)


def summarize(report):
    result = {}
    for source in sorted({r["source"] for r in report["rows"]}):
        rows = [r for r in report["rows"] if r["source"] == source]
        kinds = sorted({r["kind"] for r in rows})
        data = aggregate(rows)
        data["by_kind"] = {kind:{m:average(r["mae"] for r in rows
                                              if r["kind"] == kind and r["method"] == m)
                                  for m in METHODS} for kind in kinds}
        result[source] = data
    twins = {}
    for label in METHODS:
        chosen = [r for r in report["twins"] if r["method"] == label]
        if chosen:
            twins[label] = {name:average(row[name] for row in chosen) for name in
                            ("pair_mse", "excess", "certified_abstention",
                             "empirical_abstention", "measurement_mae")}
    costs = report["costs"]
    compute = {k:sum(r[k] for r in costs) for k in ("shared_seconds", "global_seconds", "local_seconds")}
    compute.update(local_proposals=sum(len(r["local_history"])-1 for r in costs),
                   local_accepted=sum(step["accepted"] for r in costs for step in r["local_history"]),
                   global_proposals=sum(len(r["global_history"])-1 for r in costs),
                   global_swaps=sum(r["global_index"] != 2 for r in costs))
    return dict(**{key:report[key] for key in ("config", "commitment", "predictions_sha256", "models",
                "sampled_rss_bytes", "last_prediction_session_s", "last_grade_session_s")},
                bootstrap=dict(seed=SEED, resamples=RESAMPLES, unit="scene", percentiles=[.025, .975]),
                compute=compute, sources=result, twins=twins)


def export(report, dest):
    dest.mkdir(parents=True, exist_ok=True)
    summary = summarize(report)
    (dest/"summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    for key in ("rows", "twins", "costs"):
        items = report[key]
        if not items:
            continue
        if key == "costs":
            items = [{k:v for k, v in item.items() if k not in ("order", "global_history", "local_history")}
                     | {"attempts":len(item["local_history"])-1,
                        "accepted":sum(s["accepted"] for s in item["local_history"])} for item in items]
        fields = list(dict.fromkeys(k for row in items for k in row))
        with (dest/(key+".csv")).open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fields, lineterminator="\n")
            writer.writeheader()
            for r in items:
                writer.writerow({k:format(v, ".10g") if isinstance(v, float) else v for k,v in r.items()})
    for key, source in summary["sources"].items():
        print(key, source["scenes"], "MAE", {k:round(v["mae"], 6) for k,v in source["averages"].items()})
        print("C-E", source["paired"]["C-E"]["mae"], "D-D0", source["paired"]["D-D0"]["damage"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    export(json.loads((args.run/"report.json").read_text(encoding="utf-8")), args.out)
