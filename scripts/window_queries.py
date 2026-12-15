"""Fijar imágenes, reglas y solicitudes antes de recibir información adicional."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import numpy as np

from scripts.window_input import (ROOT, CONTRACT, SEEDS, GENERATORS, CONTROLS, read, save, sha,
                                  queue, measurement, load_png)
from scripts.window_integrity import verify_condition, verify_cohort
from vida_forge.window_policy import POLICIES, constrain, pack, select, unpack
from vida_forge.window_robust import minimax, risk_map
from vida_forge.window_round import EXTRA, extra_rates, rounded_mask

METHODS=(*GENERATORS,*CONTROLS)
ASK=(*POLICIES,"minimax","rounded_volume")
LOCAL=("native","clip","continuous","projected","certified")
STAGES=(*LOCAL,*ASK)
K=1638
SIZE=128
REGISTERED=(
    "scripts/window_condition.py","scripts/window_controls.py","scripts/window_tiny.py",
    "scripts/window_generate.py","scripts/generate_base.py","scripts/window_input.py",
    "scripts/window_queries.py","scripts/window_restore.py","scripts/window_grade.py",
    "scripts/window_compare.py","scripts/window_integrity.py","scripts/window_stats.py",
    "scripts/window_metrics.py","scripts/perceptual.py","vida_forge/window_round.py",
    "vida_forge/window_robust.py","vida_forge/stream.py","vida_forge/head.py",
    "vida_forge/windows.py","vida_forge/window_policy.py","vida_forge/evaluator.py",
    "data/window-reconstruction.json","data/window-photos.json"
)


def check(value,message):
    if not value:
        raise ValueError(message)


def fingerprints():
    return {name:sha(ROOT/name) for name in REGISTERED}


def query_name(name,method,policy):
    if method not in METHODS or policy not in ASK:
        raise ValueError("Estrategia o variante desconocida")
    return f"{name}-{method}-{policy}.mask"


def planned_masks(y,name,proposals):
    """Solo dos imágenes del mismo método, la lectura y la identidad opaca."""
    selected=select(y,name,proposals,K)
    selected["minimax"]=minimax(risk_map(proposals,y),name,K)
    selected["rounded_volume"]=rounded_mask(y,name,K)
    return selected


def checked_extra(folder,y):
    original=read(folder/"base.json")
    extended=read(folder/"rounding"/"base.json")
    expected={**original["params"],"methods":list(EXTRA),
              "gains":sha256(extra_rates(y).tobytes()).hexdigest()}
    check(extended["params"]==expected,"El suplemento no usa la misma trayectoria de partida")
    h=extended["history"]
    check([v["index"] for v in h]==list(range(44,50)),"Seis pasos consecutivos obligatorios")
    check(all(v["shared_velocity"] is False and v["seconds"]>0 and v["peak_cuda_bytes"]>0
              for v in h),"Registro incompleto en el suplemento")
    hashes={tag:sha(folder/"rounding"/(tag+".png")) for tag in EXTRA}
    check(hashes==extended["sha256"],"Huella alterada en el suplemento")
    for tag in EXTRA:
        load_png(folder/"rounding",tag)
    return hashes


def check_record(path,files):
    for name,digest in files.items():
        check(sha(path/name)==digest,"Entrada cambiada desde el cierre")


def check_questions(inbox,requests,digest):
    f=requests/"request-lock.json"
    check(sha(f)==digest,"La huella de solicitudes difiere de la registrada")
    lock=read(f)
    check(lock["inbox"]==sha(inbox/"index.json"),"Buzón diferente")
    check(lock["protocol"]=="G28+G29+G30" and lock["files"]==fingerprints(),"Las reglas cambiaron")
    names=queue(inbox)
    expected={query_name(n,m,a) for n in names for m in METHODS for a in ASK}
    check(set(lock["masks"])==expected,"Falta una política o hay solicitudes adicionales")
    check_record(requests,lock["masks"])
    for name in expected:
        bits=unpack((requests/name).read_bytes(),(SIZE,SIZE),1)
        check(int(bits.sum())==K,"Presupuesto de consultas incompatible")
    return lock


def prepare(inbox,inputs,dest,*,rounding=True):
    path=dest/"request-lock.json"
    check(not path.exists(),"Ya existe una lista de solicitudes cerrada")
    dest.mkdir(parents=True,exist_ok=True)
    names=queue(inbox)
    input_hashes=read(inbox/"index.json")
    check(CONTRACT["extra_question_rate"]==[1,10] and K==SIZE*SIZE//10,"Coste distinto")
    records={}
    masks={}
    folders=[]
    timings={}
    locked_files=fingerprints()
    for j,name in enumerate(names):
        y=measurement(inbox,name)
        rows={}
        for seed in SEEDS:
            folder=inputs/name/str(seed)
            folders.append(folder)
            hashes=verify_condition(folder,y,name,seed,input_hashes[name])
            check(set(hashes)==set(METHODS),"El banco de candidatos está incompleto")
            log={f:sha(folder/f) for f in ("base.json","fast.json","controls.json","tiny.json")}
            extra={}
            if rounding and seed==SEEDS[0]:
                extra=checked_extra(folder,y)
                log["rounding/base.json"]=sha(folder/"rounding/base.json")
            rows[str(seed)]=dict(outputs=hashes,logs=log,extra=extra)
        records[name]=rows
        same={}
        elapsed={}
        for method in METHODS:
            t=perf_counter()
            pair=[constrain(load_png(inputs/name/str(s),method),y) for s in SEEDS]
            choices=planned_masks(y,name,pair)
            check(tuple(choices)==ASK,"Orden de estrategias alterado")
            for policy,mask in choices.items():
                check(mask.dtype==bool and mask.shape==(SIZE,SIZE) and mask.sum()==K,"Presupuesto")
                filename=query_name(name,method,policy)
                p=dest/filename
                p.write_bytes(pack(mask,1))
                masks[filename]=sha(p)
                if policy not in ("minimax","disagreement"):
                    check(same.setdefault(policy,masks[filename])==masks[filename],
                          "Cambió una política que no depende del generador")
            elapsed[method]=perf_counter()-t
        timings[name]=elapsed
        print("Selección",j+1,"/",len(names),flush=True)
    verify_cohort(folders,[])
    check(locked_files==fingerprints(),"El código cambió durante la selección")
    save(dest/"timing.json",timings)
    save(path,dict(protocol="G28+G29+G30",inbox=sha(inbox/"index.json"),k=K,files=locked_files,
                   records=records,masks=masks,rounding=rounding))
    check_questions(inbox,dest,sha(path))
    print("Solicitudes",len(masks),"SHA-256",sha(path))


if __name__=="__main__":
    parser=ArgumentParser()
    for k in ("inbox","inputs","out"):
        parser.add_argument("--"+k,required=True,type=Path)
    parser.add_argument("--without-rounding",action="store_true",
                        help="Solo si no se ejecutó la tanda adicional. Marcar las hipótesis no medidas.")
    args=parser.parse_args()
    prepare(args.inbox,args.inputs,args.out,rounding=not args.without_rounding)
