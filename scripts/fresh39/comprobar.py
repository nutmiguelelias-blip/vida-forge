"""R39. Auditoría pública por escena sin fotos originales, Torch ni acceso a red."""
from argparse import ArgumentParser
import csv
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import os

for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[k]="1"
import numpy as np
from resumen import SPECS, LABELS, DRAWS, SEED, calculate

ROOT=Path(__file__).resolve().parents[2]


def check(condition,message):
    if not condition:raise ValueError(message)


def jsonfile(path):
    return json.loads(path.read_text(encoding="utf8"))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def csvfile(path):
    with path.open(encoding="utf8",newline="") as f:return list(csv.DictReader(f))


def same(a,b,where):
    if isinstance(a,dict):
        check(isinstance(b,dict) and a.keys()==b.keys(),where)
        for k,v in a.items():same(v,b[k],where+"."+k)
    elif isinstance(a,list):
        check(isinstance(b,list) and len(a)==len(b),where)
        for i,(v,w) in enumerate(zip(a,b,strict=True)):same(v,w,where+str(i))
    elif isinstance(a,float):
        check(b is not None and math.isclose(a,float(b),rel_tol=1e-9,abs_tol=1e-9),where)
    else:check(a==b,where)


def verify(base,previous):
    s=jsonfile(base/"summary.json")
    g=jsonfile(base/"sample.json")
    audit=jsonfile(base/"audit.json")
    run=jsonfile(base/"native.json")
    data=jsonfile(base/"sources.json")
    old=jsonfile(base/"commitment.json")
    locks=jsonfile(base/"decisions.json")
    scores=jsonfile(base/"readers.json")
    primary=jsonfile(base/"emitted.json")
    cascade=jsonfile(base/"guard.json")
    close=jsonfile(base/"closed.json")
    info=jsonfile(base/"bounds.json")
    names=jsonfile(base/"aliases.json")
    order=jsonfile(base/"rank.json")
    labels={m:n for n,m in names.items()}
    check(s["photos"]==g["n"]==audit["images"]==144 and not audit["fixture"],"Censo incorrecto")
    check(len(labels)==11 and set(names)==set(LABELS)-{"cascade"},"Nombres incompletos")
    check(locks["preparation"]==digest(base/"commitment.json") and
          scores["decision_rules"]==digest(base/"decisions.json") and
          locks["data_sha256"]==scores["sample"]==digest(base/"sample.json"),"Registro inconsistente")
    check(old["forecast"]==locks["main_forecast"],"Plan principal diferente")
    check(digest(base/"rank.json")==scores["ranking"] and
          digest(base/"closed.json")==info["source"] and
          digest(base/"guard.json")==info["supplement"] and
          digest(base/"emitted.json")==close["answers"],"Huellas de respuestas distintas")
    check(digest(base/"aliases.json")==run["aliases"]==primary["labels"]==close["alias"],
          "Correspondencia de códigos distinta")
    check(len(run["times"])==len(run["runs"]["batches"])==96 and run["runs"]["pairs"]==288,
          "Inferencias incompletas")
    check(len(primary["rgb"])==3168 and len(cascade["hashes"])==288,"Faltan decisiones")
    check(primary["inputs"]==cascade["inputs"]==run["inputs"]==close["source"],"Entradas distintas")
    check(run["runs"]["index"]==g["inbox_sha256"]==data["input_sha256"],"Difieren las observaciones")
    check(g["minimum_prior"]==min(map(int,data["prior_distances"])) and
          g["minimum_within"]==min(map(int,data["within_distances"])) and
          sum(data["prior_distances"].values())==26496 and sum(data["within_distances"].values())==10296,
          "Difieren las distancias")
    check(all(digest(base/(k+".csv"))==h for k,h in s["tally"].items()),"Cambió una tabla")
    check(audit["metric_sha256"]==s["tally"]["metrics"] and audit["check_decomposition"]==s["tally"]["decomposition"],
          "Revisión numérica distinta")
    entries={a["id"]:a for a in data["entries"]}
    check(len(entries)==144 and set(entries)==set(run["quadrants"])==set(order),"Falta una foto")
    check(set(labels)=={f"C{i:02d}" for i in range(11)},"Etiqueta extraña")
    for rid,item in entries.items():
        assert_id=re.fullmatch(r"[0-9a-f]{24}",rid)
        check(assert_id and run["quadrants"][rid]["input"]==item["reading"],"Lectura diferente")
        for k in [0,1]:
            prefix=f"{rid}-{k}"
            check(prefix+".rgb" in cascade["hashes"],"Salida complementaria ausente")
            check(all(prefix+"-"+c+".rgb" in primary["rgb"] for c in labels),"Falta una codificación")
            check(primary["rgb"][prefix+"-"+names["native"]+".rgb"]==
                  run["quadrants"][rid]["candidates"][k],"Propuesta íntegra distinta")
    check(digest(base/"anonymous.csv")==audit["capsule"],"La entrega ciega cambió")
    anon=csvfile(base/"anonymous.csv")
    data_rows=csvfile(base/"metrics.csv")
    x={(row["id"],int(row["replica"]),labels[row["code"]]):row for row in anon}
    check(len(x)==len(anon)==3168 and len(data_rows)==3456,"Filas ausentes")
    # Se comprueba cada número anterior a la identificación de los métodos.
    for row in data_rows:
        rid=row["id"]
        check(int(row["rank"])==order[rid]["rank"] and int(row["variation"])==order[rid]["variation_sum"],
              "Cambió la posición de una foto")
        check(row["source"]==entries[rid]["source"] and row["group"]==entries[rid]["group"],"Estrato distinto")
        if row["method"]=="cascade":continue
        item=x.pop((rid,int(row["replica"]),row["method"]))
        for k,v in item.items():
            if k in ("id","replica","code"):continue
            if k in ("ssim","psnr","mse","mae") and v:
                same(float(v),float(row[k]),k)
            else:check(row[k]==v,k)
    check(not x,"Quedaron filas anónimas sin pareja")
    reproduced,photo_list=calculate(data_rows,csvfile(base/"decomposition.csv"),previous)
    same({k:v for k,v in s.items() if k!="tally"},reproduced,"summary")
    public=csvfile(base/"photos.csv")
    check(len(public)==len(photo_list),"Tamaño del informe")
    for row,expected in zip(public,photo_list,strict=True):
        for k,v in expected.items():
            if isinstance(v,float):same(v,float(row[k]),k)
            else:check(str(v)==row[k],"Código de foto")
    # Segunda forma de calcular el contraste y su remuestreo desde pérdidas enteras.
    for name in ("prudent","cascade"):
        matched={}
        for r in data_rows:
            if r["method"] in (name,"certified"):
                pair=matched.setdefault((r["group"],r["id"]),[0,0])
                pair[int(r["method"]=="certified")]+=int(r["sse"])
        g0=[];g1=[]
        rng=np.random.default_rng(SEED)
        sample=np.zeros((DRAWS,2),dtype=np.float64)
        for group in sorted({c for c,_ in matched}):
            vals=[matched[key] for key in sorted(matched) if key[0]==group]
            check(len(vals)==12,"Número de fotos del grupo")
            g0.extend([r[0] for r in vals]);g1.extend([r[1] for r in vals])
            sample+=rng.multinomial(12,np.repeat(1/12,12),size=DRAWS)@np.asarray(vals,dtype=np.float64)
        # Percentil lineal por dos posiciones, sin numpy.percentile.
        t=np.sort(100*(1-sample[:,0]/sample[:,1]))
        def quantile(p):
            r=p*(DRAWS-1)
            i=math.floor(r)
            return float(t[i]+(t[i+1]-t[i])*(r-i))
        key=name+"-certified"
        same(s["tests"][key]["ci"],[quantile(.025),quantile(.975)],"Intervalo")
        same(s["tests"][key]["pct"],100*(sum(g1)-sum(g0))/sum(g1),"Cociente")
        check(s["tests"][key]["wins"]==sum(a<b for a,b in zip(g0,g1)),"Ganadores")
    for k in ("direct","combined"):
        matches=[r for r in info["results"] if r["label"]==k]
        for row in matches:
            n,d=row["numerator"],row["denominator"]
            margin=(d-n)*row["ref_sse"]-d*row["candidate_sse"]
            check(str(margin)==row["margin"] and row["universal"]==(margin>=0),
                  "Saldo de referencia alterado")
        for q in cascade[k]["trace"]:
            hit=next(r for r in matches if (r["numerator"],r["denominator"])==
                     (q["numerator"],q["denominator"]))
            check(q["signed_residual"]==hit["margin"] and q["witness"]==hit["witness"],
                  "Difiere el testigo")
    return dict(photos=144,original_runs=288,measured_rows=len(data_rows),anonymous=len(anon),
                paired_draws=DRAWS,comparisons=len(SPECS),
                primary=s["primary"],cascade=s["tests"]["cascade-certified"],
                scope="Public tables, predictions and metadata, without reference pixels or model execution")


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--base",default=ROOT/"results/fresh39",type=Path)
    parser.add_argument("--previous",default=ROOT/"results",type=Path)
    args=parser.parse_args()
    print(json.dumps(verify(args.base,args.previous),indent=2))
