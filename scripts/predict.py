"""Reconstrucción ciega. La carpeta de entrada solo contiene observaciones y parámetros."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from time import perf_counter

import numpy as np
import psutil
import torch

from vida_forge.learn import _save_json
from vida_forge.verifier import Verifier, PUBLIC, ambiguity_floor


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def predict(inbox, models, target):
    if (target/"lock.json").exists():
        raise FileExistsError("Esta entrega ya está cerrada")
    target.mkdir(parents=True, exist_ok=True)
    queue = load(inbox/"index.json")
    fingerprint = dict(inputs=digest(inbox/"index.json"),
                       models={name:digest(models/name) for name in
                               ["plain.safetensors", "guard.safetensors", "calibration.npz"]})
    if (target/"state.json").exists() and load(target/"state.json") != fingerprint:
        raise ValueError("Cambiaron los pesos o las entradas durante la reanudación")
    _save_json(target/"state.json", fingerprint)
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    verifier = Verifier(models)
    output = {}
    started = perf_counter()
    process = psutil.Process()
    peak = 0
    for n, (identity, task) in enumerate(queue.items(), 1):
        if not re.fullmatch("[0-9a-f]{24}", identity):
            raise ValueError("Identificador no válido")
        source = inbox/(identity+".npy")
        if digest(source) != task["sha256"] or set(task) != {"params", "sha256"}:
            raise ValueError("Entrada inválida")
        p = task["params"]
        if set(p) - {"kind", "height", "width", "rect", "k", "gain", "quality", "sigma", "length"}:
            raise ValueError("Metadatos no permitidos")
        observation = np.load(source, allow_pickle=False)
        file = target/(identity+".npz")
        record = target/(identity+".json")
        if not record.exists():
            results, info = verifier.predict(observation, p)
            arrays = {}
            for name in PUBLIC:
                arrays[name] = results[name].image
                arrays[name+"_u"] = results[name].uncertainty
            bound = ambiguity_floor(observation, p)
            if bound is not None:
                arrays["abstain"] = bound > .1
            tmp = file.with_suffix(".tmp")
            with tmp.open("wb") as f:
                np.savez(f, **arrays)
            tmp.replace(file)
            _save_json(record, dict(sha256=digest(file), info=info))
        if digest(file) != load(record)["sha256"]:
            raise ValueError("Respuesta dañada")
        output[identity] = digest(record)
        peak = max(peak, process.memory_info().rss)
        if n % 16 == 0:
            print("Predicciones", n, "/", len(queue), flush=True)
    _save_json(target/"lock.json", dict(fingerprint=fingerprint, submissions=output,
                                         last_session_s=perf_counter()-started, sampled_rss_bytes=peak))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for option in ("inbox", "models", "out"):
        parser.add_argument("--"+option, required=True, type=Path)
    args = parser.parse_args()
    if hasattr(psutil, "BELOW_NORMAL_PRIORITY_CLASS"):
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    predict(args.inbox, args.models, args.out)
    print("Entrega cerrada", digest(args.out/"lock.json"))
