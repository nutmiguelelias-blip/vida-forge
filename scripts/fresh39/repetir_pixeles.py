"""Rehacer correcciones y cotejar matrices de R39 y R40 después de la publicación.

Se puede verificar la rama clásica con fuentes públicas y CPU. Para la comparación
completa, --infer apunta a una inferencia que terminó antes de habilitar el juez.
Este programa no inicia redes ni vuelve a elegir casos.
"""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import csv
import json
import math
import numpy as np
from PIL import Image,ImageOps
from skimage.metrics import structural_similarity

from scripts.window_input import ROOT,SEEDS,measurement,effective_seed
from vida_forge.safe_band import protect_rgb
from vida_forge.window_robust import certify
from vida_forge.window_policy import constrain
from vida_forge.restore import baseline


def ensure(condition,reason):
    if not condition:
        raise ValueError(reason)


def sha(raw):
    return sha256(raw).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def source(entry,images,inbox):
    rid=entry["id"]
    jpeg=images/(rid+".jpg")
    if jpeg.is_file():
        ensure(sha(jpeg.read_bytes())==entry["sha256"],"JPEG diferente")
        with Image.open(jpeg) as f:
            a=ImageOps.exif_transpose(f).convert("RGB")
            x=np.asarray(ImageOps.fit(a,(256,256),Image.Resampling.LANCZOS))
    else:
        path=images/(rid+".rgb")
        x=np.frombuffer(path.read_bytes(),np.uint8).reshape(256,256,3)
    ensure(sha(x.tobytes())==entry["rgb"],"Versión de píxeles diferente")
    ensure(sha((inbox/(rid+".sum")).read_bytes())==entry["reading"],"Lectura diferente")
    y=measurement(inbox,rid)
    sums=x.astype(np.int32).reshape(128,2,128,2,3).sum((1,3))
    noise=np.random.default_rng(int(entry["noise_hex"],16)).integers(-1,2,sums.shape)
    ensure(np.array_equal(sums+noise,y),"No se reproduce el ruido")
    return x,y


def classic(y):
    a=np.clip(y/1020,0.,1.).astype(np.float32)
    raw=baseline(a,{"height":256,"width":256,"kind":"down2"},"classic")
    return np.rint(255*raw).astype(np.uint8)


def outputs(y,proposal):
    simple=classic(y)
    collection={"classic":simple,"classic_plus":protect_rgb(simple,y)[0]}
    if proposal is not None:
        from vida_forge.safe_rounding import alternatives
        from vida_forge.windows import blocks,image
        projected=constrain(proposal,y)
        old=certify(proposal,projected,y)[0]
        safe,info=protect_rgb(proposal,y)
        secondary=alternatives(blocks(proposal),y)
        collection.update(native=proposal,projected=projected,certified=old,prudent=safe,
                          forced=image(info.forced.values),cascade=protect_rgb(old,y)[0],
                          shift=protect_rgb(proposal,np.roll(y,1,axis=1))[0])
        collection.update({k:image(secondary[k].values) for k in ("balanced","hybrid","common")})
    return collection


def score(x,output):
    a=x.astype(np.int32)-output.astype(np.int32)
    sse=int((a*a).sum(dtype=np.int64))
    score=float(structural_similarity(x,output,data_range=255,channel_axis=2,
        win_size=7,gaussian_weights=False,use_sample_covariance=True))
    return sse,int(np.abs(a).sum(dtype=np.int64)),score


def execute(base,images,inbox,infer=None):
    records=read(base/"sources.json")
    prepared=read(base/"native.json")
    recordings=read(base/"emitted.json")["rgb"]
    labels=read(base/"aliases.json")
    extra=read(base/"guard.json")["hashes"]
    closed=read(base/"sealed.json")["hashes"]
    for k,n in (("native","native.json"),("estimates","emitted.json"),("secondary","guard.json")):
        ensure(sha((base/n).read_bytes())==closed[k],"Cambio de registro "+k)
    names=sorted(records["entries"],key=lambda item:item["id"])
    ensure(len(names)==len({item["id"] for item in names})==144,"Cobertura incorrecta")
    ensure(sha((inbox/"index.json").read_bytes())==records["input_sha256"],"Otros datos de entrada")
    if infer:
        status=read(infer/"complete.json")
        ensure(status["pairs"]==288 and status["index"]==records["input_sha256"],"GPU sin cerrar")
        for k in ("revision","text","fit","script","nominal"):
            ensure(status[k]==prepared["runs"][k],"Revisión diferente en "+k)
    with (base/"metrics.csv").open(encoding="utf8",newline="") as stream:
        table={(r["id"],int(r["replica"]),r["method"]):r for r in csv.DictReader(stream)}
    ensure(len(table)==3456 and len(labels)==11,"Tabla no íntegra")
    amounts=Counter()
    for j,entry in enumerate(names):
        rid=entry["id"]
        x,y=source(entry,images,inbox)
        for replica,nominal in enumerate(SEEDS):
            raw=None
            if infer:
                folder=infer/("b%04d"%((j*2+replica)//3))
                raw=np.load(folder/(rid+"-"+str(nominal)+".npy"),allow_pickle=False)
                ensure(raw.dtype==np.uint8 and raw.shape==x.shape,"Dimensiones de propuesta")
                ensure(sha(raw.tobytes())==prepared["quadrants"][rid]["candidates"][replica],
                      "Difiere una propuesta, conservar el intento como réplica separada")
            for method,z in outputs(y,raw).items():
                key=f"{rid}-{replica}"
                fingerprint=extra[key+".rgb"] if method=="cascade" else recordings[key+"-"+labels[method]+".rgb"]
                ensure(sha(z.tobytes())==fingerprint,"Difiere la salida "+key+" "+method)
                sse,absolute,ssim=score(x,z)
                r=table[rid,replica,method]
                ensure(int(r["nominal"])==nominal and int(r["seed"])==effective_seed(rid,nominal),
                       "Semilla diferente")
                ensure(sse==int(r["sse"]) and absolute==int(r["absolute"]) and
                       math.isclose(ssim,float(r["ssim"]),rel_tol=0,abs_tol=1e-9),
                       "Difiere una métrica en "+key+" "+method)
                amounts[method]+=1
        if (j+1)%24==0:print("Escenas cotejadas",j+1,flush=True)
    ensure(set(amounts.values())=={288} and len(amounts)==(12 if infer else 2),"Faltan casos")
    return dict(scenes=len(names),outputs=sum(amounts.values()),rows=dict(amounts),
                scope="all measured branches" if infer else "classic, without model weights")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--base",type=Path,default=ROOT/"results/fresh39")
    cli.add_argument("--images",type=Path,required=True)
    cli.add_argument("--inbox",type=Path,required=True)
    cli.add_argument("--infer",type=Path)
    cli.add_argument("--report",type=Path)
    a=cli.parse_args()
    result=execute(a.base,a.images,a.inbox,a.infer)
    if a.report:
        ensure(not a.report.resolve().is_relative_to(ROOT),"Guardar el informe fuera del proyecto")
        with a.report.open("xb") as f:
            f.write((json.dumps(result,sort_keys=True,indent=2)+"\n").encode("utf8"))
    print(json.dumps(result,sort_keys=True))
