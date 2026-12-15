"""P35 y G35 sobre el lote de desarrollo ya conocido. No consulta los exámenes cerrados."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from time import perf_counter
import csv

import numpy as np
from PIL import Image,ImageOps,features

from scripts.wave_run import learn,ROOT,read,save,sha,check,Protocol,named_seed
from scripts.seq_common import sources
from scripts import digital_pilot as initial
from vida_forge import digital as dc
from vida_forge import codec_baselines as baseline
from vida_forge.windows import blocks
from review.digital_decode import direct

KINDS=("initial","raster","sort","one","gray","full","jpeg","webp")


def transmit(x,proto,cal,rid,k):
    if k in ("jpeg","webp"):
        return baseline.sender(x,proto,rid,k)
    if k=="initial":
        return initial.encode(x,proto.y,cal.weights)
    return dc.sender(x,proto,rid,k)


def receive(data,proto,cal,k,verify_direct=True):
    check(len(data)==2048,"Tamaño incorrecto")
    if k in ("jpeg","webp"):
        return baseline.decode(data,proto)
    if k=="initial":
        return initial.decode(data,proto.y,cal.weights)
    z=dc.decode(data,proto)
    if verify_direct:
        check(np.array_equal(z,direct(data,proto)),"Decodificación combinatoria incompatible")
    return z


def materials(folder):
    items=read(ROOT/"data/manifest.json")["items"]
    case=[x for x in items if x["source"]=="gb82"]
    extra=read(ROOT/"data/wave-known.json")["items"]
    for row in extra:
        path=folder.parent/"env/Lib/site-packages/skimage/data"/row["file"]
        case.append(dict(id="extra-"+path.stem,path=str(path.resolve()),sha256=row["sha256"]))
    case.append(next(x for x in items if x["id"]=="earthrise"))
    for row in case:
        path=folder/row["path"]
        check(sha(path)==row["sha256"],"El archivo conocido cambió")
        with Image.open(path) as src:
            x=np.asarray(ImageOps.fit(ImageOps.exif_transpose(src).convert("RGB"),(256,256),
                                      Image.Resampling.LANCZOS)).copy()
        y=blocks(x).sum(-1,dtype=np.int64)
        y+=np.random.default_rng(named_seed("seq-validation",row["id"])).integers(-1,2,y.shape)
        yield row["id"],x,y


def evaluate(folder,out,full_classical=False):
    bank,cal=learn(folder)
    original=read(ROOT/"results/digital/pilot/pilot.json")
    with (ROOT/"results/wave/exploratory/known.csv").open(encoding="utf8",newline="") as f:
        known={s["id"]:s for s in csv.DictReader(f)}
    names=set(original["by_image"])
    data={}
    t=perf_counter()
    for n,(rid,x,y) in enumerate(materials(folder)):
        proto=Protocol(y,cal)
        cold=Protocol(y,cal)
        metrics={k:int(known[rid][k])/589824 for k in ("edge","ctxedge","wave","classic","ideal","prior")}
        observations={}
        for k in KINDS:
            if k not in ("full","one") and rid not in names and not full_classical:
                continue
            start=perf_counter()
            frame,meta=transmit(x,proto,cal,rid,k)
            output=receive(frame,cold,cal,k)
            duration=perf_counter()-start
            check(np.max(abs(blocks(output).astype(int).sum(-1)-y))<=1,"Primera suma incompatible")
            if k=="initial" and rid in names:
                check(original["by_image"][rid]["sha256"]==sha256(frame).hexdigest(),"El piloto inicial cambió")
            metrics[k]=dc.loss(x,output)/x.size
            observations[k]=dict(seconds=duration,sha256=sha256(frame).hexdigest(),**meta)
        data[rid]=dict(metrics=metrics,records=observations)
        print(n+1,rid,round(metrics["full"],4),round(metrics["edge"],4),round(perf_counter()-t,2),flush=True)
    check(len(data)==21 and len(names)==4,"Entradas de desarrollo incorrectas")
    groups=dict(practice=sorted(names),other_known=[k for k in data if k not in names and k!="earthrise"],
                known=[k for k in data if k!="earthrise"],illustration=["earthrise"])
    mean={}
    for g,ids in groups.items():
        methods=set.intersection(*(set(data[i]["metrics"]) for i in ids))
        v={k:float(np.mean([data[i]["metrics"][k] for i in ids])) for k in sorted(methods)}
        mean[g]=dict(n=len(ids),mse=v,reduction={k:100*(w-v["full"])/w for k,w in v.items()})
    print("Práctica",mean["practice"]["reduction"],flush=True)
    print("Conocidas",mean["known"]["reduction"],flush=True)
    save(out,dict(protocol="G35-known",installed=dict(jpeg=features.version("jpg"),webp=features.version("webp")),
                  cohorts=mean,items=data))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--training",type=Path,required=True)
    cli.add_argument("--out",type=Path,required=True)
    cli.add_argument("--all-controls",action="store_true")
    a=cli.parse_args()
    evaluate(a.training,a.out,a.all_controls)
