"""Relectura de G31 y comprobación cruzada con el barrido G32 sin abrir imágenes."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
import csv
import json
import math
from pathlib import Path
import numpy as np


def require(condition,msg):
    if not condition:
        raise ValueError(msg)


def close(a,b):
    require(math.isclose(float(a),float(b),rel_tol=1e-9,abs_tol=1e-9),"Cifra fuera de tolerancia")


def table(path):
    with path.open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))


def run(source,rates,out):
    if out.exists():
        raise FileExistsError("No se reemplaza otro dictamen")
    report=json.loads((source/"summary.json").read_text(encoding="utf8"))
    checks=json.loads((rates/"checks.json").read_text(encoding="utf8"))
    require(report["lock"]==checks["supplemental"] and report["protocol"]=="G31","Cruce de cierres")
    require(report["csv"]==sha256((source/"rows.csv").read_bytes()).hexdigest(),"Filas de G31")
    require(checks["hashes"]["rows.csv"]==sha256((rates/"rows.csv").read_bytes()).hexdigest(),"Filas de G32")
    prev,other=table(source/"rows.csv"),table(rates/"rows.csv")
    require(len(prev)==360 and len(other)==2340,"Número de filas inesperado")
    methods,grps=defaultdict(list),{}
    lookup={}
    for z in prev:
        rid,tag=z["id"],z["stage"]
        require(grps.setdefault(rid,z["group"])==z["group"],"Estrato inconsistente")
        require(int(z["bits"])==(491520 if tag in ("mean","protected") else 640582),"Coste incorrecto")
        require(float(z["violations"])==0,"Faltó una medición")
        k=rid,tag,int(z["seed"])
        require(k not in lookup,"Hay duplicados")
        lookup[k]=z
        methods[rid,tag].append(z)
    require(Counter(grps.values())==Counter(gb82=8,seashell=4,bowl=4,synthetic=4),"Grupos distintos")
    cross=0
    metrics=("mse","mae","exact","worse","better","different","violations")
    for z in other:
        if int(z["b"])==9 and z["family"] in ("field","group","sparse"):
            tag="guided" if z["branch"]=="flux" else "multi_checked"
        elif z["family"]=="fixed":
            tag="protected_edge" if z["branch"]=="flux" else "mean_edge"
        elif z["family"]=="none":
            tag="protected" if z["branch"]=="flux" else "mean"
        else:
            continue
        old=lookup[z["id"],tag,int(z["seed"])]
        for m in metrics:
            close(z[m],old[m])
        cross+=1
    require(cross==300,"Filas compartidas ausentes")
    tested=0
    for section,entry in report["sets"].items():
        ids=[rid for rid,g in sorted(grps.items()) if g==section or section=="photos" and g!="synthetic"]
        require(len(ids)==entry["n"] and len(entry["paired"])==13,"Muestra o comparaciones distintas")
        weights=np.zeros((10000,len(ids)),np.int16)
        rng=np.random.default_rng(311582)
        for group in sorted({grps[i] for i in ids}):
            pos=[j for j,rid in enumerate(ids) if grps[rid]==group]
            ix=rng.integers(0,len(pos),size=(10000,len(pos)))
            for j,k in enumerate(pos):
                weights[:,k]=(ix==j).sum(1)
        require((weights.sum(1)==len(ids)).all(),"Muestreo irregular")
        samples={}
        for mode,columns in entry["means"].items():
            for key in metrics:
                values=np.array([np.mean([float(row[key]) for row in methods[rid,mode]]) for rid in ids])
                close(values.mean(),columns[key])
                samples[mode,key]=values
        for label,item in entry["paired"].items():
            a,b=label.split("-")
            for key in ("mse","mae","exact"):
                x=samples[a,key]
                y=samples[b,key]
                v=item[key]
                close(v["candidate"],x.mean())
                close(v["control"],y.mean())
                close(v["less"],sum(x<y))
                close(v["more"],sum(x>y))
                close(v["ties"],sum(x==y))
                xx=weights@x
                yy=weights@y
                diff=(xx-yy)/len(ids)
                close(v["delta"]["mean"],x.mean()-y.mean())
                for n,p in (("lo",.025),("hi",.975)):
                    close(np.quantile(diff,p),v["delta"][n])
                if (yy>0).all():
                    ratio=100*(yy-xx)/yy
                    close(v["reduction_pct"]["mean"],100*(y.mean()-x.mean())/y.mean())
                    for n,p in (("lo",.025),("hi",.975)):
                        close(np.quantile(ratio,p),v["reduction_pct"][n])
                else:
                    require(v["reduction_pct"] is None,"División por cero evitable")
                tested+=1
    final=dict(ok=True,rows=len(prev),linked=cross,metrics=len(metrics),paired_intervals=tested,
               draws=10000,sha256=report["csv"])
    out.write_text(json.dumps(final,indent=2)+"\n",encoding="utf8",newline="\n")
    print(final)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("source","rates","out"):
        p.add_argument("--"+name,type=Path,required=True)
    run(**vars(p.parse_args()))
