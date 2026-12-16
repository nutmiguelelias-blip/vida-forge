"""Crear un lector de cifras públicas o añadir recursos a una copia privada local."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit
import json
import re

from resumen import LABELS, SPECS, table, load, h, require

ROOT=Path(__file__).resolve().parents[2]
WEB=ROOT/"web"
DATA=ROOT/"results/fresh39"


def collect(folder):
    summary=load(folder/"summary.json")
    proof=load(folder/"audit.json")
    manifest=load(folder/"sources.json")
    require(proof["fixture"] is False and proof["images"]==144 and proof["rows"]==3456,"Se requiere un examen completo")
    require(manifest["input_sha256"]==load(DATA/"sample.json")["inbox_sha256"],"Otro material")
    require(all(h(folder/(stem+".csv"))==summary["tally"][stem] for stem in
                ["metrics","decomposition","photos"]),"Cambió una tabla")
    require(set(summary["tests"])=={a+"-"+b for a,b in SPECS},"Contrastes distintos")
    meta={s["id"]:s for s in manifest["entries"]}
    photos=table(folder/"photos.csv")
    rows=[]
    for i,row in enumerate(sorted(photos,key=lambda r:r["id"]),1):
        record=meta[row["id"]]
        fields={key:record[key] for key in ("id","source","group","author","title","license","date","terms","page")}
        for key in ("page","terms"):
            url=urlsplit(fields[key])
            require(url.scheme=="https" and url.hostname in
                ("www.inaturalist.org","commons.wikimedia.org","creativecommons.org"),"Dominio no previsto")
        require(re.fullmatch(r"[0-9a-f]{24}",fields["id"]) and
                re.fullmatch("[A-Za-z0-9]+",fields["group"]) and
                fields["source"] in ("commons","inaturalist"), "Formato de escena")
        require(fields["group"]==row["group"] and fields["source"]==row["source"],"Estrato distinto")
        fields.update({k:float(row[k]) for k in LABELS})
        fields.update(rank=int(row["rank"]),no=i)
        rows.append(fields)
    require(len(rows)==len(meta)==len({r["id"] for r in rows})==144, "Censo incompleto")
    return dict(rows=rows,main=summary["primary"],metrics=summary["methods"],
                tests=summary["tests"],panels=summary["panels"],fixture=False)


def html(data, web=WEB, license_path=ROOT/"LICENSE", private=False):
    layout=(web/"fotos39.template.html").read_text(encoding="utf8").strip()
    css=(web/"fotos39.css").read_text(encoding="utf8").strip()
    src=(web/"fotos39.js").read_text(encoding="utf8").strip()
    legal=license_path.read_text(encoding="utf8").strip()
    payload=json.dumps(dict(data,privateView=private),ensure_ascii=True,sort_keys=True,
                       allow_nan=False,separators=(",",":"))
    payload=payload.replace("<",r"\u003c").replace(">",r"\u003e").replace("&",r"\u0026")
    script=src.replace("@@DATA@@",payload)
    sig=b64encode(sha256(script.encode("utf8")).digest()).decode("ascii")
    page=layout.replace("@@CSS@@",css).replace("@@LICENSE@@",legal).replace("@@HASH@@",sig)
    return page.replace("@@RUN@@",script)+"\n"


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,default=DATA)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--private",action="store_true")
    a=p.parse_args()
    if a.private:
        require(not a.out.resolve().is_relative_to(ROOT),"No distribuir la copia privada")
        require((a.out.parent/"media").exists(),"Prepara primero la galería autorizada")
    data=collect(a.source)
    if a.private:
        data["counter"]=load(a.out.parent/"alternativas.json")["per_photo"]
    body=html(data,private=a.private)
    if a.out.exists():
        require(a.out.read_text(encoding="utf8")==body,"El destino contiene otra página")
    else:
        a.out.parent.mkdir(parents=True,exist_ok=True)
        with a.out.open("x",encoding="utf8",newline="\n") as f:f.write(body)
    print(a.out.name,h(a.out))
