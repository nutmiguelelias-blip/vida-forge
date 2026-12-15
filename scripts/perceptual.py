"""Evaluación complementaria LPIPS-Squeeze. Solo se ejecuta después del cierre."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
import urllib.request

import numpy as np
import psutil
import torch

from scripts.exam import check_lock, tasks, read
from scripts.summary import paired, METHODS

URL = "https://download.pytorch.org/models/squeezenet1_1-b8a52dc0.pth"
NETWORK = "b8a52dc049b60e4b6ab68ad0df457362afab8b6304b2febdc1650a5dab4d7e7b"
LINEAR = "4a5350f23600cb79923ce65bb07cbf57dca461329894153e05a1346bd531cf76"


def load_metric(cache, download=False):
    import lpips
    from importlib.metadata import version
    if version("lpips") != "0.1.4":
        raise ValueError("Se requiere lpips 0.1.4")
    checkpoint = cache/"hub"/"checkpoints"/URL.split("/")[-1]
    if download and not checkpoint.exists():
        checkpoint.parent.mkdir(exist_ok=True, parents=True)
        with urllib.request.urlopen(URL, timeout=60) as r:
            raw = r.read(6_000_000)
        if sha256(raw).hexdigest() != NETWORK:
            raise ValueError("Descarga inesperada")
        checkpoint.write_bytes(raw)
    linear = Path(lpips.__file__).parent/"weights/v0.1/squeeze.pth"
    for file, expected in [(checkpoint, NETWORK), (linear, LINEAR)]:
        if sha256(file.read_bytes()).hexdigest() != expected:
            raise ValueError("Huella inválida")
    torch.hub.set_dir(str(cache/"hub"))
    return lpips.LPIPS(net="squeeze", version="0.1", pretrained=True,
                       model_path=str(linear), verbose=False).cpu().eval()


@torch.inference_mode()
def distances(metric, ref, images):
    x = torch.from_numpy(np.stack(images)).permute(0, 3, 1, 2).contiguous()
    y = torch.from_numpy(np.array(ref, copy=True)).permute(2, 0, 1).unsqueeze(0)
    # LPIPS normaliza de [0,1] a [-1,1] con esta opción.
    d = metric(y.expand_as(x), x, normalize=True).flatten()
    if not torch.isfinite(d).all():
        raise ArithmeticError("LPIPS no finito")
    return d.tolist()


def run(args):
    torch.set_num_threads(1)
    start = perf_counter()
    check_lock(args.run)
    metric = load_metric(args.cache, args.download)
    scene_rows = []
    for row in tasks(args.data, read(args.run/"vault/key.json")):
        identity, scene, source, ref, key, obs, p = row
        if source == "twins":
            continue
        with np.load(args.run/"predictions"/(identity+".npz"), allow_pickle=False) as batch:
            scores = distances(metric, ref, [batch[name] for name in METHODS])
        scene_rows.append(dict(scene=scene, source=source, kind=p["kind"], **dict(zip(METHODS, scores))))
        if len(scene_rows) % 40 == 0:
            print(len(scene_rows), flush=True)
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out/"perceptual.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, list(scene_rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(scene_rows)
    sources = {}
    for group in sorted({r["source"] for r in scene_rows}):
        rows = [r for r in scene_rows if r["source"] == group]
        by_scene = {s:[r for r in rows if r["scene"] == s] for s in sorted({r["scene"] for r in rows})}
        means = {k:float(np.mean([r[k] for r in rows])) for k in METHODS}
        differences = {}
        for a, b in [("D","D0"), ("C","E"), ("D","E")]:
            differences[a+"-"+b] = paired([np.mean([r[a]-r[b] for r in items])
                                             for items in by_scene.values()])
        sources[group] = dict(means=means, paired=differences)
        print(group, means, flush=True)
    report = dict(post_hoc=True, name="LPIPS-Squeeze", version="0.1", package="lpips==0.1.4",
                  url=URL, network_sha256=NETWORK, linear_sha256=LINEAR, device="cpu", threads=1,
                  sources=sources, seconds=perf_counter()-start)
    (args.out/"perceptual.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for option in ("run", "data", "cache", "out"):
        parser.add_argument("--"+option, type=Path, required=True)
    parser.add_argument("--download", action="store_true")
    if hasattr(psutil, "BELOW_NORMAL_PRIORITY_CLASS"):
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    run(parser.parse_args())
