"""Atlas privado del lote ya calificado. Nunca copia las fotos al repositorio."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from PIL import Image

from antes import read_y, arr
from cotas import extreme_pair
from inputs_a import ROOT, check, read, sha, unique, encoded, H
from resumen import SPECS, LABELS, table
from vida_forge.windows import blocks, image


def png(path, data):
    check(data.dtype==np.uint8 and data.shape==(256,256,3),"Incompatible RGB")
    if not path.is_file():
        out=BytesIO()
        Image.fromarray(data).save(out,format="PNG",compress_level=2)
        unique(path,out.getvalue())
    # Es una ilustración de la matriz exacta, no la fuente JPEG ni sus metadatos.
    with Image.open(path,formats=["PNG"]) as decoded:
        check(decoded.mode=="RGB" and np.array_equal(data,np.asarray(decoded)), "PNG modificado")
    return sha(path)


def error(x,y):
    return ((blocks(x).astype(np.int32)-blocks(y).astype(np.int32))**2).sum((-2,-1),dtype=np.int32)


def colors(s):
    # El cero se muestra gris. Intensidad no lineal común con tope de 1024 unidades.
    gray=np.array([227.,232.,237.])
    pos=np.array([2.,125.,99.])
    neg=np.array([191.,61.,18.])
    scale=np.where(s==0,0.,0.36+0.64*np.minimum(1.,np.log1p(abs(s))/np.log1p(1024.)))
    target=np.where((s>0)[...,None],pos,neg)
    v=np.rint(gray+scale[...,None]*(target-gray)).astype(np.uint8)
    return v.repeat(2,0).repeat(2,1)


def run(args):
    root=args.out.resolve()
    check(not root.is_relative_to(ROOT),"El atlas se guarda en una carpeta privada")
    records=read(args.public/"sources.json")["entries"]
    data=read(args.public/"audit.json")
    check(not data["fixture"] and data["images"]==len(records)==144,"Solo resultados ya comprobados")
    check(sha(args.public/"metrics.csv")==data["metric_sha256"],"Tabla modificada")
    known={(r["id"],int(r["replica"]),r["method"]):int(r["sse"])
           for r in table(args.public/"metrics.csv")}
    output=read(args.hand/"entrega.json")
    control=read(args.extra/"costes.json")
    labels=read(args.input/"claves.json")
    check(sha(args.input/"claves.json")==output["labels"],"Códigos distintos")
    check(sha(args.hand/"salidas.zip")==output["container"] and
          sha(args.extra/"tramas.zip")==control["container"],"Archivos distintos")
    proof=next(z for z in read(args.public/"bounds.json")["results"]
               if z["label"]=="direct" and z["numerator"]==955 and z["denominator"]==10000)
    hh=sha256()
    photos={}
    total_a=total_b=0
    manifest={}
    def write(name,data):
        manifest[name]=png(root/"media"/name,data)
    with ZipFile(args.hand/"salidas.zip") as a, ZipFile(args.extra/"tramas.zip") as b:
        for i,item in enumerate(sorted(records,key=lambda x:x["id"])):
            rid=item["id"]
            raw=(args.hand/"originales"/(rid+".rgb")).read_bytes()
            check(H(raw)==item["rgb"],"Primera referencia no repetida")
            truth=arr(raw)
            write(f"{rid}/ref.png",truth)
            y=read_y(args.input/"buzon",rid,item["reading"])
            pair=[]
            for rep in range(2):
                key=f"{rid}-{rep}"
                values={m:arr(a.read(f"{key}-{code}.rgb")) for m,code in labels.items()}
                values["cascade"]=arr(b.read(key+".rgb"))
                check(set(values)==set(LABELS),"Métodos incorrectos")
                losses={m:error(truth,x) for m,x in values.items()}
                for m,img in values.items():
                    check(int(losses[m].sum())==known.pop((rid,rep,m)),"Pérdida visual distinta")
                    write(f"{rid}/{rep}/{m}.png",img)
                for m,other in SPECS:
                    write(f"{rid}/{rep}/{m}-{other}.png",colors(losses[other]-losses[m]))
                pair.append(values)
            u,v=[np.stack([blocks(x[k]) for x in pair]) for k in ("certified","prudent")]
            result=extreme_pair(u,v,y,955,10000)
            hh.update(result.witness.tobytes())
            total_a+=result.candidate_sse
            total_b+=result.reference_sse
            check(result.reference_sse>0,"Pérdida nula en el testigo de una foto")
            photos[rid]=100*(1-result.candidate_sse/result.reference_sse)
            alt=image(result.witness)
            write(f"{rid}/alt.png",alt)
            for rep,sample in enumerate(pair):
                change=error(alt,sample["certified"])-error(alt,sample["prudent"])
                write(f"{rid}/{rep}/alternate.png",colors(change))
            if (i+1)%12==0:print(i+1,"/ 144",len(manifest),"PNG",flush=True)
    check(len(manifest)==144*(2+2*(len(LABELS)+len(SPECS)+1)) and not known,"Faltan casos")
    check(hh.hexdigest()==proof["witness"] and total_b==proof["ref_sse"] and total_a==proof["candidate_sse"],
          "La alternativa visual no es la misma que se verificó al fijar los resultados")
    unique(root/"alternativas.json",encoded(dict(per_photo=photos,signature=hh.hexdigest(),
          images=len(manifest),overall=100*(1-total_a/total_b),scale="SSE_RGB_log1p_1024")))
    unique(root/"huellas.json",encoded(manifest))
    print("Recortes y mapas validados",len(manifest))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for k in ("public","input","hand","extra","out"):cli.add_argument("--"+k,type=Path,required=True)
    run(cli.parse_args())
