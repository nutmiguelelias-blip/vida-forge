"""Replicar las tablas de Forge desde el repositorio público, sin fotos, red ni GPU."""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import json
import math
import os

for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[k]="1"

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"results"


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def csvrows(p):
    with p.open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))


def check(ok,note):
    if not ok:raise ValueError(note)


def same(a,b):
    check(math.isclose(float(a),float(b),rel_tol=1e-9,abs_tol=1e-9),"Cifra distinta")


def checked(p,h):
    check(sha256(p.read_bytes()).hexdigest()==h,"Huella distinta en "+p.name)


def study_i():
    answer={}
    for name in ("exam-v1","museum"):
        raw=csvrows(DATA/name/"rows.csv")
        subset=[r for r in raw if name=="museum" or r["source"]=="gb82"]
        per=defaultdict(list)
        for r in subset:
            if r["method"] in ("D","D0"):
                per[r["scene"],r["method"]].append(float(r["mae"]))
        scenes=sorted({s for (s,_) in per})
        check(len(scenes)==(20 if name=="museum" else 10),"Cantidad de escenas")
        means={k:float(np.mean([np.mean(per[s,k]) for s in scenes])) for k in ("D","D0")}
        gain=100*(1-means["D"]/means["D0"])
        same(round(gain,2),4.34 if name=="museum" else 12.74)
        answer[name]=dict(n=len(scenes),mae=means,reduction_pct=gain)
    head=read(DATA/"head/report.json")
    for k in ("frozen","plain","protected"):
        value=np.mean([r["mae"] for r in head["rows"] if r["variant"]==k])
        same(value,head["summary"]["all"]["means"][k]["mae"])
    return answer


def controls():
    from scripts.integer_cut import calculate
    from review.wave_control import examine
    known=DATA/"wave/exploratory"
    old=examine((known/"known.csv").read_bytes())
    check(old==read(known/"details.json"),"No coincide el cálculo del ejercicio conocido")
    demo=calculate()
    check(json.loads(json.dumps(demo))==read(DATA/"sequence/rounding/integer.json"),
          "No coincide la prueba de cuatro casillas")
    return dict(compatible_integer=demo["count"],exploratory_pct=old["vs_edge"]["wave"]["reduction_pct"])


def sequential():
    from review.sequence_check import resample
    base=DATA/"sequence"
    audit=read(base/"audit.json")
    checked(base/"predictions.json",audit["lock"])
    for name,h in audit["digests"].items():
        checked(base/name,h)
    pairs={}
    for r in csvrows(base/"scenes.csv"):
        q=pairs.setdefault(r["id"],(r["group"],{}))
        check(q[0]==r["group"] and r["method"] not in q[1],"Repetición de método")
        q[1][r["method"]]=float(r["mse"])
    s=read(base/"summary.json")
    n=resample(pairs,s)
    folder=base/"rounding"
    stats=read(folder/"summary.json")
    checked(folder/"scenes.csv",stats["scenes"])
    checked(folder/"lock.json",stats["lock"])
    rows=csvrows(folder/"scenes.csv")
    for k,v in stats["counts"].items():
        same(sum(int(r[k]) for r in rows),v)
    for k in ("start_mse","end_mse"):
        field=k if k=="start_mse" else "final_mse"
        same(np.mean([float(r[field]) for r in rows]),stats[k])
    return dict(contrasts=n,scenes=len(pairs),fixed=s["pools"]["fixed_pair"]["reduction_pct"],
                after_round=stats["counts"]["after_round"],after_repair=stats["counts"]["corrected"])


def windows(folder):
    from scripts.window_replay import repeat
    from scripts.rate_replay import replay
    from review.transfer_check import verify
    from review.small_recheck import run
    base=DATA/"windows"
    text=read(base/"text/text-report.json")
    checked(base/"text/selection.json",text["lock"])
    check(len(text["rows"])==60,"Se esperaban treinta parejas de generación")
    for method,r in text["summary"].items():
        for mode in ("native","overlay","selected"):
            group=[z for z in text["rows"] if z["model"]==method and
                   (z["mode"]==mode or mode=="selected" and z["mode"]=="native" and z["picked"])]
            same(len(group),r[mode]["n"])
            for k,x in r[mode]["means"].items():
                same(np.mean([q["scores"][k] for q in group]),x)
    exact=repeat(base/"tables",folder/"replay")
    g32=replay(base/"rates")
    replica=verify(base/"transfer")
    run(base/"small",base/"rates",folder/"g31.json")
    return dict(g28_bytes_equal=bool(exact),g31=read(folder/"g31.json"),
                g32=g32,transfer=replica,marked="Derivado de tablas publicadas")


def newest():
    from review.wave_check import recompute
    from review.secondary_check import pairs,paired
    data=DATA/"wave"
    b=DATA/"digital"
    alerts=DATA/"sequence/alert"
    g34=read(data/"summary.json")
    g35=read(b/"summary.json")
    g33a=read(alerts/"summary.json")
    for part,key in ((data,read(data/"audit.json")["digests"]),(b,g35["files"])):
        for file,digest in key.items():
            checked(part/file,digest)
    checked(alerts/"scenes.csv",g33a["sha256"])
    checked(alerts/"maps.json",g33a["lock"])
    checked(b/"outputs.json",g35["outputs"])
    checked(data/"predictions.json",read(data/"audit.json")["lock"])
    sample=[r for r in read(ROOT/"data/wave-commons.json")["items"]
            if r["id"] not in g34["crosscheck"]["near"]]
    ids=[r["id"] for r in sample]
    groups=[r["group"] for r in sample]
    def arrays(folder):
        rows=csvrows(folder/"scenes.csv")
        v={(r["id"],r["method"]):float(r["mse"]) for r in rows}
        check(len(v)==len(rows),"Fila duplicada")
        return {k:np.array([v[i,k] for i in ids]) for k in sorted({r["method"] for r in rows})}
    scores=arrays(data)
    comparisons=recompute(scores,groups,g34["main"])
    scores.update(arrays(b))
    sample_idx=pairs(groups)
    for tag,r in g35["assessment"]["contrasts"].items():
        paired(scores["full"],[scores[tag]],sample_idx,r)
    for r in g35["assessment"]["pools"].values():
        paired(scores["full"],[scores[k] for k in r["members"]],sample_idx,r)
    field={(r["id"],r["order"],int(r["accepted"])):float(r["mse"]) for r in csvrows(alerts/"scenes.csv")}
    for r in g33a["contrasts"]:
        n=r["accepted"]
        a=np.array([field[i,r["first"],n] for i in ids])
        control=(scores["adaptive"] if r["other"]=="all" else
                 np.array([field[i,r["other"],n] for i in ids]))
        paired(a,[control],sample_idx,r)
    return dict(n=len(groups),detector_comparisons=comparisons,
                two_passes=g34["main"]["vs_edge"]["wave"]["pct"],
                digital=g35["assessment"]["contrasts"]["edge"]["pct"],
                alerts=len(g33a["contrasts"]))


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--part",choices=("all","registered","windows","new"),default="all")
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    result={}
    if args.part in ("all","registered"):
        result.update(study1=study_i(),controls=controls(),sequence=sequential())
    if args.part in ("all","windows"):
        with TemporaryDirectory() as temp:
            result["windows"]=windows(Path(temp))
    if args.part in ("all","new"):
        result["new"]=newest()
    report=json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)
    if args.out:
        check(not args.out.exists(),"Elige un nombre nuevo para la auditoría")
        args.out.write_text(report+"\n",encoding="utf8",newline="\n")
    print(report)
