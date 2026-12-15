"""Compara mapas antes de abrir las generaciones y sin acceder a las referencias."""
from argparse import ArgumentParser
from pathlib import Path
import numpy as np

from scripts.window_input import measurement, queue, save, sha
from vida_forge.window_policy import SENSOR, guidance_map, named_seed
from vida_forge.window_round import extra_rates, rounded_mask


def probe(name,y,k):
    exact=guidance_map(y).ravel()
    alt=extra_rates(y).reshape(3,-1)
    delta=np.abs(exact[None,:].astype(float)-alt)
    values=SENSOR.log_volume(y)
    tie=np.random.default_rng(named_seed("tie",name)).random(values.size)
    order=np.lexsort((tie,-values.ravel()))
    mask=rounded_mask(y,name,k)
    same=int(mask.ravel()[order[:k]].sum())
    return dict(mae=delta.mean(axis=1).tolist(),rms=np.sqrt((delta**2).mean(axis=1)).tolist(),
                max=delta.max(axis=1).tolist(),shared=same,overlap=same/k)


def run(inbox,target):
    maps={name:probe(name,measurement(inbox,name),1638) for name in queue(inbox)}
    rows=list(maps.values())
    report=dict(inbox=sha(inbox/"index.json"),order=["rounded","brightness","edge_rank"],
                cases=maps,mean_l1=np.mean([r["mae"] for r in rows],axis=0).tolist(),
                mean_overlap=float(np.mean([r["overlap"] for r in rows])))
    save(target,report)
    print("20 mapas",report["mean_l1"],report["mean_overlap"],flush=True)


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--inbox",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(a.inbox,a.out)
