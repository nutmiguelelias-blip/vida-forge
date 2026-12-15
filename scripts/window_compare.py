"""Comparaciones de ventanas por escena completa. Se conservan resultados negativos."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import csv
from pathlib import Path

import numpy as np

from scripts.window_input import SEEDS, read, save, sha
from scripts.window_queries import ASK, METHODS, STAGES, LOCAL, K, check
from vida_forge.window_round import EXTRA
from scripts.window_stats import paired, SEED, DRAWS

STAT=("mse","mae","ssim","psnr","lpips","violation","sum_excess","extra_detail","unsupported",
      "lost_detail","repetition","extra_repeat","damage","repair","relative_damage","relative_repair",
      "quad_hurt","quad_improved","fully_recovered","covered","covered_correct","unproved_equal",
      "unknown_mse","visible_error","queries","pair_bound","seed_gap","unqueried_gap",
      "unqueried_different","cell_correct","cell_false","cell_abstain","cell_coverage","star72","plus",
      "cer","digits_exact","stripes_ok","slant_ok","proposed","accepted","certified_fraction",
      "mse_low_10","mse_low_50","mse_low_90","mse_low_100")
MAIN=("mse","mae","ssim","lpips","violation","unsupported","extra_repeat","relative_damage",
      "relative_repair","seed_gap","unqueried_gap","pair_bound")


def averages(values):
    digits=[float(x) for x in values if x is not None and x!=""]
    if len(digits)!=len(values):
        return None
    check(np.isfinite(digits).all(),"Valor no finito")
    return float(np.mean(digits))


def aggregate(rows,has_extra):
    """Ordena las semillas por par y verifica que no haya estimaciones parciales."""
    idx=defaultdict(dict)
    description={}
    for row in rows:
        name=row["id"]
        seed=int(row["seed"])
        key=(name,row["method"],row["stage"])
        check(seed not in idx[key],"Fila duplicada")
        idx[key][seed]=row
        details=(row["scene"],row["group"])
        check(description.setdefault(name,details)==details,"Identidad contradictoria")
    check(Counter(group for s,group in description.values())==
          Counter(gb82=8,bowl=4,seashell=4,synthetic=4),"Distribución de escenas inesperada")
    check(len({s for s,g in description.values()})==20,"La escena no puede aparecer dos veces")
    planned={(name,m,k) for name in description for m in METHODS for k in STAGES}
    if has_extra:
        planned.update((name,m,k) for name in description for m in EXTRA for k in ("native","projected"))
    check(set(idx)==planned,"El contraste no contiene todas las condiciones")
    scenes={}
    for k,value in idx.items():
        required=SEEDS[:1] if k[1] in EXTRA else SEEDS
        check(set(value)==set(required),"Falta una semilla")
        scenes[k]={metric:averages([value[s].get(metric) for s in required]) for metric in STAT}
    return idx,scenes,description


def write_csv(path,rows):
    with path.open("w",encoding="utf8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def comparisons(extra):
    # El primer término es el candidato. Una diferencia negativa en MSE lo favorece.
    for method in METHODS:
        for stage in LOCAL[1:]:
            yield method,stage,method,"native",False
        for stage in ASK:
            yield method,stage,method,"projected",False
            if stage!="random":
                yield method,stage,method,"random",False
        for a,b in (("edge_volume","edge"),("minimax","edge"),("edge","spread"),
                    ("rounded_volume","volume"),("certified","projected")):
            yield method,a,method,b,False
    for a,b in (("plain","frozen"),("protected","frozen"),("protected","plain"),
                ("volume","protected"),("volume","uniform"),("volume","shuffle"),
                ("uniform","protected"),("shuffle","uniform"),("guard","net"),
                ("guard","classic"),("classic","nearest"),("protected","classic"),
                ("fast","classic"),("tiny","classic"),("draw","classic")):
        for stage in ("native","projected","edge","edge_volume"):
            yield a,stage,b,stage,False
    if extra:
        for other in EXTRA:
            for stage in ("native","projected"):
                yield "volume",stage,other,stage,True


def evaluate(groups,index,scenes,meta,extra):
    means=[]
    contrasts=[]
    for label,names in groups.items():
        strata=[meta[x][1] for x in names]
        labels=[(m,k,False) for m in METHODS for k in STAGES]
        if extra:
            labels.extend((m,k,True) for m in (*EXTRA,"volume") for k in ("native","projected"))
        def vector(method,stage,metric,first=False):
            if first:
                return [index[(rid,method,stage)][SEEDS[0]].get(metric) for rid in names]
            return [scenes[(rid,method,stage)][metric] for rid in names]
        for m,k,first in labels:
            row=dict(set=label,method=m,stage=k,n=len(names),seeds=1 if first else 2)
            for metric in STAT:
                row[metric]=averages(vector(m,k,metric,first))
            means.append(row)
        for a,x,b,y,first in comparisons(extra):
            for metric in MAIN:
                u=vector(a,x,metric,first)
                v=vector(b,y,metric,first)
                if averages(u) is None or averages(v) is None:
                    continue
                diff=paired(u,v,strata,relative=metric in ("mse","mae","lpips","pair_bound"))
                d=diff["delta"]
                r=diff.get("reduction_pct") or {}
                contrasts.append(dict(set=label,candidate=a,stage=x,control=b,comparison=y,
                   metric=metric,seeds=1 if first else 2,n=len(names),new=diff["candidate"],
                   base=diff["control"],delta=d["mean"],lo=d["lo"],hi=d["hi"],
                   less=d["less"],same=d["same"],more=d["more"],
                   reduction_pct=r.get("mean"),low_pct=r.get("lo"),high_pct=r.get("hi")))
    return means,contrasts


def observations(names,index,scenes,extra):
    def scalar(name,method,stage,field="mse",first=False):
        if first:
            return float(index[(name,method,stage)][SEEDS[0]][field])
        return scenes[(name,method,stage)][field]

    def mean(stage,field="mse",method="protected",first=False):
        return float(np.mean([scalar(n,method,stage,field,first) for n in names]))
    def change(m):
        differences=[]
        for rid in names:
            for seed in SEEDS:
                def get(k):
                    return float(index[(rid,m,k)][seed]["mse"])
                differences.append(get("projected")-get("native"))
        z=np.asarray(differences)
        return dict(n=len(z),lower=int((z<0).sum()),equal=int((z==0).sum()),higher=int((z>0).sum()))

    def reduction(new,base):
        return 100*(1-new/base) if base else None

    gains={m:change(m) for m in METHODS}
    policies={k:dict(mse=mean(k),pair_bound=mean(k,"pair_bound"),
                     versus_random=reduction(mean(k),mean("random"))) for k in ASK}
    violations=sum(scalar(n,"protected","minimax","pair_bound")>
                   min(scalar(n,"protected",a,"pair_bound") for a in ASK)+1e-7 for n in names)
    result=dict(n=len(names),projected_mse=mean("projected"),
       projected_improvements=gains,policies=policies,violated_minimax_pairs=violations,
       projected_blocks_harmed=round(2*len(names)*mean("projected","quad_hurt")),
       certified_blocks_harmed=round(2*len(names)*mean("certified","quad_hurt")),
       certified_changes={"changed":round(2*len(names)*mean("projected","proposed")),
                          "accepted":round(2*len(names)*mean("projected","accepted"))},
       rounding_acquisition_pct=100*abs(mean("volume")-mean("rounded_volume"))/mean("projected")
                                if mean("projected") else None)
    if extra:
        first={k:mean("native",method=k,first=True) for k in ("volume",*EXTRA)}
        result.update(first_seed=first,
            rounding_native_pct=100*abs(first["volume"]-first["rounded"])/first["volume"]
                                if first["volume"] else None,
            volume_gain_over_gray_pct=reduction(first["volume"],first["brightness"]))
    return result


def run(folder,target):
    report=read(folder/"evaluation.json")
    check(sha(folder/"rows.csv")==report["rows"] and sha(folder/"costs.csv")==report["costs"],
          "Se modificó la tabla después de calificar")
    with (folder/"rows.csv").open(encoding="utf8",newline="") as f:
        rows=list(csv.DictReader(f))
    check(len(rows)==report["n"],"Filas incompletas")
    extra=report["rounding"]
    index,scenes,meta=aggregate(rows,extra)
    groups={"photos":sorted(n for n,(s,g) in meta.items() if g!="synthetic"),
            "charts":sorted(n for n,(s,g) in meta.items() if g=="synthetic")}
    means,contrasts=evaluate(groups,index,scenes,meta,extra)
    target.mkdir(parents=True,exist_ok=True)
    write_csv(target/"means.csv",means)
    write_csv(target/"paired.csv",contrasts)
    for group in ("gb82","bowl","seashell","synthetic"):
        write_csv(target/("rows-"+group+".csv"),[r for r in rows if r["group"]==group])
    with (folder/"costs.csv").open(encoding="utf8",newline="") as f:
        costs=list(csv.DictReader(f))
    budget={}
    for batch in sorted({r["batch"] for r in costs}):
        a=[r for r in costs if r["batch"]==batch]
        budget[batch]=dict(count=len(a),images=sum(int(v["images"]) for v in a),
                seconds=sum(float(v["seconds"]) for v in a),peak_bytes=max(int(v["peak_cuda_bytes"]) for v in a),
                calls=sum(int(v["forward_calls"]) for v in a))
    total_asked=sum(int(r["queries"]) for r in rows)
    primary=sum(int(r["queries"]) for r in rows if r["stage"] in ASK[:6])
    check(total_asked==20*len(METHODS)*len(ASK)*len(SEEDS)*K,"Presupuesto incorrecto")
    result=dict(rows=report["n"],lpips=report["lpips"],rounding=extra,bootstrap_draws=DRAWS,
                bootstrap_seed=SEED,comparisons=len(contrasts),batches=budget,
                total_rgb_queries_counted_per_reconstruction=total_asked,
                primary_rgb_queries_counted_per_reconstruction=primary,
                packets_by_method_policy=20*len(METHODS)*len(ASK),
                observations={k:observations(v,index,scenes,extra) for k,v in groups.items()},
                table_sha256=report["rows"],scores_sha256=sha(target/"means.csv"),
                deltas_sha256=sha(target/"paired.csv"))
    save(target/"summary.json",result)
    print("Escenas",len(meta),"filas",len(rows),"comparaciones",len(contrasts),flush=True)


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--scores",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(a.scores,a.out)
