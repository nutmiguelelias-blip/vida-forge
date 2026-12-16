"""Recalcular indicadores de archivo completo y, si están disponibles, los codificadores."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import csv
import json
from statistics import median
import numpy as np
from PIL import Image, ImageFile

ROOT=Path(__file__).resolve().parents[1]
SEED=901632
DRAWS=100000


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def csvrows(p):
    with p.open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))


def regenerate(lab,r,manifest):
    item=lab/"wave-exam"/"vault"/(r["id"]+".npy")
    check(sha256(item.read_bytes()).hexdigest()==manifest[r["id"]]["x"],"Foto distinta")
    x=np.load(item,allow_pickle=False)
    img=Image.fromarray(x)
    fmt=r["method"]
    q=r["quality"]
    stream=BytesIO()
    if fmt=="webp":
        img.save(stream,"WEBP",lossless=q=="lossless",quality=80 if q=="lossless" else int(q),method=4)
    else:
        img.save(stream,"JPEG",optimize=True,quality=int(q),subsampling={"jpeg420":2,"jpeg444":0}[fmt])
    data=stream.getvalue()
    check(len(data)==int(r["file_bytes"]) and sha256(data).hexdigest()==r["sha256"],"Otra codificación")
    with Image.open(BytesIO(data)) as ref:
        y=np.array(ref.convert("RGB"))
    check(int(np.square(y.astype(np.int64)-x).sum())==int(r["sse"]),"Otra pérdida")


def compute(source,lab=None):
    info=json.loads((source/"metadata.json").read_text(encoding="utf8"))
    check(sha256((source/"files.csv").read_bytes()).hexdigest()==info["hash"],"Otra tabla")
    open_data=ROOT/"results/digital/photos.csv"
    check(sha256(open_data.read_bytes()).hexdigest()==info["inputs"],"Otra muestra de VIDA")
    data=csvrows(open_data)
    ids=[r["id"] for r in data]
    check(len(set(ids))==len(ids)==80,"Cantidad de fotos")
    raw=csvrows(source/"files.csv")
    tests={(r["profile"],r["method"],r["id"]):r for r in raw}
    check(len(raw)==len(tests)==480,"Comparación incompleta")
    if lab is not None:
        saved=json.loads((lab/"wave-exam/vault/reference.json").read_text(encoding="utf8"))
        old=ImageFile.MAXBLOCK
        ImageFile.MAXBLOCK=max(old,1<<20)
        try:
            for r in raw:
                regenerate(lab,r,saved)
        finally:
            ImageFile.MAXBLOCK=old
    rng=np.random.default_rng(SEED)
    groups=np.array([r["group"] for r in data])
    check(set(Counter(groups).values())=={10},"Estratos")
    idx=np.hstack([rng.choice(np.flatnonzero(groups==g),(DRAWS,10)) for g in sorted(set(groups))])
    full=np.array([float(r["full"]) for r in data])
    baseline=full[idx].sum(1)
    out=dict(scope="Post hoc. Storage without a required measurement channel.",
             cases=len(ids),rows=len(raw),reference=full.mean(),seed=SEED,draws=DRAWS,results={})
    for label in ("free","protected"):
        out["results"][label]={}
        for method in ("jpeg420","jpeg444","webp"):
            rr=[tests[label,method,name] for name in ids]
            check(all(r["group"]==g for r,g in zip(rr,groups)),"Grupo distinto")
            values=np.array([int(r["sse"])/196608 for r in rr])
            check(all(float(r["mse"])==x for r,x in zip(rr,values)),"SSE incorrecta")
            sizes=[int(r["file_bytes"]) for r in rr]
            cap=55544 if label=="protected" else 63488
            check(max(sizes)<=cap and all(int(r["budget"])==cap for r in rr),"Tamaño")
            interval=np.percentile(100*(1-values[idx].sum(1)/baseline),[2.5,97.5]).tolist()
            out["results"][label][method]=dict(mse=float(values.mean()),exact_photos=int(sum(values==0)),
                reduction_vs_full_pct=float(100*(1-values.sum()/full.sum())),interval=interval,
                better=int(sum(values<full)),worse=int(sum(values>full)),ties=int(sum(values==full)),
                median_file_bytes=median(sizes),maximum_file_bytes=max(sizes),limit=cap)
    return out


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=ROOT/"results"/"whole-file")
    parser.add_argument("--lab",type=Path)
    parser.add_argument("--out",type=Path)
    a=parser.parse_args()
    report=compute(a.source,a.lab)
    if a.out:
        with a.out.open("x",encoding="utf8",newline="\n") as f:
            f.write(json.dumps(report,indent=2)+"\n")
    for key,row in report["results"].items():
        print(key,[(m,round(v["mse"],4),v["better"],v["exact_photos"]) for m,v in row.items()])
    if a.lab:
        print("Reproducidas las 480 codificaciones seleccionadas.")
