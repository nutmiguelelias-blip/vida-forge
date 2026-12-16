"""Análisis de sensibilidad exploratorio. No modifica el examen registrado."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import csv
import json
import re
import unicodedata
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
REPEATS = 100_000
SEED = 361216
COLS = ("edge","ctx_edge","classic","wave","one","gray","full","webp")
PAIRS = (("wave","edge"),("classic","edge"),("wave","classic"),("wave","ctx_edge"),
         ("full","edge"),("full","ctx_edge"),("full","wave"),("full","one"),
         ("full","gray"),("full","webp"))


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def check_table(data, rows):
    """La unidad sigue siendo la fotografía. Los pesos muestrales se asignan por grupo."""
    catalog = {obj["id"]:obj for obj in data["items"]}
    valid = [r for r in rows if r["used"]=="True"]
    ids = [r["id"] for r in valid]
    require(len(set(ids)) == len(ids) == len(catalog) == 80,"Revisar muestra")
    require(all(catalog[r["id"]]["group"]==r["group"] for r in valid),"Cambió un grupo")
    group = [catalog[i]["group"] for i in ids]
    author = [re.sub(r"[\W_]+","",unicodedata.normalize("NFC",catalog[i]["author"].casefold())) for i in ids]
    require(len(set(author))==63 and max(Counter(author).values())==2,"Cambió el agrupamiento")
    require(set(Counter(group).values())=={10} and len(set(group))==8,"Cambió una categoría")
    x = np.array([[float(r[k]) for k in COLS] for r in valid])
    require((x>0).all() and np.isfinite(x).all(),"Cociente indefinido")
    require(np.array_equal(x[:,COLS.index("gray")],x[:,COLS.index("full")]),"Cambió el empate")
    return ids,group,author,x


def ratios(x):
    return {a+"_vs_"+b:100*(1-x[...,COLS.index(a)]/x[...,COLS.index(b)]) for a,b in PAIRS}


def resample(labels, x, seed):
    # Elegir tantas agrupaciones como había, con reemplazo.
    # Si un autor aparece dos veces, sus dos fotos siempre se reproducen juntas.
    groups = sorted(set(labels))
    matrix = np.array([x[np.array(labels)==k].sum(axis=0) for k in groups])
    rng = np.random.default_rng(seed)
    values = []
    for _ in range(REPEATS//1000):
        freqs = rng.multinomial(len(groups),np.full(len(groups),1/len(groups)),size=1000)
        values.append(freqs@matrix)
    simulations = ratios(np.vstack(values))
    return {k:np.percentile(v,[2.5,97.5]).tolist() for k,v in simulations.items()}


def leave_one(ids, labels, x):
    groups = sorted(set(labels))
    omit = np.array([x[np.array(labels)!=k].sum(axis=0) for k in groups])
    result = {}
    for k,vals in ratios(omit).items():
        result[k] = dict(minimum=float(vals.min()),maximum=float(vals.max()))
        if labels==ids:
            result[k].update(remove_for_minimum=groups[np.argmin(vals)],
                             remove_for_maximum=groups[np.argmax(vals)])
    return result


def run():
    file = ROOT/"results/digital/photos.csv"
    photos = ROOT/"data/wave-commons.json"
    data = json.loads(photos.read_text(encoding="utf8"))
    record = json.loads((ROOT/"results/digital/summary.json").read_text(encoding="utf8"))
    digest = sha256(file.read_bytes()).hexdigest()
    require(record["files"]["photos.csv"]==digest,"Cambiaron los MSE de entrada")
    with file.open(encoding="utf8",newline="") as f:
        ids, group, credit, x = check_table(data,list(csv.DictReader(f)))
    means = {k:float(v) for k,v in zip(COLS,x.mean(axis=0))}
    require(all(abs(record["assessment"]["means"][k]-v)<1e-9 for k,v in means.items()),
            "Los promedios no reproducen el examen")
    by_group = {g:{k:float(v) for k,v in ratios(x[np.array(group)==g].sum(axis=0)).items()}
                for g in sorted(set(group))}
    return dict(scope="post hoc sensitivity, fixed original predictions",seed=SEED,
                resamples=REPEATS,images=len(ids),credits=len(set(credit)),groups=len(set(group)),
                photos_sha256=digest,manifest_sha256=sha256(photos.read_bytes()).hexdigest(),
                means=means,main={k:float(v) for k,v in ratios(x.sum(axis=0)).items()},
                by_group=by_group,by_credit=resample(credit,x,SEED),
                by_category=resample(group,x,SEED+1),
                drop_one_image=leave_one(ids,ids,x),drop_one_credit=leave_one(ids,credit,x),
                drop_one_category=leave_one(ids,group,x))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path)
    args=cli.parse_args()
    record=run()
    if args.out:
        with args.out.open("x",encoding="utf8",newline="\n") as f:
            f.write(json.dumps(record,indent=2,allow_nan=False)+"\n")
    for k,v in record["main"].items():
        print(k,round(v,4),*(str([round(x,4) for x in record[label][k]])
                              for label in ("by_credit","by_category")))
