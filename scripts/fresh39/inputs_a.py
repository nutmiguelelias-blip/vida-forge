"""R39. Confirmar las realizaciones y preparar el primer buzón.

Solo copia candidatos y lecturas de los identificadores previstos. No recibe originales,
claves del custodio, calificaciones históricas ni tasas a las que aspirar.
"""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import re
import secrets
import numpy as np

from scripts.window_input import ROOT, SEEDS, read, sha, effective_seed, condition
from vida_forge.window_policy import pack
from vida_forge.windows import blocks

METHODS=("native","certified","projected","common","hybrid","balanced","forced",
         "prudent","shift","classic","classic_plus")
SHARED=("windows.py","window_policy.py","window_robust.py","safe_rounding.py",
        "safe_band.py","restore.py","__init__.py")
SOURCE=Path(__file__).resolve().parent


def check(ok, why):
    if not ok:raise ValueError(why)


def unique(p,raw):
    p.parent.mkdir(exist_ok=True,parents=True)
    if p.is_file():
        check(p.read_bytes()==raw,"No se puede sobrescribir material")
    else:
        with p.open('xb') as h:h.write(raw)


def encoded(d):
    return (json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def H(b):return sha256(b).hexdigest()


def new_aliases(path):
    if path.is_file():
        m=read(path)
    else:
        names=[f"C{i:02d}" for i in range(len(METHODS))]
        secrets.SystemRandom().shuffle(names)
        m=dict(zip(METHODS,names))
        unique(path,encoded(m))
    check(set(m)==set(METHODS) and len(set(m.values()))==11, "Alias inválidos")
    return m


def code_for_a(target):
    for name in SHARED:
        unique(target/"vida_forge"/name,(ROOT/"vida_forge"/name).read_bytes())
    for name in ("emisor.py", "precinto.py"):
        unique(target/name, (SOURCE/name).read_bytes())


def materials(inbox, infer, dest, declaration):
    commit=read(declaration)
    check(sha(inbox/"index.json")==commit["index"],"Buzón sustituido")
    sample=read(inbox/"index.json")
    check(len(sample)==144 and all(re.fullmatch("[a-f0-9]{24}",r) for r in sample),
          "Tamaño de panel erróneo")
    done=read(infer/"complete.json")
    check(done["index"]==commit["index"] and done["pairs"]==288 and len(done["batches"])==96,
          "Faltan salidas")
    check(done["script"]==sha(SOURCE/"infer39.py"),"Código de generación distinto")
    check(done["revision"]=="a3b4f4849157f664bdbc776fd7453c2783562f4d","Revisión incorrecta")
    check(done["text"]=="11f29563fc3d05287b54bcf71b67d22932c92fbd4ca9e7cbca263441a2c7c38b","Texto distinto")
    check(done["fit"]=="0c51a2fa745345cbc4d26e46225350847e285a34dfbf93be03dc26f04427bbd5","Ajuste distinto")
    target=dest/"buzon"
    records={n:dict(input=sample[n],candidates=[None,None]) for n in sample}
    pairs=list(product(sorted(sample),SEEDS))
    times,latents=[],{}
    for i in range(96):
        name=f"b{i:04d}"
        f=infer/name
        check(sha(f/"complete.json")==done["batches"][name],"Bitácora de generación diferente")
        trace=read(f/"complete.json")
        history=trace["history"]
        ident=trace["identity"]
        check(ident["single"] is False and (ident["text"],ident["fit"],ident["model"])==
              (done["text"],done["fit"],done["revision"]),"Composición diferente")
        check([h["step"] for h in history]==list(range(44,50)),"No hay seis pasos")
        check([(t["id"],t["nominal"]) for t in ident["rows"]]==pairs[3*i:3*i+3],"Se alteró el orden")
        times.append(dict(batch=i,steps_s=[t["seconds"] for t in history],
               peak_bytes=trace["peak"],reserve_bytes=trace["reserved"],
               setup_s=trace["setup_s"],decode_s=trace["decode_s"],rss_bytes=trace["rss"]))
        for t in ident["rows"]:
            rid=t["id"]
            nominal=t["nominal"]
            rep=SEEDS.index(nominal)
            key=f"{rid}-{nominal}"
            item=trace["images"][key]
            check(t["input_hash"]==sample[rid] and t["seed"]==effective_seed(rid,nominal),
                  "Lectura o semilla diferente")
            yfile=inbox/(rid+".sum")
            check(sha(yfile)==sample[rid],"Discrepancia de entrada")
            unique(target/yfile.name,yfile.read_bytes())
            arr=f/(key+".npy")
            check(sha(arr)==item["file"],"Discrepancia de predicción")
            a=np.load(arr,allow_pickle=False)
            check(a.shape==(256,256,3) and a.dtype==np.uint8 and item["rgb"]==H(a.tobytes()),
                  "Formato de salida")
            unique(target/f"{rid}-{rep}.rgb",a.tobytes())
            records[rid]["candidates"][rep]=item["rgb"]
            latents[f"{rid}-{rep}"]=dict(noise=t["noise"],anchor=t["anchor_tensor"],effective=t["seed"])
    check(len(latents)==288 and len({q["noise"] for q in latents.values()})==288,"Ruido duplicado")
    check(all(latents[rid+"-0"]["anchor"]==latents[rid+"-1"]["anchor"] for rid in records),"Condiciones distintas")
    unique(target/"indice.json",encoded(records))
    code_for_a(dest)
    new_aliases(dest/"claves.json")
    doc=dict(runs=done,quadrants=records,times=times,
             latent_hashes=latents,aliases=sha(dest/'claves.json'),inputs=sha(target/"indice.json"),
             closing=sha(infer/"complete.json"))
    unique(dest.parent/"cierre-inferencia.json",encoded(doc))
    print(json.dumps(dict(inputs=len(records),outputs=2*len(records),peak=max(t["peak_bytes"] for t in times),
            steps_s=sum(sum(t["steps_s"]) for t in times),closing=H(encoded(doc))),indent=2))


def synthetic(dest,n=6):
    # Patrón de prueba aislado. El directorio del ensayo real no se acepta aquí.
    check(dest.name.startswith("sim-"),"La prueba de software debe ir en una carpeta sim-")
    rng=np.random.default_rng(41877)
    out=dest/"pruebaA"
    inp=out/"buzon"
    truth=dest/"valores"
    records={}
    for j in range(n):
        rid=H(("fixture"+str(j)).encode())[:24]
        x=rng.integers(0,256,(256,256,3),dtype=np.uint8)
        if j%3==1:x[:200]=4
        if j%3==2:x[:,110:,:]=0
        y=blocks(x).sum(-1,dtype=np.int64)+rng.integers(-1,2,(128,128,3))
        raw=pack(y+1,10)
        unique(inp/(rid+".sum"),raw)
        candidates=[]
        for rep in range(2):
            p=np.clip(np.asarray(condition(y),int)+rng.integers(-10,11,x.shape),0,255).astype(np.uint8)
            if j%3==1:p[:190]=4
            unique(inp/f"{rid}-{rep}.rgb",p.tobytes())
            candidates.append(H(p.tobytes()))
        unique(truth/(rid+".rgb"),x.tobytes())
        records[rid]=dict(input=H(raw),candidates=candidates)
    unique(inp/"indice.json",encoded(records))
    code_for_a(out)
    new_aliases(out/"claves.json")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--fixture",action="store_true")
    cli.add_argument("--out",type=Path,required=True)
    for key in ("inbox","infer","gate"):cli.add_argument("--"+key,type=Path)
    a=cli.parse_args()
    check(not a.out.resolve().is_relative_to(ROOT),"La salida queda fuera del repositorio")
    if a.fixture:synthetic(a.out)
    else:materials(a.inbox,a.infer,a.out,a.gate)
