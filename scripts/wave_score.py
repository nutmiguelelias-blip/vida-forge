"""Calificador único de G34. La unidad de remuestreo es la imagen, nunca el sorteo."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter
import numpy as np

from scripts.wave_run import (MODES,DRAWS,PRIOR,OUTPUTS,FAMILIES,STAGE,ROOT,read,save,sha,check,
                              blocks,registry,source,y_only,catalog,check_item,fingerprint,
                              verify_record,outside,fixed_mask,budget)
from scripts.rate_summary import write_rows

SEED=34261215
BOOT=100000
CONTROLS=("group","sparse","packet","ctx_group","ctx_sparse","ctx_packet","fixed_one","fixed_two",
          "plain_one","plain_two","adaptive","plain_adaptive","sign","pair","classic")
OTHER=("prior","plain_prior","mean","random","repeat","same_sum","paid")
# Localizaciones que aparecen en más de un título, sin inspeccionar puntuaciones.
SIMILAR=("wm-105152839","wm-31006029","wm-44090252")
METHODS=(*PRIOR,*MODES)


def prices(k):
    return budget(k) if k in PRIOR else MODES[k].budget()


def ratio(a,b):
    if np.any(np.asarray(b)<=0):
        raise ValueError("Cociente no definido ante un rival perfecto")
    return 100*(b-a)/b


def bounds(observed,samples):
    lo,hi=np.quantile(samples,[.025,.975])
    return dict(value=float(observed),lo=float(lo),hi=float(hi))


def multiplicities(groups,draws=BOOT):
    rng=np.random.default_rng(SEED)
    count=np.zeros((draws,len(groups)),np.uint8)
    for g in FAMILIES:
        pos=np.flatnonzero(np.array(groups)==g)
        m=len(pos)
        check(m>0,"Un estrato no tiene ninguna foto")
        idx=rng.choice(pos,(draws,m))
        for j in pos:
            count[:,j]=(idx==j).sum(axis=1)
    check((count.sum(1)==len(groups)).all(),"Tamaño de muestra distinto")
    return count


def summary(names,groups,values,draws=BOOT):
    n=len(names)
    check(n==len(set(names)) and len(groups)==n and set(values)==set(METHODS),
          "Valores o identificadores inesperados")
    weights=multiplicities(groups,draws)
    a=np.column_stack([values[k] for k in METHODS])
    means=a.mean(axis=0)
    reps=weights @ a/n
    samples={k:reps[:,j] for j,k in enumerate(METHODS)}
    avg=dict(zip(METHODS,map(float,means)))
    def compare(k,partners):
        chosen=min(partners,key=avg.get)
        x,y=values[k],values[chosen]
        yrep=np.minimum.reduce([samples[p] for p in partners])
        effect=ratio(x,y)
        return dict(candidate=k,control=chosen,n=n,candidate_mse=avg[k],reference_mse=avg[chosen],
                    delta=bounds(avg[k]-avg[chosen],samples[k]-yrep),
                    pct=bounds(ratio(avg[k],avg[chosen]),ratio(samples[k],yrep)),
                    wins=int((x<y).sum()),ties=int((x==y).sum()),losses=int((x>y).sum()),
                    reach20=int((5*x<=4*y).sum()),median=float(np.median(effect)),
                    mean_individual=float(effect.mean()))
    edge={k:compare(k,("edge",)) for k in METHODS if k!="edge"}
    wave={k:compare("wave",(k,)) for k in METHODS if k!="wave"}
    family={"protected":CONTROLS,"all_capped":(*CONTROLS,*OTHER),
            "matched_counts":("sign","pair","classic"),
            "fixed":("fixed_one","fixed_two","plain_one","plain_two","sign","pair")}
    pools={}
    for group,methods in family.items():
        row=compare("wave",methods)
        differences=np.zeros(draws)
        for k in methods:
            gain=ratio(samples["wave"],samples[k])
            differences=np.maximum(differences,np.abs(gain-wave[k]["pct"]["value"]))
        margin=float(np.quantile(differences,.95))
        low=row["pct"]["value"]-margin
        row.update(members=list(methods),band=margin,simultaneous_low=low,
                   simultaneous_high=row["pct"]["value"]+margin,positive=bool(low>0))
        pools[group]=row
    pct=edge["wave"]["pct"]
    decision=("supported" if pct["lo"]>=20 else "below" if pct["hi"]<20 else "inconclusive")
    diff=values["edge"]-values["wave"]
    best=np.argsort(-diff,kind="stable")[:3]
    kept=np.setdiff1d(np.arange(n),best)
    def simple(idx):
        return dict(n=int(len(idx)),pct=float(ratio(values["wave"][idx].mean(),values["edge"][idx].mean())),
                    vs_counter=float(ratio(values["wave"][idx].mean(),values["classic"][idx].mean())))
    groups=np.asarray(groups)
    # Resumen observable y prueba al excluir cada estrato, sin modificar la cifra principal.
    sensitivity=dict(top3=[names[i] for i in best],
                     top3_share=100*float(diff[best].sum()/diff.sum()) if diff.sum() else None,
                     drop3=simple(kept),groups={g:simple(np.flatnonzero(groups==g)) for g in FAMILIES},
                     leave_group_out={g:simple(np.flatnonzero(groups!=g)) for g in FAMILIES},
                     drop_repeated_locations=simple([i for i,k in enumerate(names) if k not in SIMILAR]))
    return dict(n=n,seed=SEED,bootstrap=draws,means=avg,vs_edge=edge,wave_vs=wave,pools=pools,
                cross20=pct["value"]>=20,assessment=decision,sensitivity=sensitivity)


def grade(exam,messages,predictions,cross,out,lock):
    started=perf_counter()
    outside(out)
    stop=out/"audit.json"
    check(not stop.exists(),"Evaluación ya cerrada")
    match=read(cross)
    check(match["protocol"]==STAGE and match["pairs"]==8320 and match["within"]==3160
          and match["threshold"]==9 and match["manifest"]==sha(ROOT/"data/wave-commons.json"),
          "Falta el contraste externo de miniaturas")
    p=predictions/"predictions.json"
    check(sha(p)==lock,"Salida distinta al registro")
    doc=read(p)
    check(doc["stage"]=="receive" and doc["files"]==fingerprint(),"Otro receptor")
    sent=verify_record(exam/"inbox",messages,doc["source"])
    check(sent["commitment"]==doc["commitment"] and sent["stage"]=="send","Compromisos distintos")
    opening=registry(exam,doc["commitment"])
    possible={row["id"] for row in catalog()}
    check(set(match["near"])<=possible and set(doc["items"])==possible,"Selección inválida")
    groups,values,raw,stats,by_image=[],[],[],[],[]
    for row in catalog():
        rid=row["id"]
        s=sent["items"][rid]
        result=doc["items"][rid]
        check_item(messages,rid,s,".bin")
        check_item(predictions,rid,result,".npy")
        check(result["hashes"].keys()==set(OUTPUTS)
              and all(s[k]==result[k] for k in ("questions","expected")),"Cierre discrepante")
        ref,_=source(exam,rid,opening)
        y=y_only(exam/"inbox",rid)
        exact=fixed_mask(y,rid)
        x=blocks(ref).astype(int)
        lab={}
        for name in OUTPUTS:
            rgb=np.load(predictions/rid/(name+".npy"),allow_pickle=False)
            check(rgb.dtype==np.uint8 and rgb.shape==ref.shape,"Forma inesperada")
            z=blocks(rgb).astype(int)
            check(np.max(abs(z.sum(-1)-y))<=1,"Suma incompatible")
            if name in ("edge","ctx_edge"):
                check(np.array_equal(z[exact],x[exact]),"Bordes no exactos")
            delta=abs(z-x)
            loss=np.square(delta).sum(axis=(2,3))
            lab[name]=dict(sse=int(loss.sum()),mae=float(delta.mean()),
                           exact=float((loss==0).mean()),counts=int(s["counts"].get(name,0)))
            raw.append(dict(id=rid,condition=name,**lab[name]))
        sizes,entry={},{}
        for k in METHODS:
            keys=[k] if k in PRIOR else [f"{n}-{i}" for n,i in DRAWS if n==k]
            losses=np.array([lab[t]["sse"] for t in keys])/(256*256*3)
            avg=float(losses.mean())
            entry[k]=avg
            amounts=prices(k)
            sizes[k]=amounts["extra_bytes"]
            stats.append(dict(id=rid,group=row["group"],method=k,draws=len(keys),mse=avg,
                        mae=float(np.mean([lab[t]["mae"] for t in keys])),
                        exact=float(np.mean([lab[t]["exact"] for t in keys])),
                        sd_mse=float(np.std(losses,ddof=1)) if len(keys)>1 else 0.,
                        counts=float(np.mean([lab[t]["counts"] for t in keys])),
                        extra_bytes=sizes[k]))
        names=list(entry)
        check(names==list(METHODS),"Orden del plan incorrecto")
        values.append(entry)
        groups.append(row["group"])
        by_image.append(dict(id=rid,source=row["page"],group=row["group"],used=rid not in match["near"],
                             edge=entry["edge"],wave=entry["wave"],classic=entry["classic"],
                             ctxedge=entry["ctx_edge"],direct_pct=ratio(entry["classic"],entry["edge"]),
                             vs_edge=ratio(entry["wave"],entry["edge"]),
                             vs_direct=ratio(entry["wave"],entry["classic"]),
                             vs_ctxedge=ratio(entry["wave"],entry["ctx_edge"])))
    def scores(selected):
        return summary([by_image[i]["id"] for i in selected],[groups[i] for i in selected],
                       {k:np.array([values[i][k] for i in selected]) for k in METHODS})
    main=[i for i,row in enumerate(by_image) if row["used"]]
    record=dict(protocol=STAGE,main=scores(main),crosscheck=match)
    if len(main)!=len(by_image):
        record["full_sensitivity"]=scores(list(range(len(by_image))))
    save(out/"summary.json",record)
    write_rows(out/"trials.csv",raw)
    write_rows(out/"scenes.csv",stats)
    write_rows(out/"photos.csv",by_image)
    times={}
    for stage,folder in (("emission",messages),("decoding",predictions)):
        log=read(folder/"timing.json")
        times[stage]=dict(training_s=log["training_s"],runtime=log["runtime"],
                          last_session_s=log["last_session"],
                          scene_s={rid:item["total"] for rid,item in log["items"].items()})
    save(out/"costs.json",dict(times=times,grading_s=perf_counter()-started,
                               prices={k:prices(k) for k in METHODS},
                               summed_counts={k:sum(row["counts"]*row["draws"] for row in stats
                                                    if row["method"]==k) for k in MODES}))
    files=("summary.json","costs.json","photos.csv","scenes.csv","trials.csv")
    save(stop,dict(protocol=STAGE,lock=lock,rows=len(raw),images=len(main),
                   digests={k:sha(out/k) for k in files}))
    print("G34",len(raw),len(main),sha(stop))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for field in ("exam","messages","predictions","cross","out"):
        cli.add_argument("--"+field,type=Path,required=True)
    cli.add_argument("--lock",required=True)
    grade(**vars(cli.parse_args()))
