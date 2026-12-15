"""Calificación posterior al registro público de huellas. El predictor nunca importa este módulo."""
from argparse import ArgumentParser
from contextlib import nullcontext
import csv
from pathlib import Path
from time import perf_counter

import numpy as np
import psutil

from scripts.window_exam import verify_exam
from scripts.window_input import ROOT, SEEDS, read, save, sha, queue, measurement
from scripts.window_metrics import (Reader, ERR_TOL, channel_sse, coverage, diversity, evaluate_chart)
from scripts.window_queries import (ASK,METHODS,STAGES,K,SIZE,check,check_questions,query_name)
from scripts.window_restore import scene_files
from vida_forge.window_policy import named_seed, unpack
from vida_forge.window_robust import max_damage, risk_map
from vida_forge.window_round import EXTRA
from vida_forge.window_read import reader
from vida_forge.windows import blocks


def save_rows(path,rows):
    columns=list(dict.fromkeys(k for row in rows for k in row))
    temp=path.with_suffix(".new")
    with temp.open("w",encoding="utf8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=columns,lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temp.replace(path)


def checked_image(folder,hashes,name,seed,method,stage):
    file=f"{name}/{seed}/{method}-{stage}.npy"
    p=folder/file
    check(sha(p)==hashes[file],"Predicción modificada")
    arr=np.load(p,allow_pickle=False)
    dtype=np.float64 if stage=="continuous" else np.uint8
    check(arr.shape==(256,256,3) and arr.dtype==dtype,"Predicción inesperada")
    return arr


def errors(p,ref):
    return np.abs(p.astype(np.float64)-ref).mean(axis=-1)


def calibration(p,q,y):
    """Qué proporción de cambios se sostiene ante todos los originales compatibles."""
    a,b=blocks(p),blocks(q)
    altered=(a!=b).any(-1)
    upper=max_damage(a,b,y)
    safe=(upper<=0)&altered
    return dict(proposed=int(altered.sum()),accepted=int(safe.sum()),
                certified_fraction=float(safe.sum()/altered.sum()) if altered.any() else None)


def verify_local(stage,before,candidate,y,baseline,ref):
    if stage in ("continuous","clip","certified"):
        delta=channel_sse(candidate,ref)-baseline
        check(np.max(delta)<=ERR_TOL,"Falla la garantía de corrección local en "+stage)
    if stage=="certified":
        check(not (max_damage(blocks(before),blocks(candidate),y)>0).any(),
              "Una corrección aceptada carece de certificado")
    if stage in ("continuous","projected",*ASK):
        miss=np.abs(blocks(candidate).sum(axis=-1,dtype=float)-y)
        check((miss<=1+ERR_TOL).all(),"Una corrección incumple las sumas")


def score_scene(rid,info,exam,recon,inputs,requests,hashes,rounding,lp,ocr):
    y=measurement(exam/"inbox",rid)
    ref=np.load(exam/"vault"/(rid+".npy"),allow_pickle=False)
    truth=Reader(ref,y)
    synthetic=info["group"]=="synthetic"
    zero=np.zeros((SIZE,SIZE),bool)
    anchor={s:errors(checked_image(recon,hashes,rid,s,"frozen","native"),ref) for s in SEEDS}
    rows=[]
    costs=[]
    for s in SEEDS:
        p=inputs/rid/str(s)
        for log in ("base","fast","tiny","controls","rounding/base"):
            if log.startswith("rounding") and (not rounding or s!=SEEDS[0]):
                continue
            data=read(p/(log+".json"))
            if log in ("base","rounding/base"):
                seconds=data["steps_seconds"]+data["decode_seconds"]+data["setup_seconds"]
                count=len(data["params"]["methods"])
                peak=data["peak_cuda_bytes"]
                evaluations=sum((1 if h["shared_velocity"] else count//3)*(1 if h["joint_cfg"] else 2)
                                for h in data["history"])
                steps=len(data["history"])
            elif log=="controls":
                seconds=data["seconds_draw"]+(data["seconds_shared_per_scene"] if s==SEEDS[0] else 0)
                count=5 if s==SEEDS[0] else 1
                steps=evaluations=peak=0
            else:
                seconds=data["seconds"]
                count=1
                peak=data["peak_cuda_bytes"]
                steps=data["steps"] if log=="fast" else data["params"]["steps"]
                evaluations=steps
            costs.append(dict(id=rid,scene=info["name"],nominal=s,batch=log,images=count,
                              steps=steps,forward_calls=evaluations,seconds=seconds,peak_cuda_bytes=peak))
    for method in (*METHODS,*(EXTRA if rounding else ())):
        extra=method in EXTRA
        seeds=SEEDS[:1] if extra else SEEDS
        stages=("native","projected") if extra else STAGES
        source={s:{stage:checked_image(recon,hashes,rid,s,method,stage) for stage in stages} for s in seeds}
        mask={stage:zero for stage in stages}
        for stage in stages:
            if stage in ASK:
                name=query_name(rid,method,stage)
                mask[stage]=unpack((requests/name).read_bytes(),(SIZE,SIZE),1).astype(bool)
        if not extra:
            # Evalúa las dos semillas contra un original compartido.
            pair=[source[s]["projected"] for s in SEEDS]
            risk=risk_map(pair,y)
            bounds={stage:float(risk[~mask[stage]].sum()/risk.size) for stage in ("projected",*ASK)}
            check(all(bounds["minimax"]<=bounds[a]+1e-8 for a in ASK),"Falló el control minimax")
            realized=sum(channel_sse(x,ref).mean(-1)/8 for x in pair)
            check((realized<=risk+1e-8).all(),"Pérdida observada mayor que el peor caso")
            div={stage:diversity(source[seeds[0]][stage],source[seeds[1]][stage],
                                 ~(mask[stage]|truth.determined)) for stage in stages}
        else:
            bounds={}
            div={}
        for seed in seeds:
            bank=source[seed]
            scores={}
            if lp is not None:
                from scripts.perceptual import distances
                for j in range(0,len(stages),4):
                    labels=stages[j:j+4]
                    values=[bank[k].astype(np.float32)/255 for k in labels]
                    scores.update(zip(labels,distances(lp,ref.astype(np.float32)/255,values)))
            raw=bank["native"]
            raw_error=errors(raw,ref)
            raw_loss=channel_sse(raw,ref)
            safe_stats=calibration(raw,bank["projected"],y)
            for stage,x in bank.items():
                verify_local(stage,raw,x,y,raw_loss,ref)
                zone=mask[stage]
                if stage in ASK:
                    check(zone.sum()==K,"Coste desigual")
                    check(np.array_equal(blocks(x)[~zone],blocks(bank["projected"])[~zone]),
                          "Cambio fuera de lo consultado")
                fields=truth.assess(x,raw_error,anchor[seed],raw_loss,zone)
                item=dict(id=rid,scene=info["name"],group=info["group"],seed=seed,method=method,
                          stage=stage,**fields,lpips=scores.get(stage),pair_bound=bounds.get(stage),
                          **div.get(stage,{}))
                if stage=="projected":
                    item.update(coverage(ref,x,y,named_seed("coverage",rid)),**safe_stats)
                if synthetic:
                    item.update(evaluate_chart(ref,x,ocr))
                rows.append(item)
    return dict(rows=rows,costs=costs)


def run(args):
    lock=args.recon/"output-lock.json"
    check(sha(lock)==args.lock,"Se necesita la huella de salidas publicada antes de calificar")
    rec=read(lock)
    names=queue(args.exam/"inbox")
    plan=check_questions(args.exam/"inbox",args.requests,rec["requests"])
    check(rec["inbox"]==plan["inbox"] and rec["rounding"]==plan["rounding"],"Diseños distintos")
    check(set(rec["outputs"])=={k for rid in names for k in scene_files(rid,rec["rounding"])},
          "Faltan o sobran predicciones")
    check(sha(args.exam/"commitment.json")==sha(ROOT/"results/windows/commitment.json")
          or args.replay,"El examen de esta sesión no coincide con el público")
    for rid in names:
        for seed in SEEDS:
            log=plan["records"][rid][str(seed)]["logs"]
            for name,h in log.items():
                check(sha(args.inputs/rid/str(seed)/name)==h,"Cambió el registro del generador")
    # Desde este punto el calificador sí puede leer las respuestas.
    key=verify_exam(args.exam)
    lp=None
    if args.lpips:
        import torch
        from scripts.perceptual import load_metric
        torch.set_num_threads(1)
        lp=load_metric(args.lpips)
    rows=[]
    costs=[]
    times=[]
    args.out.mkdir(exist_ok=True,parents=True)
    for j,rid in enumerate(names):
        t0=perf_counter()
        path=args.out/(rid+".json")
        data=key["scenes"][rid]
        if path.exists():
            r=read(path)
            check(r["lock"]==args.lock and r["perceptual"]==bool(lp is not None),
                  "Hay métricas de otra sesión")
            check(r["id"]==rid and r["key"]==sha(args.exam/"vault/key.json"),"Escena incompatible")
        else:
            with reader(args.languages) if data["group"]=="synthetic" else nullcontext() as ocr:
                output=score_scene(rid,data,args.exam,args.recon,args.inputs,args.requests,
                                   rec["outputs"],rec["rounding"],lp,ocr)
            r=dict(**output,lock=args.lock,id=rid,key=sha(args.exam/"vault/key.json"),
                   perceptual=lp is not None,seconds=perf_counter()-t0,
                   rss_bytes=psutil.Process().memory_info().rss)
            save(path,r)
        check(len(r["rows"])==len(list(scene_files(rid,rec["rounding"]))),"Escena incompleta")
        rows.extend(r["rows"])
        costs.extend(r["costs"])
        times.append(dict(id=rid,seconds=r["seconds"],rss_bytes=r["rss_bytes"]))
        print("Calificación",j+1,"/",len(names),"n",len(rows),"s",round(r["seconds"],2),flush=True)
    check(sha(lock)==args.lock,"Se alteraron las salidas durante el examen")
    save_rows(args.out/"rows.csv",rows)
    save_rows(args.out/"costs.csv",costs)
    save(args.out/"evaluation.json",dict(n=len(rows),output_lock=args.lock,request_lock=rec["requests"],
          rows=sha(args.out/"rows.csv"),costs=sha(args.out/"costs.csv"),lpips=lp is not None,
          grading=times,rounding=rec["rounding"],key=key["key"],scene_map=key["scenes"]))


if __name__=="__main__":
    parser=ArgumentParser()
    for k in ("exam","inputs","requests","recon","out","languages"):
        parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--lpips",type=Path)
    parser.add_argument("--lock",required=True)
    parser.add_argument("--replay",action="store_true",help="Nuevo examen con semilla independiente")
    if hasattr(psutil,"BELOW_NORMAL_PRIORITY_CLASS"):
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    run(parser.parse_args())
