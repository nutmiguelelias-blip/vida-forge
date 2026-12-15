"""Galería autónoma de texto de G28. Solo utiliza las salidas de texto ya calificadas."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path

from scripts.window_input import read,sha,ROOT
from scripts.window_text import TAGS,SEEDS


def build(source,report,out,design=False):
    doc=read(report/"text-report.json")
    audit=read(report/"review.json") if not design else read(report.parents[1]/"qa-letters.json")
    if not (audit["ok"] and sha(report/"text-report.json")==audit["report"]
            and sha(report/"selection.json")==doc["lock"]):
        raise ValueError("La galería requiere la verificación separada")
    if out.resolve().is_relative_to(ROOT):
        raise ValueError("Generar en un directorio externo")
    rows={(r["model"],r["seed"],r["mode"]):r for r in doc["rows"]}
    if len(rows)!=60:raise ValueError("Salidas incompletas")
    extra={}
    if not design:
        diagnostic=read(report/"diagnostic.json")
        if diagnostic["fixed_report"]!=audit["report"]:
            raise ValueError("Diagnóstico de otra tabla")
        extra={(r["model"],r["seed"],r["mode"]):r for r in diagnostic["scenes"]}
        if len(extra)!=60:raise ValueError("Diagnóstico incompleto")
    frames={}
    for tag in TAGS:
        records=[]
        for seed in SEEDS:
            case=dict(seed=seed,picked=rows[tag,seed,"native"]["picked"])
            for mode in ("native","overlay"):
                r=rows[tag,seed,mode]
                path=(source if mode=="native" else report/"patch")/str(seed)/(tag+".png")
                if sha(path)!=r["sha256"] or r["changes_outside"]:
                    raise ValueError("Registro o región alterados")
                case[mode]=dict(supp=extra.get((tag,seed,mode)),scores=r["scores"],changed=r["changed"],allowed=r["allowed_pixels"],
                               pairs=r["details"]["radial"]["pairs"],word=r["details"]["word"]["text"],
                               png=b64encode(path.read_bytes()).decode("ascii"))
            records.append(case)
        frames[tag]=records
    html=(ROOT/"web/native.template.html").read_text(encoding="utf8")
    js=(ROOT/"web/native.js").read_text(encoding="utf8")
    body="const frames="+json.dumps(frames,separators=(",",":")).replace("<","\\u003c")+"\n"+js
    token=b64encode(sha256(body.encode("utf8")).digest()).decode("ascii")
    value=html.replace("##KEY##",token).replace("##CODE##",body)
    if design:
        value=value.replace("<body>","<body><div>CONTROL ARTIFICIAL DE DISEÑO</div>")
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(value,encoding="utf8",newline="\n")
    print("Galería de texto",out.stat().st_size,sha(out))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for k in ("source","report","out"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--design",action="store_true")
    build(**vars(p.parse_args()))
