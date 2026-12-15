"""Réplica fuera de muestra con cinco inicializaciones y veinte fichas públicas CC0."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import re
from time import perf_counter
import urllib.request
from urllib.parse import urlsplit

import numpy as np
import psutil
import torch

from scripts import exam
from scripts.repeat_fit import SEEDS
from scripts.fetch_data import verify, distance
from vida_forge.learn import load_pair, _state_digest, features, experts, _save_json

ROOT = Path(__file__).resolve().parents[1]
META = ROOT/"data/museum.json"
GROUPS = ("basket","mineral","orchid","quilt","teapot")
MEASURES = ("mae","damage","repair","changed")
RESAMPLES = 10000


def setup_protocol():
    # Solo afecta este proceso. Se mantienen intactos el primer manifiesto y sus resultados.
    exam.MANIFEST = META
    for name in ["data/museum.json","scripts/replication.py","scripts/repeat_fit.py"]:
        if name not in exam.FROZEN:
            exam.FROZEN.append(name)


def catalog(folder, download=False):
    if folder.resolve().is_relative_to(ROOT):
        raise ValueError("Usa una carpeta de datos separada")
    folder.mkdir(parents=True, exist_ok=True)
    items = exam.read(META)["items"]
    for field in ["id","record","media_id","sha256"]:
        if len({x[field] for x in items}) != 20:
            raise ValueError("Se requieren 20 fuentes distintas")
    seen = []
    for item in items:
        url = urlsplit(item["url"])
        if (item["license"] != "CC0" or url.scheme!="https" or url.netloc!="ids.si.edu" or
                not url.path.startswith("/ids/deliveryService") or
                not re.fullmatch(r"[a-z]+-\d\d[.]jpg",item["path"]) or item["bytes"]>3000000):
            raise ValueError("Entrada fuera del protocolo")
        dest = folder/item["path"]
        if not dest.exists() and download:
            with urllib.request.urlopen(item["url"],timeout=60) as r:
                raw = r.read(item["bytes"]+1)
            verify(raw,item)
            dest.write_bytes(raw)
        fingerprint = verify(dest.read_bytes(),item)
        if any(distance(fingerprint,f) <= 6 for f in seen):
            raise ValueError("Posible escena repetida")
        seen.append(fingerprint)


@torch.inference_mode()
def blinded(inbox, models, target):
    if (target/"lock.json").exists():
        raise FileExistsError("La réplica está cerrada")
    target.mkdir(exist_ok=True,parents=True)
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    bank = {k:load_pair(models/str(k)) for k in SEEDS}
    model_hashes = {}
    for seed,nets in bank.items():
        for label,net in zip(("plain","guard"),nets):
            model_hashes[str(seed)+"-"+label] = _state_digest(net)
    truth = exam.read(models/"seeds.json")
    if model_hashes != {k:item["state_sha256"] for k,item in truth.items()}:
        raise ValueError("Pesos distintos de la réplica")
    queue = exam.read(inbox/"index.json")
    fingerprint = dict(inputs=exam.digest(inbox/"index.json"),models=model_hashes)
    if (target/"state.json").exists() and exam.read(target/"state.json") != fingerprint:
        raise ValueError("Cambios durante la reanudación")
    _save_json(target/"state.json",fingerprint)
    locked = {}
    for n, (identity, item) in enumerate(queue.items(), 1):
        if not re.fullmatch("[0-9a-f]{24}",identity):
            raise ValueError("Identificador inválido")
        src = inbox/(identity+".npy")
        if set(item) != {"params","sha256"} or exam.digest(src) != item["sha256"]:
            raise ValueError("Datos de entrada inesperados")
        archive = target/(identity+".npz")
        receipt = archive.with_suffix(".json")
        if not receipt.exists():
            t0 = perf_counter()
            x = np.load(src,allow_pickle=False)
            xs = experts(x,item["params"])
            tensor = torch.from_numpy(features(xs,item["params"]))[None]
            arrays = {"E":xs[2]}
            for seed,nets in bank.items():
                for tag,net in zip(("D0","D"),nets):
                    arrays[f"{seed}-{tag}"] = net(tensor)[0].permute(1,2,0).numpy()
            with archive.open("wb") as file:
                np.savez(file,**arrays)
            _save_json(receipt,dict(sha256=exam.digest(archive),seconds=perf_counter()-t0))
        if exam.digest(archive) != exam.read(receipt)["sha256"]:
            raise ValueError("Respuesta alterada")
        locked[identity]=exam.digest(receipt)
        if n % 20==0:
            print("Lotes",n,flush=True)
    _save_json(target/"lock.json",dict(fingerprint=fingerprint,submissions=locked))


def metrics(truth,anchor,prediction):
    e=np.abs(prediction.astype(np.float64)-truth).mean(-1)
    start=np.abs(anchor.astype(np.float64)-truth).mean(-1)
    return dict(mae=float(e.mean()),damage=float(((start<=.025)&(e>.05)).mean()),
                repair=float(((start>.05)&(e<=.025)).mean()),
                changed=float((prediction!=anchor).any(-1).mean()))


def summarize(rows):
    # Una unidad estadística por objeto. Mantener cuatro objetos por categoría.
    rng=np.random.default_rng(184935)
    ids=[sorted({r["scene"] for r in rows if r["topic"]==g}) for g in GROUPS]
    if not all(len(x)==4 for x in ids):
        raise ValueError("Se requieren cuatro objetos por tema")
    samples=rng.integers(0,4,size=(RESAMPLES,len(GROUPS),4))
    result={}
    for measure in MEASURES:
        groups={}
        for tag in ("D","D0"):
            groups[tag]=np.array([[np.mean([r[measure] for r in rows if r["scene"]==scene and r["method"]==tag])
                                   for scene in block] for block in ids])
        diff=groups["D"]-groups["D0"]
        draws=diff[np.arange(len(GROUPS))[None,:,None],samples].mean((1,2))
        estimate=dict(D=float(groups["D"].mean()), D0=float(groups["D0"].mean()),
                      delta=float(diff.mean()),lower=float(np.quantile(draws,.025)),
                      upper=float(np.quantile(draws,.975)),below=int((diff<0).sum()))
        for key in ("seed","kind","topic"):
            estimate[key]={}
            for value in sorted({r[key] for r in rows}):
                means=[np.mean([r[measure] for r in rows if r[key]==value and r["method"]==tag])
                       for tag in ("D","D0")]
                estimate[key][str(value)]=float(means[0]-means[1])
        result[measure]=estimate
    return result


def grade(run,data,out):
    exam.check_lock(run)
    cfg=exam.read(run/"vault/key.json")
    topics={x["id"]:x["topic"] for x in exam.read(META)["items"]}
    rows=[]
    seconds=0.
    for task,scene,source,ref,_,observed,params in exam.tasks(data,cfg):
        if not np.array_equal(observed,np.load(run/"inbox"/(task+".npy"),allow_pickle=False)):
            raise ValueError("La observación regenerada cambió")
        entry=run/"predictions"/(task+".npz")
        seconds+=exam.read(entry.with_suffix(".json"))["seconds"]
        with np.load(entry,allow_pickle=False) as files:
            for seed in SEEDS:
                for tag in ["D0","D"]:
                    values=metrics(ref,files["E"],files[f"{seed}-{tag}"])
                    rows.append(dict(scene=scene,topic=topics[scene],kind=params["kind"],seed=seed,
                                     method=tag,**values))
    if len(rows)!=1600:
        raise ValueError("Evaluación incompleta")
    report=dict(bootstrap_seed=184935,resamples=RESAMPLES,run=cfg,seconds=seconds,
                lock=exam.digest(run/"predictions/lock.json"),effects=summarize(rows))
    out.mkdir(exist_ok=True,parents=True)
    _save_json(out/"report.json",report)
    with (out/"rows.csv").open("w",newline="",encoding="utf8") as f:
        wr=csv.DictWriter(f,list(rows[0]),lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    for key,r in report["effects"].items():
        print(key,r["D0"],r["D"],r["delta"],r["lower"],r["upper"],r["below"])


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("phase",choices=("prepare","predict","grade"))
    for name in ("run","data","inbox","models","out"):
        p.add_argument("--"+name,type=Path)
    p.add_argument("--download",action="store_true")
    p.add_argument("--replay")
    args=p.parse_args()
    if hasattr(psutil,"BELOW_NORMAL_PRIORITY_CLASS"):
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    setup_protocol()
    if args.phase=="prepare":
        catalog(args.data,args.download)
        c=exam.prepare(args.run,args.data,"museum",0,0,192,args.replay)
        print(c["count"],c["key_sha256"])
    elif args.phase=="predict":
        blinded(args.inbox,args.models,args.out)
    else:
        grade(args.run,args.data,args.out)
