"""G34. Las dos rondas, los controles y el receptor se ejecutan por separado."""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from time import perf_counter
from urllib.parse import urlsplit
from urllib.request import urlopen, Request

import numpy as np
from PIL import Image,ImageOps

from scripts.window_input import ROOT, read, save, sha
from scripts.fetch_data import verify
from scripts.rate_run import calibration, spec
from scripts.rate_transfer import fixed_mask
from scripts.seq_common import ALL as PRIOR, HISTORY, check, play, sources, training
from scripts.seq_run import controls, budget, amount, machine
from vida_forge import rates as rr
from vida_forge.wave import Calibration, Protocol, MODES, DRAWS
from vida_forge.window_policy import pack, unpack, named_seed, SENSOR
from vida_forge.windows import blocks

META = ROOT/"data/wave-commons.json"
ALPHA = "e63de168b7d5d22987a4876866a7585c88e072702b25ecd68c98d7d85c8df572"
FIXED = ("results/wave/prediction.md","data/wave-commons.json","scripts/wave_run.py",
         "vida_forge/wave.py","scripts/wave_score.py","scripts/wave_catalog.py",
         "scripts/seq_common.py","scripts/seq_run.py","scripts/seq_sensor.py",
         "scripts/rate_transfer.py","scripts/small_report.py","scripts/fetch_data.py",
         "vida_forge/sequence.py","vida_forge/sequence_wire.py","docs/WAVE-TEST.md","review/source_overlap.py")
FAMILIES = ("mountains","forests","waterfalls","flowers","fruit","bridges","ships","buildings")
TAGS = tuple(f"{k}-{d}" for k,d in DRAWS)
OUTPUTS = (*PRIOR,*TAGS)
STAGE = "G34"


def digest(raw):
    return sha256(raw).hexdigest()


def seal(data):
    return digest(json.dumps(data,sort_keys=True,separators=(",",":")).encode())


def fingerprint():
    return {**spec(),**{k:sha(ROOT/k) for k in FIXED}}


def parameters():
    return {k:dict(**asdict(v),budget=v.budget()) for k,v in MODES.items()}


def catalog():
    records=read(META)["items"]
    check(Counter(r["group"] for r in records)==Counter({t:10 for t in FAMILIES}),
          "Las ocho categorías de la selección son necesarias")
    for field in ("id","pageid","sha256","parent_sha1"):
        check(len({r[field] for r in records})==80,"Registro repetido")
    for row in records:
        rid=row["id"]
        check(re.fullmatch("wm-[0-9]+",rid) and row["path"]==rid+".jpg"
              and urlsplit(row["url"]).hostname in ("thumb.wikimedia.org","upload.wikimedia.org")
              and urlsplit(row["url"]).scheme=="https" and row["bytes"]<=2_000_000
              and row["license_url"].startswith("https://creativecommons.org/")
              and row["author"],"Recurso ajeno al catálogo")
    return records


def outside(folder):
    check(not folder.resolve().is_relative_to(ROOT),"Los materiales se guardan fuera del repositorio")
    folder.mkdir(exist_ok=True,parents=True)


def prepare(folder, exam, download=False):
    """La primera lectura y la clave emplean las mismas posiciones de 2 × 2."""
    outside(folder)
    outside(exam)
    stop=exam/"commitment.json"
    check(not stop.exists(),"La entrada ya está cerrada")
    vault=exam/"vault"
    inbox=exam/"inbox"
    for d in (vault,inbox):
        d.mkdir(exist_ok=True)
    reserved,public={},{}
    for i,row in enumerate(catalog()):
        rid=row["id"]
        path=folder/row["path"]
        if not path.exists() and download:
            req=Request(row["url"],headers={"User-Agent":"VIDA-Forge/0.2 (photographic benchmark)"})
            with urlopen(req,timeout=40) as source:
                check(urlsplit(source.geturl()).hostname in ("thumb.wikimedia.org","upload.wikimedia.org"),
                      "Proveedor inesperado")
                data=source.read(row["bytes"]+1)
                verify(data,row)
                path.write_bytes(data)
            from time import sleep
            sleep(1)
        data=path.read_bytes()
        verify(data,row)
        with Image.open(BytesIO(data),formats=["JPEG"]) as pic:
            x=np.asarray(ImageOps.fit(ImageOps.exif_transpose(pic).convert("RGB"),
                (256,256),Image.Resampling.LANCZOS)).copy()
        z=blocks(x)
        y=SENSOR.primary(z)
        y=y+np.random.default_rng(named_seed("seq-validation",rid)).integers(-1,2,y.shape)
        aux=SENSOR.auxiliary(z)
        aux=aux+np.random.default_rng(named_seed("g34-aux",rid)).integers(-1,2,y.shape)
        q=inbox/(rid+".sum")
        f=vault/(rid+".npy")
        g=vault/(rid+".aux")
        q.write_bytes(pack(y+1,10))
        g.write_bytes(pack(aux+1,27))
        np.save(f,x,allow_pickle=False)
        reserved[rid]=dict(x=sha(f),aux=sha(g))
        public[rid]=sha(q)
        if (i+1)%10==0:
            print("Registro",i+1,flush=True)
    save(vault/"reference.json",reserved)
    save(inbox/"index.json",public)
    save(stop,dict(protocol=STAGE,images=len(public),files=fingerprint(),modes=parameters(),
                   calibration_digest=ALPHA,inbox=sha(inbox/"index.json"),reference=sha(vault/"reference.json")))
    print("Compromiso",sha(stop))


def registry(exam, expected):
    p=exam/"commitment.json"
    check(sha(p)==expected,"Compromiso distinto")
    meta=read(p)
    check(meta["protocol"]==STAGE and meta["files"]==fingerprint() and meta["modes"]==parameters()
          and meta["calibration_digest"]==ALPHA,"Cambió el protocolo")
    keyfile=exam/"vault/reference.json"
    check(sha(keyfile)==meta["reference"] and sha(exam/"inbox/index.json")==meta["inbox"],
          "Buzón o catálogo alterado")
    meta=read(keyfile)
    check(set(meta)=={row["id"] for row in catalog()},"Faltan originales")
    return meta


def y_only(inbox,rid):
    q=inbox/(rid+".sum")
    check(sha(q)==read(inbox/"index.json")[rid],"Primera lectura distinta")
    y=unpack(q.read_bytes(),(128,128,3),10)-1
    check(y.min()>=-1 and y.max()<=1021,"Lectura imposible")
    return y


def source(exam,rid,index):
    f=exam/"vault"/(rid+".npy")
    aux=exam/"vault"/(rid+".aux")
    check(sha(f)==index[rid]["x"] and sha(aux)==index[rid]["aux"],"Referencia distinta")
    return np.load(f,allow_pickle=False),unpack(aux.read_bytes(),(128,128,3),27)-1


def learn(folder):
    bank=training(folder)
    cal=Calibration.fit(bank.weights,[(x,y) for _,x,y in sources(folder)])
    check(cal.digest()==ALPHA,"La calibración no se reprodujo. Comprueba versiones e hilos.")
    return bank,cal


def key_rgb(img):
    check(img.dtype==np.uint8 and img.shape==(256,256,3),"RGB inesperado")
    return digest(img.tobytes())


def sender(x,y,aux,rid,bank,cal):
    from vida_forge.wave import Sensor
    from scripts.seq_sensor import sender as binary
    times={}
    t=perf_counter()
    initial,data,queries,times["context_detail"]=play(bank,y,oracle=binary(x,y))
    times["context"]=perf_counter()-t
    t=perf_counter()
    mask=fixed_mask(y,rid)
    # Internamente la lectura puede ser −1. El desplazamiento pertenece al transporte.
    data["edge"]=pack(mask,1)+pack(aux[mask]+1,27)
    prior=rr.Sender(x,calibration())
    for k in HISTORY:
        data[k]=prior.encode(k,1,rid)
    times["sources"]=perf_counter()-t
    for k,v in data.items():
        check(len(v)==amount(k),"Control de precio distinto")
    expected={name:key_rgb(rgb) for name,(rgb,_,_) in initial.items()}
    t=perf_counter()
    protocol=Protocol(y,cal)
    sensor=Sensor(x)
    check(np.array_equal(protocol.base,initial["prior"][0]),"Cambió el predictor de contexto")
    times["optics_setup"]=perf_counter()-t
    photons={}
    for mode,j in DRAWS:
        tag=f"{mode}-{j}"
        m=MODES[mode]
        t=perf_counter()
        ask,photons[tag]=sensor.probe(m,m.seed(rid,j))
        z,data[tag],queries[tag]=protocol.run(m,ask=ask)
        times[tag]=perf_counter()-t
        expected[tag]=key_rgb(z)
    return data,dict(questions=seal(queries),expected=seal(expected),counts=photons),times


def reader(y,rid,packet,bank,cal):
    """Cálculo sin argumento de escena, claves, respuestas esperadas o puntuaciones."""
    times={}
    t=perf_counter()
    primary,_,queries,times["context_detail"]=play(bank,y,packet=packet)
    times["context"]=perf_counter()-t
    t=perf_counter()
    answers=controls(y,rid,packet,primary["prior"][0])
    times["prior"]=perf_counter()-t
    answers.update({k:v[0] for k,v in primary.items()})
    expected={k:key_rgb(v[0]) for k,v in primary.items()}
    t=perf_counter()
    protocol=Protocol(y,cal)
    times["optics_setup"]=perf_counter()-t
    for k,j in DRAWS:
        name=f"{k}-{j}"
        t=perf_counter()
        answers[name],_,queries[name]=protocol.run(MODES[k],payload=packet(name))
        times[name]=perf_counter()-t
        expected[name]=key_rgb(answers[name])
    check(set(answers)==set(OUTPUTS),"Faltan predicciones")
    return answers,dict(questions=seal(queries),expected=seal(expected)),times


def write_item(folder,rid,values,suffix):
    stamps={}
    for name,obj in values.items():
        p=folder/rid/(name+suffix)
        if suffix==".bin":
            p.write_bytes(obj)
        else:
            np.save(p,obj,allow_pickle=False)
        stamps[name]=sha(p)
    return stamps


def check_item(folder,rid,item,suffix):
    for name,h in item["hashes"].items():
        check(re.fullmatch(r"[a-z0-9_-]+",name) and sha(folder/rid/(name+suffix))==h,
              "Un archivo cambió después del cierre")


def verify_record(inbox,folder,receipt):
    f=folder/"packets.json"
    check(sha(f)==receipt,"Cambió la transcripción")
    doc=read(f)
    check(doc["protocol"]==STAGE and doc["files"]==fingerprint()
          and doc["inbox"]==sha(inbox/"index.json")
          and set(doc["items"])=={row["id"] for row in catalog()},"Versión o muestra distinta")
    return doc


def run(*, emitting, training_dir, folder, messages, control, exam=None, inbox=None):
    if emitting:
        inbox=exam/"inbox"
        meta=registry(exam,control)
        original=control
    else:
        record=verify_record(inbox,messages,control)
        original=record["commitment"]
    outside(folder)
    digest_file=folder/("packets.json" if emitting else "predictions.json")
    check(not digest_file.exists(),"Ya se cerró esta etapa")
    stamp=fingerprint()
    now=perf_counter()
    bank,cal=learn(training_dir)
    setup=perf_counter()-now
    items,costs={},{}
    stage= "send" if emitting else "receive"
    suffix=".bin" if emitting else ".npy"
    for i,row in enumerate(catalog()):
        rid=row["id"]
        (folder/rid).mkdir(exist_ok=True)
        state=folder/rid/"done.json"
        signature=seal([control,stage,rid,stamp,ALPHA])
        if state.exists():
            prev=read(state)
            check(prev["signature"]==signature,"Registro de otra corrida")
            check_item(folder,rid,prev["item"],suffix)
            items[rid],costs[rid]=prev["item"],prev["costs"]
            print(stage,i+1,"verificado",flush=True)
            continue
        t=perf_counter()
        y=y_only(inbox,rid)
        if emitting:
            x,aux=source(exam,rid,meta)
            outputs,log,details=sender(x,y,aux,rid,bank,cal)
        else:
            item=record["items"][rid]
            check_item(messages,rid,item,".bin")
            def packet(k):
                return (messages/rid/(k+".bin")).read_bytes()
            outputs,log,details=reader(y,rid,packet,bank,cal)
            check(log["expected"]==item["expected"] and log["questions"]==item["questions"],
                  "Una pregunta o una reconstrucción no se pudo repetir")
        hashes=write_item(folder,rid,outputs,suffix)
        items[rid]=dict(hashes=hashes,**log)
        costs[rid]=dict(total=perf_counter()-t,steps=details)
        save(state,dict(signature=signature,item=items[rid],costs=costs[rid]))
        print(stage,i+1,"/ 80",round(costs[rid]["total"],2),"s",flush=True)
    check(fingerprint()==stamp,"Se modificó el código durante el proceso")
    for rid,entry in items.items():
        check_item(folder,rid,entry,suffix)
    save(folder/"timing.json",dict(runtime=machine(),training_s=setup,items=costs,
         last_session=perf_counter()-now,closed_utc=datetime.now(timezone.utc).isoformat()))
    save(digest_file,dict(protocol=STAGE,stage=stage,files=stamp,commitment=original,
                          source=control,inbox=sha(inbox/"index.json"),items=items))
    print(stage,sum(len(x["hashes"]) for x in items.values()),sha(digest_file),flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest="stage",required=True)
    for op,args in {"prepare":("data","exam"),"send":("training","exam","messages"),
                    "receive":("training","inbox","messages","out")}.items():
        c=sub.add_parser(op)
        for k in args:
            c.add_argument("--"+k,type=Path,required=True)
        if op=="prepare":
            c.add_argument("--download",action="store_true")
        else:
            c.add_argument("--lock",required=True)
    a=cli.parse_args()
    if a.stage=="prepare":
        prepare(a.data,a.exam,a.download)
    elif a.stage=="send":
        run(emitting=True,training_dir=a.training,folder=a.messages,exam=a.exam,
            messages=None,control=a.lock)
    else:
        run(emitting=False,training_dir=a.training,folder=a.out,inbox=a.inbox,
            messages=a.messages,control=a.lock)
