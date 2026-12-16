"""Cerrar R38 sobre las mismas lecturas y propuestas conocidas, sin referencias."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter
import numpy as np
from scripts.rounding_decisions import (CODE, METHODS, ROOT, SEEDS, WINDOW, digest, load,
                                        measurement, original_predictions, queue, read,
                                        save, sha, validate)
from vida_forge.safe_band import inside_band
from vida_forge.windows import blocks, image


SOURCES = (*CODE, "scripts/band_decisions.py", "vida_forge/safe_band.py")
TARGET = ROOT / "results/rounding-band"
TAGS = ("forced", "prudent")


def commit(inbox, recon, out):
    validate(not out.resolve().is_relative_to(ROOT), "Usa otra carpeta para las salidas")
    assignments = original_predictions(recon)
    y_hash = sha(inbox / "index.json")
    validate(y_hash == read(WINDOW / "commitment.json")["inbox"], "Sensor distinto")
    code = {f: sha(ROOT / f) for f in SOURCES}
    out.mkdir(parents=True, exist_ok=False)
    times, locks = [], {}
    for i, rid in enumerate(queue(inbox)):
        y = measurement(inbox, rid)
        for seed in SEEDS:
            for method in METHODS:
                name = f"{rid}-{seed}-{method}"
                x = load(recon, assignments, rid, seed, method, "native")
                start = perf_counter()
                pair = inside_band(blocks(x), y)
                seconds = perf_counter() - start
                choices = {stage: image(getattr(pair, stage).values) for stage in TAGS}
                locks[name] = {stage: digest(z) for stage, z in choices.items()}
                np.savez(out / (name + ".npz"), **choices)
                times.append(dict(id=rid, seed=seed, method=method, seconds=seconds))
        print(i+1, "/", 20, flush=True)
    validate(code == {f: sha(ROOT / f) for f in SOURCES}, "Cambió el programa")
    save(out / "times.json", times)
    save(out / "lock.json", dict(code=code, plan=sha(TARGET / "prediction.md"),
                                g28=sha(WINDOW / "outputs.json"), inbox=y_hash, outputs=locks))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for key in ("inbox", "recon", "out"):
        parser.add_argument("--" + key, required=True, type=Path)
    a = parser.parse_args()
    commit(a.inbox, a.recon, a.out)
