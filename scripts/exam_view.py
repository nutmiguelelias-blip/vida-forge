"""Crear el comparador privado de las 80 escenas ya calificadas de G34 y G35."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import csv
import json

import numpy as np

from scripts.wave_plates import Report
from scripts.window_input import ROOT
from scripts.window_plates import png, require


METHODS = {
    "edge":("Bordes","Edges"),
    "full":("Digital","Digital"),
    "ctx_edge":("Bordes y contexto","Edges with context"),
    "wave":("Dos rondas","Two rounds"),
    "classic":("Contador directo","Direct counts"),
    "prior":("Contexto sin pista","Context only"),
    "one":("Un solo umbral","Single threshold"),
    "jpeg":("Residuo JPEG","JPEG residual"),
    "webp":("Residuo WebP","WebP residual"),
}
WAVE = ("wave","classic")


def body(data):
    # No se ejecutan datos de catálogo como marcado del navegador.
    return json.dumps(data,allow_nan=False,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")


def make(lab, out):
    require(not out.resolve().is_relative_to(ROOT), "Mantener las imágenes y sus derivados fuera de Git.")
    require(out.suffix.lower()==".html" and not out.exists(),"Usa otro archivo HTML.")
    report=Report(lab)
    index={row["id"]:row for row in report.rows if row["used"]=="True"}
    require(len(index)==80,"Este visor corresponde al corte de ochenta imágenes.")
    with (lab/"wave-scores"/"trials.csv").open(encoding="utf8",newline="") as f:
        exact={(row["id"],row["condition"]):int(row["sse"]) for row in csv.DictReader(f)}
    base=ROOT/"web"
    style=(base/"archive80.css").read_text(encoding="utf8")
    js=(base/"archive80.js").read_text(encoding="utf8")
    sig=b64encode(sha256(js.encode()).digest()).decode()
    template=(base/"archive80.template.html").read_text(encoding="utf8")
    before,after=template.replace("%%CSS%%",style).replace("%%FINGERPRINT%%",sig).split("%%DATA%%")
    scenes=[]
    out.parent.mkdir(exist_ok=True,parents=True)
    with out.open("x",encoding="utf8",newline="\n") as target:
        target.write(before)
        for i,(rid,table) in enumerate(index.items()):
            info=report.index[rid]
            require(info["page"].startswith("https://commons.wikimedia.org/") and
                    info["license_url"].startswith("https://creativecommons.org/"),"Crédito no esperado.")
            ref=report.image(rid,"original")
            images={"original":png(ref)}
            modes={}
            for method in METHODS:
                tag=method+"-0" if method in WAVE else method
                rgb=report.image(rid,tag)
                require(rgb.shape==ref.shape==(256,256,3) and rgb.dtype==np.uint8,"RGB inválido.")
                sse=int(np.square(rgb.astype(np.int64)-ref).sum())
                displayed=sse/ref.size
                if method in WAVE:
                    require(exact[rid,tag]==sse,"La primera realización difiere de la tabla.")
                else:
                    require(abs(displayed-float(table[method]))<1e-9,"El MSE no coincide.")
                modes[method]=dict(shown=displayed,mean=float(table[method]),
                                   cost=18633 if method in ("edge","ctx_edge") else
                                   0 if method=="prior" else 2048)
                images[method]=png(rgb)
            scenes.append(dict(id=rid,category=table["group"],metrics=modes,
                            credit={k:info[k] for k in ("title","author","page","license","license_url")}))
            target.write('<script type="application/json" id="frames-'+str(i)+'">'+body(images)+'</script>\n')
            if (i+1)%10==0:
                print("Escenas verificadas",i+1,flush=True)
        target.write('<script type="application/json" id="scores">'+body(dict(scenes=scenes,methods=METHODS))+'</script>\n')
        target.write(after.replace("%%PROGRAM%%",js))
    print("HTML privado",out.stat().st_size,"bytes",sha256(out.read_bytes()).hexdigest())


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--lab",required=True,type=Path)
    cli.add_argument("--out",required=True,type=Path)
    opts=cli.parse_args()
    make(opts.lab,opts.out)
