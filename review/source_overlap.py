"""Auditoría de solapamiento entre estudios. Úsese tras el cierre de sus evaluaciones."""
from argparse import ArgumentParser
from itertools import combinations
from pathlib import Path

import numpy as np

from scripts.wave_catalog import signature
from scripts.window_input import ROOT, read, save, sha


def check_images(items,folder):
    out={}
    for item in items:
        p=folder/item["path"]
        if sha(p)!=item["sha256"]:
            raise ValueError("Fuente que no concuerda con su licencia")
        # El registro local solo necesita firmas binarias. No se guarda ninguna miniatura.
        out[item["id"]]=np.concatenate(signature(p.read_bytes())).astype(bool)
    return out


def distance63(a,b):
    return int((a[:,None,:]!=b[None,:,:]).sum(-1).min())


def compare(old,new):
    pairs=[(distance63(a,b),x,y) for x,a in old.items() for y,b in new.items()]
    return dict(pairs=len(pairs),minimum=min(t[0] for t in pairs),
                near=sorted(set(y for d,_,y in pairs if d<=9)))


def prior(folder,out):
    # No abrir el material de estudios anteriores para ajustar G34.
    # El informe de cada etapa debe existir antes de calcular las firmas.
    for where in ("window-scores/evaluation.json","small-scores/summary.json",
                  "rate-scores/summary.json","transfer-scores/summary.json",
                  "seq-scores/audit.json","seq-repair-scores/summary.json"):
        if not (folder/where).exists():
            raise ValueError("La prueba anterior aún está cerrada. Haz su verificación primero.")
    sets={}
    for name,base in (("manifest","data"),("museum","museum-images"),("window-photos","window-photos"),
                      ("rate-transfer","transfer-input"),("sequence-sources","sequence-input")):
        sets[name]=check_images(read(ROOT/f"data/{name}.json")["items"],folder/base)
    extra=[dict(id="extra-"+Path(p["file"]).stem,path=p["file"],sha256=p["sha256"])
           for p in read(ROOT/"data/wave-known.json")["items"]]
    sets["extra"]=check_images(extra,folder/"env/Lib/site-packages/skimage/data")
    summary=compare({**sets["window-photos"],**sets["rate-transfer"]},sets["sequence-sources"])
    if summary["pairs"]!=720:
        raise ValueError("Control de G33 incompleto")
    all_old={k:v for group in sets.values() for k,v in group.items()}
    if len(all_old)!=104:
        raise ValueError("Se necesitan 104 firmas públicas anteriores")
    out.mkdir(exist_ok=True,parents=True)
    save(out/"g33.json",summary)
    save(out/"previous-local.json",{k:v.astype(int).tolist() for k,v in all_old.items()})
    print("G33",summary)


def new_sample(previous,folder,out):
    old={k:np.asarray(v,bool) for k,v in read(previous).items()}
    if len(old)!=104:
        raise ValueError("Catálogo anterior incompleto")
    items=read(ROOT/"data/wave-commons.json")["items"]
    new=check_images(items,folder)
    result=compare(old,new)
    within=[distance63(a,b) for a,b in combinations(new.values(),2)]
    if len(within)!=3160 or min(within)<=9 or result["pairs"]!=8320:
        raise ValueError("Comprobación de independencia incompleta")
    record=dict(protocol="G34",threshold=9,older=104,new=80,within=len(within),
                minimum_within=min(within),manifest=sha(ROOT/"data/wave-commons.json"),**result)
    save(out,record)
    print("G34",record)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("previous","new"))
    cli.add_argument("--data",type=Path,required=True)
    cli.add_argument("--out",type=Path,required=True)
    cli.add_argument("--previous",type=Path)
    a=cli.parse_args()
    if a.mode=="previous":
        prior(a.data,a.out)
    else:
        new_sample(a.previous,a.data,a.out)
