"""Revisar cada decisión certificada con los datos del predictor, sin abrir la reserva."""
from argparse import ArgumentParser
from pathlib import Path

import numpy as np

from scripts.window_input import SEEDS, measurement, queue, read, save, sha
from scripts.window_queries import METHODS
from vida_forge.cut import witness,checked_damage
from vida_forge.windows import blocks


def run(inbox,folder,digest):
    if sha(folder/"output-lock.json")!=digest:
        raise ValueError("Cierre equivocado")
    lock=read(folder/"output-lock.json")
    if lock["inbox"]!=sha(inbox/"index.json"):
        raise ValueError("Entradas distintas")
    counts={}
    for name in queue(inbox):
        y=measurement(inbox,name)
        for method in METHODS:
            row=counts.setdefault(method,dict(tested=0,changes_proposed=0,
                accepted_changes=0,strictly_better=0,declined_changes=0))
            for seed in SEEDS:
                candidates=[]
                for tag in ("native","projected","certified"):
                    key=f"{name}/{seed}/{method}-{tag}.npy"
                    path=folder/key
                    if sha(path)!=lock["outputs"][key]:
                        raise ValueError("Se alteró una predicción")
                    candidates.append(blocks(np.load(path,allow_pickle=False)))
                p,q,output=candidates
                z,t=witness(p,q,y)
                worst=checked_damage(p,q,y,z,t)
                valid=worst<=0
                expected=np.where(valid[...,None],q,p)
                if not np.array_equal(expected,output):
                    raise ArithmeticError("La decisión no coincide con el certificado")
                changes=(p!=q).any(-1)
                row["tested"]+=valid.size
                row["changes_proposed"]+=int(changes.sum())
                row["accepted_changes"]+=int((changes&valid).sum())
                row["strictly_better"]+=int((changes&(worst<0)).sum())
                row["declined_changes"]+=int((changes&~valid).sum())
    return dict(lock=digest,methods=counts,totals={k:sum(v[k] for v in counts.values())
                for k in next(iter(counts.values()))})


if __name__=="__main__":
    p=ArgumentParser()
    for k in ("inbox","recon","out"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--lock",required=True)
    a=p.parse_args()
    result=run(a.inbox,a.recon,a.lock)
    save(a.out,result)
    print(result["totals"])
