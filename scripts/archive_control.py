"""Control posterior de archivo libre. El canal ya no exige guardar las sumas."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from time import perf_counter
import csv
import json
import struct
import sys
import zlib

import numpy as np
from PIL import Image, ImageFile, features, __version__ as pillow_version

ROOT=Path(__file__).resolve().parents[1]
TOTAL=63_488
PROTECTED=TOTAL*14//16
BUDGETS={"free":TOTAL,"protected":PROTECTED-8}
FORMATS={"jpeg420":1,"jpeg444":2,"webp":3}


def require(ok,why):
    if not ok:
        raise ValueError(why)


def read(file):
    return json.loads(file.read_text(encoding="utf8"))


def protected(payload, name, seed):
    """Ida y vuelta con perturbación entera independiente en cada palabra de 16 bits."""
    require(0<len(payload)<=BUDGETS["protected"],"Tamaño")
    record=struct.pack(">BBHI",1,FORMATS[name],len(payload),zlib.crc32(payload))+payload
    tape=record.ljust(PROTECTED,b"\x00")
    bits=np.unpackbits(np.frombuffer(tape,dtype=np.uint8))
    symbols=bits.reshape(-1,14).astype(np.int64) @ (1 << np.arange(13,-1,-1))
    noise=np.random.default_rng(seed).integers(-1,2,len(symbols))
    wire=(symbols*3+1+noise).astype(">u2").tobytes()
    require(len(wire)==TOTAL,"Presupuesto de canal")
    decoded=np.frombuffer(wire,dtype=">u2").astype(np.int64)//3
    back=np.packbits(((decoded[:,None] >> np.arange(13,-1,-1))&1).astype(np.uint8)).tobytes()
    version,kind,n,crc=struct.unpack(">BBHI",back[:8])
    file=back[8:8+n]
    require((version,kind)==(1,FORMATS[name]) and file==payload and
            zlib.crc32(file)==crc and not any(back[8+n:]), "Archivo distinto")
    return file


def decoded(raw):
    with Image.open(BytesIO(raw)) as y:
        require(y.size==(256,256),"Dimensión distinta")
        return np.asarray(y.convert("RGB")).copy()


def loss(a,b):
    # Todas las imágenes son de ocho bits. Se evita el desbordamiento al restar.
    diff=a.astype(np.int32)-b
    return int(np.square(diff).sum(dtype=np.int64))


def options(photo,key):
    # Se comunica el archivo completo elegido. No es necesario inferir la calidad.
    for level in range(1 if key.startswith("jpeg") else 0,101):
        buf=BytesIO()
        if key.startswith("jpeg"):
            # libjpeg debe escribir el flujo optimizado completo en un bloque.
            before=ImageFile.MAXBLOCK
            try:
                ImageFile.MAXBLOCK=max(before,1<<20)
                photo.save(buf,format="JPEG",quality=level,optimize=True,
                           subsampling=2 if key=="jpeg420" else 0)
            finally:
                ImageFile.MAXBLOCK=before
        else:
            photo.save(buf,format="WEBP",quality=level,method=4,lossless=False)
        yield str(level),buf.getvalue()
    if key=="webp":
        buf=BytesIO()
        photo.save(buf,format="WEBP",method=4,lossless=True)
        yield "lossless",buf.getvalue()


def evaluate(x,key,rid,group):
    photo=Image.fromarray(x)
    best={}
    tried=0
    for q, payload in options(photo,key):
        tried+=1
        if len(payload)>TOTAL:
            continue
        sse=loss(x,decoded(payload))
        for profile,budget in BUDGETS.items():
            if len(payload)>budget:
                continue
            value=(sse,len(payload),q)
            if profile not in best or value<best[profile][0]:
                best[profile]=(value,payload)
    require(set(best)==set(BUDGETS),"Hay archivos que no caben")
    for profile,((sse,length,q),raw) in best.items():
        if profile=="protected":
            raw=protected(raw,key,int(sha256((key+"/"+rid).encode()).hexdigest()[:16],16))
        require(loss(x,decoded(raw))==sse,"Reconstrucción irreproducible")
        yield dict(id=rid,group=group,profile=profile,method=key,quality=q,attempts=tried,
                   file_bytes=length,budget=BUDGETS[profile],wire_limit=TOTAL,
                   sse=sse,mse=sse/x.size,sha256=sha256(raw).hexdigest())


def run(lab,out):
    require(not out.resolve().is_relative_to(ROOT),"Resultados locales en otra carpeta")
    # Se abre después del dictamen de los dos protocolos originales.
    previous=ROOT/"results"/"digital"
    require(read(previous/"review.json")["ok"] and read(ROOT/"results/wave/review.json")["ok"],
            "Faltan comprobaciones anteriores")
    with (previous/"photos.csv").open(encoding="utf8",newline="") as f:
        rows=list(csv.DictReader(f))
    references=read(lab/"wave-exam/vault/reference.json")
    require(len(rows)==80 and all(r["used"]=="True" for r in rows),"Cohorte no válida")
    out.mkdir(exist_ok=True,parents=True)
    total=0
    for i,r in enumerate(rows):
        rid=r["id"]
        source=lab/"wave-exam/vault"/(rid+".npy")
        file=out/(rid+".json")
        fingerprint=sha256(Path(__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
        if file.exists():
            checkpoint=read(file)
            require(checkpoint["code"]==fingerprint and checkpoint["source"]==references[rid]["x"],
                    "La ejecución previa usó otras entradas")
        else:
            start=perf_counter()
            require(sha256(source.read_bytes()).hexdigest()==references[rid]["x"],"Fuente incorrecta")
            x=np.load(source,allow_pickle=False)
            require(x.shape==(256,256,3) and x.dtype==np.uint8,"Datos de otra prueba")
            records=[rec for key in FORMATS for rec in evaluate(x,key,rid,r["group"])]
            checkpoint=dict(code=fingerprint,source=references[rid]["x"],records=records,seconds=perf_counter()-start)
            temp=file.with_suffix(".tmp")
            temp.write_text(json.dumps(checkpoint),encoding="utf8")
            temp.replace(file)
        total+=checkpoint["seconds"]
        if (i+1)%10==0:
            print("Archivos evaluados",i+1,round(total,2),flush=True)
    dest=out/"files.csv"
    require(not dest.exists(),"Resultado cerrado")
    records=[x for r in rows for x in read(out/(r["id"]+".json"))["records"]]
    with dest.open("x",encoding="utf8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    stats=dict(scope="post hoc whole-file experiment without mandatory measurements",n=80,
               code=fingerprint,inputs=sha256((previous/"photos.csv").read_bytes()).hexdigest(),
               hash=sha256(dest.read_bytes()).hexdigest(),sender_seconds=total,
               python=sys.version.split()[0],pillow=pillow_version,numpy=np.__version__,
               codecs={k:features.version(k) for k in ("jpg","libjpeg_turbo","webp")})
    with (out/"metadata.json").open("x",encoding="utf8",newline="\n") as f:
        f.write(json.dumps(stats,indent=2)+"\n")
    print(len(records),"comprobaciones",stats["hash"])


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--lab",type=Path,required=True)
    cli.add_argument("--out",type=Path,required=True)
    a=cli.parse_args()
    run(a.lab,a.out)
