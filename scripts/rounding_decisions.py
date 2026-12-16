"""R37. Producir y fijar las cuatro salidas sin leer las referencias de G28."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
import numpy as np

from scripts.window_input import (ROOT, SEEDS, GENERATORS, CONTROLS, queue, sha,
                                  read, measurement, save)
from vida_forge.safe_rounding import alternatives, round_safe
from vida_forge.windows import blocks, image

METHODS = (*GENERATORS, *CONTROLS)
NEW = ("common", "down", "balanced", "hybrid")
WINDOW = ROOT / "results/windows"
PLAN = ROOT / "results/rounding-safe/prediction.md"
CODE = ("vida_forge/safe_rounding.py", "scripts/rounding_decisions.py",
        "vida_forge/window_robust.py", "vida_forge/window_policy.py",
        "vida_forge/windows.py", "scripts/window_input.py")


def validate(ok, message):
    if not ok:
        raise ValueError(message)


def original_predictions(recon):
    p = recon / "output-lock.json"
    validate(sha(p) == sha(WINDOW / "outputs.json"), "Cierre de G28 diferente")
    return read(p)["outputs"]


def load(recon, assignments, rid, seed, method, stage):
    name = f"{rid}/{seed}/{method}-{stage}.npy"
    f = recon / name
    validate(sha(f) == assignments[name], "Cambió una propuesta de G28")
    x = np.load(f, allow_pickle=False)
    expected = np.float64 if stage == "continuous" else np.uint8
    validate(x.shape == (256, 256, 3) and x.dtype == expected, "Propuesta incompatible")
    return x


def digest(x):
    return sha256(x.tobytes()).hexdigest()


def commit(inbox, recon, out):
    validate(not out.resolve().is_relative_to(ROOT), "Elige una salida fuera del repositorio")
    validate(sha(inbox/"index.json") == read(WINDOW/"commitment.json")["inbox"],
             "Índice de observaciones modificado")
    names = queue(inbox)
    assignments = original_predictions(recon)
    code = {k: sha(ROOT/k) for k in CODE}
    inputs = dict(plan=sha(PLAN), inbox=sha(inbox/"index.json"),
                  g28=sha(WINDOW/"outputs.json"), code=code)
    out.mkdir(parents=True, exist_ok=False)
    rows, times = {}, []
    for i, rid in enumerate(names):
        y = measurement(inbox, rid)
        for seed in SEEDS:
            for method in METHODS:
                p = blocks(load(recon, assignments, rid, seed, method, "native"))
                start = perf_counter()
                single = round_safe(p, y)
                seconds = perf_counter() - start
                start = perf_counter()
                new = alternatives(p, y)
                full_seconds = perf_counter() - start
                validate(tuple(new) == NEW and np.array_equal(single.values, new["common"].values),
                         "La vía abreviada difiere")
                label = f"{rid}-{seed}-{method}"
                times.append(dict(id=rid, seed=seed, method=method,
                                  only_common_s=seconds, all_four_s=full_seconds))
                outputs = {k: image(new[k].values) for k in NEW}
                rows[label] = {k: digest(v) for k, v in outputs.items()}
                np.savez(out / (label + ".npz"), **outputs)
        print(i + 1, "/", len(names), len(rows) * len(NEW), flush=True)
    validate({k: sha(ROOT/k) for k in CODE} == code, "Cambió el programa")
    save(out/"times.json", times)
    save(out/"lock.json", dict(**inputs, outputs=rows))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("inbox", "recon", "out"):
        cli.add_argument("--"+key, required=True, type=Path)
    a = cli.parse_args()
    commit(a.inbox, a.recon, a.out)
