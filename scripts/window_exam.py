"""Custodia del examen G28. El ejecutor de inferencia solo recibe el buzón de sumas."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import secrets
from urllib.request import urlopen
from urllib.parse import urlsplit

import numpy as np
from PIL import Image, ImageOps

from scripts.fetch_data import verify, distance
from vida_forge.window_chart import layout
from vida_forge.window_policy import SENSOR,pack,unpack
from vida_forge.windows import blocks

ROOT=Path(__file__).resolve().parents[1]
META=ROOT/"data/window-photos.json"
CFG=ROOT/"data/window-reconstruction.json"


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def save(p,record):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix(p.suffix+".tmp")
    tmp.write_text(json.dumps(record,indent=2,ensure_ascii=False)+"\n",encoding="utf8",newline="\n")
    tmp.replace(p)


def sha(p):
    return sha256(p.read_bytes()).hexdigest()


def check(ok, why):
    if not ok:
        raise ValueError(why)


def load_photos(directory,download=False):
    directory=Path(directory).resolve()
    check(not directory.is_relative_to(ROOT),"Se requieren archivos externos")
    directory.mkdir(exist_ok=True,parents=True)
    seen=[]
    items=read(META)["items"]
    old=[x for f in ("manifest.json","museum.json") for x in read(ROOT/"data"/f)["items"]]
    for field in ("sha256","id"):
        check(len({x[field] for x in old+items})==54,"Posible duplicación")
    for record in items:
        url=urlsplit(record["url"])
        check(record["license"]=="CC0-1.0" and url.scheme=="https" and
              url.netloc in ("raw.githubusercontent.com","ids.si.edu") and
              re.fullmatch(r"[a-z0-9-]+\.(png|jpg)",record["path"]) and
              0<record["bytes"]<=3_000_000,"Registro fuera del protocolo")
        path=(directory/record["path"]).resolve()
        check(path.is_relative_to(directory),"Ruta inesperada")
        if not path.exists() and download:
            with urlopen(record["url"],timeout=45) as s:
                content=s.read(record["bytes"]+1)
            verify(content,record)
            path.write_bytes(content)
        fp=verify(path.read_bytes(),record)
        check(not any(distance(fp,k)<=9 for k in seen),"Posible escena duplicada")
        seen.append(fp)
        with Image.open(path) as src:
            img=ImageOps.fit(ImageOps.exif_transpose(src).convert("RGB"),(256,256),Image.Resampling.LANCZOS)
            yield record["id"],record["group"],np.asarray(img).copy()


def derive(key, name):
    return sha256(bytes.fromhex(key)+b"/"+name.encode("ascii")).hexdigest()


def scenes(data, key, download):
    yield from load_photos(data,download)
    for j in range(4):
        name="pattern-"+str(j)
        x,_=layout(int(derive(key,"truth/"+name),16))
        yield name,"synthetic",x


def prepare(run, data, replay=None, download=False):
    check(not run.resolve().is_relative_to(ROOT),"Examen fuera del repositorio")
    check(not (run/"commitment.json").exists(),"La preparación ya está cerrada")
    vault,inbox=run/"vault",run/"inbox"
    for d in (vault,inbox):
        d.mkdir(exist_ok=True,parents=True)
    pending=vault/"private.json"
    if pending.exists():
        key=read(pending)["key"]
        check(replay is None or replay==key,"Semilla de reanudación incorrecta")
    else:
        key=replay if replay is not None else secrets.token_hex(32)
        check(bool(re.fullmatch("[a-f0-9]{64}",key)),"La clave requiere 32 bytes hexadecimales")
        save(pending,dict(key=key))
    catalog,queue={},{}
    for name,group,x in scenes(data,key,download):
        ref=blocks(x)
        rid=derive(key,"opaque/"+name)[:24]
        check(rid not in catalog,"Colisión de identificadores")
        rng=np.random.default_rng(int(derive(key,"noise/"+name),16))
        s=SENSOR.primary(ref)
        t=SENSOR.auxiliary(ref)
        noisy=s+rng.integers(-1,2,s.shape)
        auxiliary=t+rng.integers(-1,2,s.shape)
        query=inbox/(rid+".sum")
        answer=vault/(rid+".aux")
        truth=vault/(rid+".npy")
        query.write_bytes(pack(noisy+1,10))
        answer.write_bytes(pack(auxiliary+1,27))
        np.save(truth,x,allow_pickle=False)
        queue[rid]=sha(query)
        catalog[rid]=dict(name=name,group=group,reference=sha(truth),answer=sha(answer))
    check(len(catalog)==20, "Se necesitan 20 escenas")
    save(vault/"key.json",dict(key=key,scenes=dict(sorted(catalog.items()))))
    save(inbox/"index.json",dict(sorted(queue.items())))
    names=["data/window-photos.json","data/window-reconstruction.json",
           "scripts/window_exam.py","scripts/fetch_data.py","vida_forge/windows.py",
           "vida_forge/window_policy.py","vida_forge/window_chart.py"]
    commitment=dict(protocol="G28",scenes=len(queue),shape=[256,256,3],
                    key=sha(vault/"key.json"),inbox=sha(inbox/"index.json"),
                    files={k:sha(ROOT/k) for k in names})
    save(run/"commitment.json",commitment)
    print("Commit",sha(run/"commitment.json"),commitment["scenes"])


def verify_exam(run):
    c=read(run/"commitment.json")
    check(sha(run/"inbox/index.json")==c["inbox"] and sha(run/"vault/key.json")==c["key"],
          "Cambió el compromiso")
    for k,h in c["files"].items():
        path=(ROOT/k).resolve()
        check(path.is_relative_to(ROOT) and sha(path)==h,"Cambió el código del sensor")
    key=read(run/"vault/key.json")
    inbox=read(run/"inbox/index.json")
    check(len(inbox)==20 and inbox.keys()==key["scenes"].keys(),"Escena ausente")
    for rid,s in key["scenes"].items():
        check(re.fullmatch("[a-f0-9]{24}",rid) and sha(run/"inbox"/(rid+".sum"))==inbox[rid],
              "Cambió una lectura")
        check(sha(run/"vault"/(rid+".npy"))==s["reference"] and
              sha(run/"vault"/(rid+".aux"))==s["answer"],"Cambió la reserva")
    return key


def deliver(run, requests, target):
    """Entrega solo la segunda lectura de los bloques ya elegidos, nunca el original."""
    verify_exam(run)
    lock=read(requests/"request-lock.json")
    check(lock["inbox"]==sha(run/"inbox/index.json"),"Buzón distinto")
    check(not (target/"reply-lock.json").exists(),"Ya se emitieron las respuestas")
    target.mkdir(exist_ok=True,parents=True)
    signed={}
    for filename,h in sorted(lock["masks"].items()):
        check(bool(re.fullmatch(r"[0-9a-f]{24}-[a-z0-9_]+-[a-z_]+\.mask",filename)),
              "Nombre de solicitud desconocido")
        rid=filename.split("-")[0]
        path=requests/filename
        check(sha(path)==h,"Pregunta modificada")
        mask=unpack(path.read_bytes(),(128,128),1).astype(bool)
        check(int(mask.sum())==1638,"Presupuesto de 10 % excedido o incompleto")
        aux=unpack((run/"vault"/(rid+".aux")).read_bytes(),(128,128,3),27)
        out=target/(filename[:-5]+".reply")
        out.write_bytes(pack(aux[mask],27))
        signed[out.name]=sha(out)
    save(target/"reply-lock.json",dict(requests=sha(requests/"request-lock.json"),packets=signed))
    print(len(signed),"paquetes entregados")


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("step",choices=("prepare","validate","deliver"))
    parser.add_argument("--run",type=Path,required=True)
    parser.add_argument("--data",type=Path)
    parser.add_argument("--download",action="store_true")
    parser.add_argument("--replay")
    parser.add_argument("--requests",type=Path)
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    if args.step=="prepare":
        prepare(args.run,args.data,args.replay,args.download)
    elif args.step=="validate":
        print("OK",len(verify_exam(args.run)["scenes"]))
    else:
        deliver(args.run,args.requests,args.out)
