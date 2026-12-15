"""Controles de CPU, con las dos redes preexistentes sin reentrenar."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter

import numpy as np
import psutil
import torch

from scripts.window_input import (CONTROLS, ROOT, SEEDS, effective_seed, measurement,
                                  queue, read, run_dir, save, sha, write_png)
from vida_forge.verifier import Verifier
from vida_forge.window_policy import SENSOR
from vida_forge.windows import image


def run(inbox,models,folder):
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    expected=read(ROOT/"results/prediction-lock.json")["fingerprint"]["models"]
    if {k:sha(models/k) for k in expected}!=expected:
        raise ValueError("Los pesos o la calibración no son los del piloto")
    v=Verifier(models)
    times=[]
    for i,name in enumerate(queue(inbox)):
        y=measurement(inbox,name)
        t0=perf_counter()
        obs=np.clip(y/1020,0.,1.).astype(np.float32)
        predictions,_=v.predict(obs,dict(kind="down2",height=256,width=256))
        shared=perf_counter()-t0
        fixed={label:np.rint(predictions[code].image*255).astype(np.uint8)
               for label,code in zip(CONTROLS[:4],("A","E","D0","D"))}
        row=[]
        for seed in SEEDS:
            out=run_dir(folder,name,seed)
            record=out/"controls.json"
            if record.exists():
                data=read(record)
                if (data["inputs"]!=sha(inbox/(name+".sum")) or data["models"]!=expected or
                    data["seed"]!=effective_seed(name,seed) or
                    any(sha(out/(k+".png"))!=data["sha256"][k] for k in CONTROLS)):
                    raise ValueError("Control guardado inconsistente")
                continue
            rng=np.random.default_rng(effective_seed(name,seed))
            t0=perf_counter()
            draw=image(SENSOR.uniform_draw(y,rng)).astype(np.uint8)
            elapsed=perf_counter()-t0
            hashes={k:write_png(out,k,arr) for k,arr in {**fixed,"draw":draw}.items()}
            save(record,dict(sha256=hashes,inputs=sha(inbox/(name+".sum")),models=expected,
                 seed=effective_seed(name,seed),seconds_shared_per_scene=shared,seconds_draw=elapsed,
                 rss_bytes=psutil.Process().memory_info().rss))
            row.append(elapsed)
        times.append(shared+sum(row))
        if (i+1)%5==0:
            print("Escenas",i+1,"s",round(sum(times),2),flush=True)


if __name__=="__main__":
    parser=ArgumentParser()
    for k in ("inbox","models","out"):
        parser.add_argument("--"+k,type=Path,required=True)
    a=parser.parse_args()
    if hasattr(psutil,"BELOW_NORMAL_PRIORITY_CLASS"):
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    run(a.inbox,a.models,a.out)
