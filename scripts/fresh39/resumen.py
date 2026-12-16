"""R39 y suplemento R40. Cálculos emparejados desde tablas sin fotos ni modelos."""
import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from hashlib import sha256
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
import os

for key in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[key]="1"
import numpy as np


DRAWS=200_000
SEED=39161216
GOAL=9.55
BASELINE=9.554302252029522
COUNT=196608
GROUPS=49152
SPECS=(("prudent","certified"),("cascade","certified"),("prudent","projected"),
       ("prudent","native"),("forced","projected"),("hybrid","certified"),
       ("common","certified"),("prudent","hybrid"),("cascade","prudent"),
       ("prudent","classic"),("prudent","classic_plus"),("classic_plus","classic"),
       ("prudent","forced"),("shift","native"),("balanced","projected"))
LABELS=("native","certified","projected","common","hybrid","balanced","forced",
        "prudent","shift","classic","classic_plus","cascade")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def h(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def table(path):
    with path.open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def emit(path,rows):
    with path.open("x",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def store(path,record):
    with path.open("x",encoding="utf8",newline="\n") as f:
        json.dump(record,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write("\n")


def interval(draw):
    return np.percentile(draw,[2.5,97.5],method="linear").tolist()


def ratio(x,y):
    require(np.all(np.asarray(y)>0),"Denominador no positivo")
    return 100*(1-x/y)


def decision(ci,goal):
    if ci[1]<goal:return "below"
    if ci[0]>=goal:return "meets"
    return "uncertain"


def counts(names,groups,seed=SEED,draws=DRAWS):
    # Una fila por remuestra. La misma multiplicidad se aplica a todos los
    # métodos y a las dos réplicas de cada fotografía.
    rng=np.random.default_rng(seed)
    result=np.zeros((draws,len(names)),dtype=np.uint8)
    for group in sorted(set(groups)):
        positions=sorted((i for i,g in enumerate(groups) if g==group),key=lambda i:names[i])
        n=len(positions)
        require(n<=255,"Aumentar el tipo del contador")
        result[:,positions]=rng.multinomial(n,np.full(n,1/n),size=draws).astype(np.uint8)
    return result


def replicate(weights,matrix):
    result=np.empty((len(weights),matrix.shape[1]),dtype=np.float64)
    for j in range(0,len(weights),8192):
        result[j:j+8192]=weights[j:j+8192].astype(np.float64)@matrix
    return result


def summary(names,groups,values,weights,sp):
    methods=sorted({k for pair in sp for k in pair})
    positions={k:i for i,k in enumerate(methods)}
    matrix=np.column_stack([values[k] for k in methods])
    draws=replicate(weights,matrix)
    bars={}
    ratios={}
    for a,b in sp:
        x,y=values[a],values[b]
        label=a+"-"+b
        gain=ratio(x.mean(),y.mean())
        rel=ratio(x,y)
        sims=ratio(draws[:,positions[a]],draws[:,positions[b]])
        absolute=x-y
        ci=interval(sims)
        bars[label]=dict(first=a,rival=b,photos=len(names),mse=float(x.mean()),
            baseline=float(y.mean()),diff=float(absolute.mean()),
            diff_ci=interval((draws[:,positions[a]]-draws[:,positions[b]])/len(names)),
            pct=float(gain),ci=ci,decision=decision(ci,GOAL),
            positive=bool(ci[0]>0),wins=int((x<y).sum()),ties=int((x==y).sum()),
            losses=int((x>y).sum()),reach=int((rel>=GOAL).sum()),
            median=float(np.median(rel)),unweighted=float(rel.mean()),
            q10_q90=np.percentile(rel,[10,90]).tolist(),
            worst=names[int(np.argmin(rel))],best=names[int(np.argmax(rel))],
            min_pct=float(rel.min()),max_pct=float(rel.max()))
        ratios[label]=sims
    return bars,ratios


def pilot(path):
    d={}
    for sub in ("rounding-safe","rounding-band"):
        for r in table(path/sub/"cases.csv"):
            if r["group"]=="synthetic" or r["method"]!="protected":continue
            if r["stage"] not in ("prudent","certified"):continue
            k=(r["group"],r["id"])
            d.setdefault(k,defaultdict(list))[r["stage"]].append(float(r["mse"]))
    require(len(d)==16 and all(len(x[k])==2 for x in d.values()
            for k in ("prudent","certified")),"Piloto distinto")
    ix=sorted(d)
    vals=np.array([[np.mean(d[k][m]) for m in ("prudent","certified")] for k in ix])
    est=ratio(*vals.mean(0))
    require(math.isclose(float(est),BASELINE,abs_tol=1e-9),"El objetivo no es el anterior")
    weights=counts([j for _,j in ix],[g for g,_ in ix],seed=39161217)
    a=replicate(weights,vals)
    return est,ratio(a[:,0],a[:,1])


def sensitive(x,y,names,groups,draws,prior,prior_draws):
    estimate=ratio(x.mean(),y.mean())
    delta=y-x
    ranked=np.argsort(-delta,kind="stable")
    excluded=ranked[3:]
    lo=ratio(x.sum()-x,y.sum()-y)
    boot=replicate(counts(names,["all"]*len(names),seed=39161218),np.column_stack((x,y)))
    omit={}
    g=np.array(groups)
    for group in sorted(set(groups)):
        omit[group]=float(ratio(x[g!=group].mean(),y[g!=group].mean()))
    return dict(leave_one=[float(lo.min()),float(lo.max())],leave_group=omit,
           top3=[names[i] for i in ranked[:3]],
           top3_share=float(delta[ranked[:3]].sum()/delta.sum()) if delta.sum() else None,
           drop3=float(ratio(x[excluded].mean(),y[excluded].mean())),
           unstratified=interval(ratio(boot[:,0],boot[:,1])),
           old_pct=float(prior),difference_pp=float(estimate-prior),
           difference_ci=interval(draws-prior_draws),
           old_boot_independent_seed=39161217,unstratified_seed=39161218)


def validate_input(rows):
    ids={}
    outputs={}
    for r in rows:
        name,group,method=r["id"],r["group"],r["method"]
        key=(name,int(r["replica"]),method)
        require(key not in outputs and method in LABELS,"Fila imprevista")
        outputs[key]=r
        subject=(r["source"],group,int(r["month"]),int(r["rank"]),int(r["variation"]))
        require(ids.setdefault(name,subject)==subject, "Escena con atributos contradictorios")
        require(int(r["sse"])>=0 and math.isclose(int(r["sse"])/COUNT,float(r["mse"]),
                   rel_tol=1e-12,abs_tol=1e-12),"MSE incorrecto")
        require(int(r["tie"])+int(r["better"])+int(r["worse"])==GROUPS,"Cobertura incorrecta")
    require(len(ids)==144 and sorted(s[3] for s in ids.values())==list(range(1,145)),
            "Se requieren exactamente 144 fotos")
    require(set(outputs)=={(rid,j,m) for rid in ids for j in range(2) for m in LABELS},
            "Falta una réplica, escena o variante")
    require(sorted(Counter(s[1] for s in ids.values()).values())==[12]*12, "Tamaño de estrato incorrecto")
    require(sorted(Counter(s[0] for s in ids.values()).values())==[72,72], "Paneles incorrectos")
    order=sorted(ids,key=lambda n:(ids[n][1],n))
    return order,ids,outputs


def calculate(rows,details,oldfolder):
    names,info,db=validate_input(rows)
    groups=[info[x][1] for x in names]
    sources=[info[x][0] for x in names]
    v={}
    stat={}
    for m in LABELS:
        a=[db[x,i,m] for x in names for i in (0,1)]
        cells=np.array([int(r["sse"]) for r in a],np.int64).reshape(-1,2)
        v[m]=cells.sum(1).astype(float)/(2*COUNT)
        require(np.all(v[m]>0),"Existe una escena con error cero. Revisar divisiones")
        s={key:sum(int(r[key]) for r in a) for key in ("sse","absolute","worse","better",
           "tie","incompatible","pixel_harm","exact_groups","exact_rgb_blocks","exact_pixels",
           "unchanged","harm_sse","repaired_sse")}
        s.update(mse=float(v[m].mean()),groups=len(a)*GROUPS,mae=s["absolute"]/(len(a)*COUNT),
                 misses_pct=100*s["incompatible"]/(len(a)*GROUPS),harm_pct=100*s["worse"]/(len(a)*GROUPS),
                 ssim=float(np.mean([float(r["ssim"]) for r in a])),
                 psnr=float(np.mean([float(r["psnr"]) for r in a])) if all(r["psnr"] for r in a) else None)
        stat[m]=s

    weights=counts(names,groups)
    main,boot=summary(names,groups,v,weights,SPECS)
    primary=main["prudent-certified"]
    prior,old=pilot(oldfolder)
    check=sensitive(v["prudent"],v["certified"],names,groups,boot["prudent-certified"],prior,old)
    check.update(cascade_minus_direct_ci=interval(boot["cascade-certified"]-boot["prudent-certified"]))
    panels={}
    panel_draws={}
    for source in sorted(set(sources)):
        indexes=np.array([i for i,s in enumerate(sources) if s==source])
        n=[names[i] for i in indexes]
        p,dist=summary(n,[groups[i] for i in indexes],{k:w[indexes] for k,w in v.items()},
                       weights[:,indexes],SPECS[:4])
        panels[source]=p
        panel_draws[source]=dist["prudent-certified"]
    if {"commons","inaturalist"}==set(panels):
        check.update(source_difference_pp=panels["inaturalist"]["prudent-certified"]["pct"]-
                   panels["commons"]["prudent-certified"]["pct"],
                     source_difference_ci=interval(panel_draws["inaturalist"]-panel_draws["commons"]))

    small={}
    for key in sorted(set(groups)):
        pos=[i for i,g in enumerate(groups) if g==key]
        x,y=v["prudent"][pos],v["certified"][pos]
        small[key]=dict(n=len(pos),x=float(x.mean()),y=float(y.mean()),pct=float(ratio(x.mean(),y.mean())),
                        wins=int((x<y).sum()))
    quart=[]
    for q in range(4):
        pos=[i for i,name in enumerate(names) if (info[name][3]-1)//36==q]
        x,y=v["prudent"][pos],v["certified"][pos]
        require(len(pos)==36,"Corte de variación distinto")
        quart.append(dict(number=q+1,n=len(pos),mse=float(x.mean()),old=float(y.mean()),
            pct=float(ratio(x.mean(),y.mean())),wins=int((x<y).sum()),
            abs_gain=float((y-x).mean()),range=[min(info[names[i]][4] for i in pos),
            max(info[names[i]][4] for i in pos)]))
    # Este contraste posterior por cuartil usa los grupos fijados. No determina el dictamen primario.
    check["low_minus_high"]=quart[0]["pct"]-quart[-1]["pct"]
    order=[]
    for j,n in enumerate(names):
        src,g,month,rank,energy=info[n]
        row=dict(id=n,source=src,group=g,month=month,rank=rank,variation=energy)
        row.update({m:float(v[m][j]) for m in LABELS})
        row.update({c:float(ratio(v[a][j],v[b][j])) for a,b in SPECS for c in [a+"_vs_"+b]})
        order.append(row)

    require(len(details)==288 and {(k["id"],int(k["replica"])) for k in details}==
            {(i,j) for i in names for j in (0,1)},"Descomposición incompleta")
    fields=["saved_on_untouched","saved_on_changed","untouched_groups","guaranteed_direct",
            "guaranteed_cascade","guaranteed_old_to_cascade","prudent_harms_old","prudent_improves_old",
            "cascade_harms_old","cascade_improves_old","false_band_shift","at_risk_if_forced"]
    decomp={k:sum(int(r[k]) for r in details) for k in fields}
    savings=stat["certified"]["sse"]-stat["prudent"]["sse"]
    require(decomp["saved_on_untouched"]+decomp["saved_on_changed"]==savings,
            "No cierran las dos partes de la ganancia")
    require(decomp["saved_on_untouched"]==stat["certified"]["sse"]-stat["cascade"]["sse"],
            "La cascada no conserva la primera parte")
    decomp["net_sse"]=savings
    decomp["share_untouched"]=decomp["saved_on_untouched"]/savings if savings else None
    decomp["guaranteed_mse_floor"]=decomp["guaranteed_old_to_cascade"]/(len(details)*COUNT)
    out=dict(photos=len(names),strata=len(set(groups)),seed=SEED,draws=DRAWS,primary=primary,tests=main,
        panels=panels,groups=small,quartiles=quart,sensitivity=check,methods=stat,decomposition=decomp,
        registered_threshold=GOAL)
    return out,order

def compare_outside(path, rows, report):
    # El lector se ejecuta después de inspeccionar su copia y revisar el hash.
    require(h(path)=="254398aaacf8380f09f591df835598ae4b0ef7d5679525d9616f909c43f9ee7f",
            "El programa independiente no es el de la entrega")
    mod=spec_from_file_location("lector_externo_separado",path)
    module=module_from_spec(mod)
    mod.loader.exec_module(module)
    d=defaultdict(dict)
    for r in rows:
        if r["method"] not in ("prudent","certified","cascade"):continue
        d[(r["id"],r["group"],int(r["replica"]))][r["method"]]=int(r["sse"])
    verified={}
    for first in ("prudent","cascade"):
        sample=[dict(escena=n,estrato=k,replica=j,X=x[first],Y=x["certified"])
                for (n,k,j),x in sorted(d.items())]
        v=module.resolver(sample)
        primary=report["tests"][first+"-certified"]
        expected=dict(R=primary["pct"],media_pct=primary["unweighted"],mediana_pct=primary["median"],
                      gana=primary["wins"],pierde=primary["losses"],empata=primary["ties"],
                      intervalo=primary["ci"])
        for label,value in expected.items():
            require(np.allclose(v[label],value,atol=1e-9,rtol=1e-9),"Difiere el lector externo en "+label)
        for group,label in v["estratos"].items():
            a=[s for s in sample if s["estrato"]==group]
            require(abs(label-ratio(sum(s["X"] for s in a),sum(s["Y"] for s in a)))<1e-9,group)
        verified[first]=v
    return dict(checks=verified,program=h(path),agreement=True)


def entry(args):
    data=args.source
    audit=load(data/"audit.json")
    require(not audit["fixture"] and audit["images"]==144,"Solo se admite la prueba cerrada")
    require(h(data/"metrics.csv")==audit["metric_sha256"] and
            h(data/"decomposition.csv")==audit["check_decomposition"],"Cambió una tabla")
    require(audit["anonymous_rows"]==3168 and audit["rows"]==3456,"Cantidad de filas")
    metrics=table(data/"metrics.csv")
    report,individual=calculate(metrics,table(data/"decomposition.csv"),args.previous)
    if args.reader:
        separate=compare_outside(args.reader,metrics,report)
    else:
        separate=None
    out=args.out
    out.mkdir(parents=True,exist_ok=False)
    emit(out/"photos.csv",individual)
    report.update(tally=dict(metrics=h(data/"metrics.csv"),decomposition=h(data/"decomposition.csv"),
                              photos=h(out/"photos.csv")))
    store(out/"summary.json",report)
    if separate:store(out/"other.json",separate)
    print(json.dumps(report["primary"],indent=2))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source",type=Path,required=True)
    cli.add_argument("--out",type=Path,required=True)
    cli.add_argument("--previous",type=Path,default=Path("results"))
    cli.add_argument("--reader",type=Path)
    entry(cli.parse_args())
