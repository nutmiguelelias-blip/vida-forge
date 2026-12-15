"""Repite los dos objetivos variando exclusivamente la inicialización de la red."""
from argparse import ArgumentParser
from pathlib import Path
import json
from time import perf_counter

import numpy as np
import psutil
import torch
from torch.nn import functional as F
from safetensors.torch import save_file

from vida_forge import learn

SEEDS = (learn.TRAIN_SEED, 61021, 97736, 306618, 845210)


def fit(bank, seed, penalty, steps=learn.STEPS):
    x, y = bank
    torch.manual_seed(seed)
    model = learn.ResidualRestore().train()
    opt = torch.optim.AdamW(model.parameters(),lr=.002,weight_decay=.0001)
    for i in range(steps):
        ids = np.random.default_rng(learn.TRAIN_SEED+i).integers(0, len(x), learn.BATCH)
        batch, target = x[ids], y[ids]
        opt.zero_grad(set_to_none=True)
        output = model(batch)
        loss = F.mse_loss(output, target)+penalty*learn.preservation_loss(output,target,batch[:, :3])
        if not torch.isfinite(loss):
            raise FloatingPointError("Pérdida no finita")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
        opt.step()
    return model


def train_all(folder):
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    directory = Path(folder)
    directory.mkdir(parents=True, exist_ok=True)
    report = directory/"seeds.json"
    path = Path(__file__).resolve().parents[1]/"results/training.json"
    reference = json.loads(path.read_text(encoding="utf8"))["runs"]
    bank = learn._bank()
    records = json.loads(report.read_text(encoding="utf8")) if report.exists() else {}
    for i, seed in enumerate(SEEDS):
        root = directory/str(seed)
        root.mkdir(exist_ok=True)
        for tag, penalty in [("plain",0.),("guard",4.)]:
            name = str(seed)+"-"+tag
            if name in records:
                from safetensors.torch import load_file
                saved = learn.ResidualRestore()
                saved.load_state_dict(load_file(root/(tag+".safetensors")))
                if learn._state_digest(saved) != records[name]["state_sha256"]:
                    raise ValueError("Reanudación incompatible")
                continue
            started = perf_counter()
            model = fit(bank, seed, penalty)
            state = learn._state_digest(model)
            if i == 0 and state != reference[tag]["state_sha256"]:
                raise ValueError("La réplica de referencia no coincide en este entorno")
            save_file(model.state_dict(), root/(tag+".safetensors"))
            records[name] = dict(seed=seed, penalty=penalty, state_sha256=state,
                                  seconds=perf_counter()-started)
            learn._save_json(report, records)
            print(name, state[:12], flush=True)


if __name__ == "__main__":
    parser=ArgumentParser()
    parser.add_argument("--models",required=True,type=Path)
    if hasattr(psutil,"BELOW_NORMAL_PRIORITY_CLASS"):
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    train_all(parser.parse_args().models)
