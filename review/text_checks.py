"""Recalcular las decisiones y la zona cambiada de G28 con otro lector de archivos.

La comprobación no ejecuta el OCR ni intenta sustituir al evaluador de geometría.
"""
from argparse import ArgumentParser
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image


def hashfile(p):
    return sha256(p.read_bytes()).hexdigest()


def check(ok,label):
    if not ok: raise ValueError(label)


def mask(matrix):
    parts=[(136,8,248,120),(9,139,122,183),(14,192,114,238),(132,140,250,236)]
    if matrix:
        parts.append((12,12,116,116))
    row,col=np.ogrid[:256,:256]
    return np.logical_or.reduce([(l<=col)&(col<r)&(t<=row)&(row<b) for l,t,r,b in parts])


def verify(source,report,target):
    if target.exists():
        raise FileExistsError("El informe ya existe")
    load=lambda file: json.loads((report/file).read_text(encoding="utf8"))
    lock=load("selection.json")
    data=load("text-report.json")
    check(hashfile(report/"selection.json")==data["lock"],"La selección cambió")
    seeds=lock["seeds"]
    methods=("frozen","plain","protected","fast","tiny")
    check(len(set(seeds))==6 and set(lock["selection"])==set(methods),"Cobertura incorrecta")
    raw={}
    names=("matrix","star","word","edge","stripes")
    edited=mask(True)
    select=mask(False)
    check(not (edited[12:116,12:116] & select[12:116,12:116]).any(),"Fuga del patrón")
    index={}
    for r in data["rows"]:
        k,s,v=r["model"],r["seed"],r["mode"]
        imgfile=(source if v=="native" else report/"patch")/str(s)/(k+".png")
        check(hashfile(imgfile)==r["sha256"],"Huella de imagen incorrecta")
        if v=="native":
            check(r["sha256"]==lock["records"][str(s)]["outputs"][k],"No es el candidato")
        with Image.open(imgfile) as im:
            check(im.mode=="RGB" and im.size==(256,256),"Resolución o color alterados")
            raw[k,s,v]=np.asarray(im).copy()
        index[k,s,v]=r
        gates=r["scores"]
        check(gates["all_five"]==all(gates[f] for f in names),"Incoherencia de las cinco puertas")
        check(gates["star"]==(gates["readable72"] and gates["cross"]),"Regla de estrella inesperada")
    check(len(index)==len(data["rows"])==60,"Número de archivos incorrecto")
    out={}
    for k in methods:
        scores=[]
        first=raw[k,seeds[0],"overlay"][select].sum(1,dtype=np.float64)
        changes=[]
        for s in seeds:
            a=raw[k,s,"native"]
            b=raw[k,s,"overlay"]
            y=a[select].sum(1,dtype=np.float64)
            corr=np.corrcoef(first,y)[1,0] if y.std()>0 else -1.
            scores.append(float(corr))
            info=index[k,s,"overlay"]
            changed=np.any(a!=b,axis=2)
            check(not changed[~edited].any() and changed.sum()==info["changed"]
                  and info["allowed_pixels"]==edited.sum() and info["changes_outside"]==0,
                  "Máscara o intervención distinta")
            changes.append(int(changed.sum()))
            check(np.array_equal(first,b[select].sum(1,dtype=np.float64)),
                  "La plantilla externa a la matriz cambió")
        original=lock["selection"][k]
        check(np.allclose(scores,original["correlation"],rtol=1e-10,atol=1e-10),"Correlación distinta")
        selected=[seeds[max(range(i,i+3),key=scores.__getitem__)] for i in (0,3)]
        check(selected==original["picked"],"La elección no coincide")
        result={}
        for mode in ("native","overlay","selected"):
            choose=selected if mode=="selected" else seeds
            v="native" if mode=="selected" else mode
            items=[index[k,s,v] for s in choose]
            check(all(x["picked"]==(x["seed"] in selected) for x in items),"Grupo inconsistente")
            summary=data["summary"][k][mode]
            for field,value in summary["means"].items():
                check(abs(float(value)-sum(x["scores"][field] for x in items)/len(items))<1e-10,
                      "No se reproduce la media")
            counts=Counter(x["details"]["matrix"]["status"] for x in items)
            check(dict(counts)==summary["matrix_status"],"Tabla de matriz incorrecta")
            result[mode]=dict(passed=sum(int(x["scores"]["all_five"]) for x in items),
                              total_gates=sum(sum(int(x["scores"][f]) for f in names) for x in items))
        out[k]=dict(selections=selected,changed=changes,results=result)
    pairs=0
    for row in data["spread"]:
        a=raw[row["model"],row["a"],row["mode"]].astype(np.int16)
        b=raw[row["model"],row["b"],row["mode"]].astype(np.int16)
        e=abs(a-b)
        check(abs(e.mean()-row["mae"])<1e-10 and abs(e[16:112,16:112].mean()-row["matrix_mae"])<1e-10,
              "Diversidad distinta")
        pairs+=1
    check(pairs==150,"Faltan pares de semillas")
    record=dict(lock=data["lock"],report=hashfile(report/"text-report.json"),
                ok=True,files=60,paired_seed_tests=pairs,editable_pixels=int(edited.sum()),
                unchanged_outside=True,models=out)
    target.write_text(json.dumps(record,indent=2)+"\n",encoding="utf8",newline="\n")
    print("G28 controles de texto",len(index),pairs)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for key in ("source","report","out"):
        cli.add_argument("--"+key,type=Path,required=True)
    a=cli.parse_args()
    verify(a.source,a.report,a.out)
