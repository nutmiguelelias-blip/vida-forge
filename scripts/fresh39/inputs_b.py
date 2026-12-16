"""Entrega autorizada del primer emisor al juez. No revela la tabla de alias."""
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import json
import shutil
import numpy as np
from PIL import Image, ImageOps
from inputs_a import unique, encoded, H, check, read, sha, SOURCE, ROOT, METHODS


def delivery(folder,box):
    # Este paso solo se hace después de cerrar y archivar la caja emisora.
    res=read(box/"resultado.json")
    report=box/"entrega.json"
    bundle=box/"salidas.zip"
    check(res["digest"]==sha(report),"No coincide la entrega")
    rec=read(report)
    check(sha(bundle)==rec["container"],"No coincide el contenedor")
    folder.mkdir(exist_ok=True,parents=True)
    for f in [report, bundle]:
        dest=folder/f.name
        if not dest.exists():shutil.copyfile(f,dest)
        check(sha(dest)==sha(f),"La entrega no coincide")
    return rec


def close(out,source):
    # Se recorre la copia de entrega y no los borradores de la caja.
    data=read(out/"entrega.json")
    check(data["inputs"]==sha(source/"buzon/indice.json") and
          data["labels"]==sha(source/"claves.json"), "Índices modificados")
    aliases=read(source/"claves.json")
    check(set(aliases)==set(METHODS),"Métodos incompletos")
    records=read(source/"buzon/indice.json")
    must={rid+"-"+str(k)+"-"+t+".rgb" for rid in records for k in range(2) for t in aliases.values()}
    with ZipFile(out/"salidas.zip") as z:
        check(len(z.namelist())==len(must) and set(z.namelist())==set(data["rgb"])==must,"Falta una salida")
        for name in must:
            b=z.read(name)
            check(len(b)==196608 and data["rgb"][name]==H(b),"RGB alterado")
    record=dict(images=len(records),outputs=len(must),answers=sha(out/"entrega.json"),
                container=sha(out/"salidas.zip"),alias=sha(source/"claves.json"),
                source=sha(source/"buzon/indice.json"))
    unique(out/"cerrado.json",encoded(record))
    print(json.dumps(record,indent=2))
    print("Sello exterior de las propuestas",sha(out/"cerrado.json"))


def open_for_scoring(out,source,secure,witness,fixture):
    # La llave solo llega a este proceso después de fijar las respuestas.
    check(sha(out/"cerrado.json")==witness,"Falta la huella correcta del cierre previo")
    state=read(out/"cerrado.json")
    check(state["answers"]==sha(out/"entrega.json") and state["container"]==sha(out/"salidas.zip"),
          "Las decisiones no son las cerradas")
    incoming=source/"buzon"
    check(state["source"]==sha(incoming/"indice.json"),"Se alteraron las entradas")
    records=read(incoming/"indice.json")
    if fixture:
        check(secure.name.startswith("sim-") and len(records)==6,"Solo casos simulados")
    else:
        check(len(records)==144 and sha(secure/"fijado.json")==sha(ROOT/"results/fresh39/sample.json"),
              "Otra fuente")
        metadata=secure/"registro/seleccion.json"
        check(sha(metadata)==read(secure/"fijado.json")["private_manifest"],"Selección diferente")
        rows={row["rid"]:row for row in read(metadata)["items"]}
        check(set(rows)==set(records),"Se eligieron otras filas")
    ex=out/"originales"
    final={}
    for rid,entry in sorted(records.items()):
        if fixture:
            rgb=(secure/"valores"/(rid+".rgb")).read_bytes()
        else:
            sealed=(secure/"reserva"/(rid+".bin")).read_bytes()
            pad=(secure/"custodia"/(rid+".pad")).read_bytes()
            check(len(pad)==len(sealed),"Longitud de resguardo inesperada")
            raw=np.bitwise_xor(np.frombuffer(sealed,np.uint8), np.frombuffer(pad,np.uint8)).tobytes()
            check(H(raw)==rows[rid]["sha256"],"Fuente diferente")
            with Image.open(BytesIO(raw), formats=["JPEG"]) as im:
                crop=ImageOps.fit(ImageOps.exif_transpose(im).convert("RGB"),(256,256),Image.Resampling.LANCZOS)
                rgb=crop.tobytes()
            check(H(rgb)==rows[rid]["crop_hash"],"No coincide el recorte del juez")
        check(len(rgb)==196608,"Formato RGB incorrecto")
        unique(ex/(rid+".rgb"),rgb)
        for suffix in (".sum","-0.rgb","-1.rgb"):
            unique(ex/(rid+suffix),(incoming/(rid+suffix)).read_bytes())
        final[rid]=dict(**entry,original=H(rgb))
    unique(ex/"relacion.json",encoded(final))
    for name in ("juez.py","precinto.py"):unique(out/name,(SOURCE/name).read_bytes())
    print("Archivo de comparación anónima preparado",len(final))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--emitter",type=Path)
    p.add_argument("--custodian",type=Path)
    p.add_argument("--witness")
    p.add_argument("--fixture",action="store_true")
    a=p.parse_args()
    check(not a.out.resolve().is_relative_to(ROOT),"La salida queda fuera del repositorio")
    if a.emitter and not (a.custodian or a.witness):
        delivery(a.out,a.emitter)
        close(a.out,a.source)
    elif not a.emitter and a.witness and a.custodian:
        open_for_scoring(a.out,a.source,a.custodian,a.witness,a.fixture)
    else:p.error("Indica emisor o custodio y huella, por separado")
