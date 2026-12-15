"""G33A. Otro orden de revisión para las mismas predicciones sin cambiar un píxel."""
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
from time import perf_counter

import numpy as np

from scripts.seq_common import context_id
from scripts.wave_run import (ROOT,check,read,save,sha,seal,digest,registry,source,learn,catalog,
                              y_only,fingerprint,verify_record,outside)
from scripts.wave_score import bounds,multiplicities,write_rows
from vida_forge.sequence import N,AXES,SAMPLES,Planner,hypotheses
from vida_forge.sequence_wire import Dialogue
from vida_forge.sequence_rounding import records
from vida_forge.window_policy import edge_energy,named_seed
from vida_forge.windows import blocks

SIZES=(1638,4096,8192,12288,14745,16384)
ORDER=("spread","second","shift","energy","random","spread_tied","second_tied","shift_tied","energy_tied")


def registered():
    more=("scripts/seq_alert.py","results/sequence/alert/prediction.md",
          "vida_forge/sequence_rounding.py")
    return {**fingerprint(),**{p:sha(ROOT/p) for p in more}}


def second_moments(d,active):
    """M = U + L. La igualdad se comprueba antes de dividir los enteros."""
    n=active.sum(1)
    check(n.min()>=1,"No quedan hipótesis en el cálculo")
    data=d.astype(np.int64)*active[:,:,None]
    length=np.square(data.sum(1)).sum(1)
    moment=np.square(data).sum(axis=(1,2))
    spread=moment*n-length
    check((spread>=0).all(),"Varianza negativa")
    return np.stack((spread/n**2,moment/n,length/n**2))


def make_maps(y,bank,body):
    p,local=bank.condition(y)
    d=hypotheses(local,True)
    wire=Dialogue(context_id(y),data=body)
    (z,_,u),_=Planner(y,p,d,need_two=False).adaptive(wire)
    wire.finish()
    q,b=records(wire)
    position,axis,threshold=q.T
    all_rgb=blocks(p).reshape(N,1,12).astype(np.int16)+d
    values=np.einsum("nki,ni->nk",all_rgb[position],AXES[axis],dtype=np.int64)
    active=np.ones((N,SAMPLES),bool)
    np.logical_and.at(active,position,(values>=threshold[:,None])==b[:,None])
    result=second_moments(d,active)
    check(np.array_equal(result[0],u),"La dispersión original no se reproduce")
    return z,np.vstack((result,edge_energy(y).ravel()))


def orderings(rid,maps):
    check(maps.shape==(4,N) and np.isfinite(maps).all() and np.all(maps>=0),"Mapa inválido")
    check(np.max(abs(maps[1]-maps[0]-maps[2]))<=1e-8,"Descomposición alterada")
    perm=np.random.default_rng(named_seed("alert",rid)).permutation(N)
    priority=np.empty_like(perm)
    priority[perm]=np.arange(N)
    listed=[np.argsort(q,kind="stable") for q in maps]
    listed.append(perm)
    listed.extend(np.lexsort((priority,q)) for q in maps)
    return dict(zip(ORDER,listed,strict=True))


def as_npy(x):
    f=BytesIO()
    np.save(f,x,allow_pickle=False)
    return digest(f.getvalue())


def freeze(inbox,messages,predictions,training,out,lock):
    outside(out)
    stop=out/"maps.json"
    check(not stop.exists(),"Análisis ya cerrado")
    t=perf_counter()
    p=predictions/"predictions.json"
    check(sha(p)==lock,"Predicciones distintas")
    main=read(p)
    record=verify_record(inbox,messages,main["source"])
    check(record["commitment"]==main["commitment"] and main["stage"]=="receive","Otro ensayo")
    files=registered()
    bank,_=learn(training)
    saved={}
    for j,item in enumerate(catalog()):
        rid=item["id"]
        root=out/rid
        root.mkdir(exist_ok=True)
        path=root/"maps.npy"
        done=root/"checks.json"
        expected=main["items"][rid]["hashes"]["adaptive"]
        stamp=seal([files,lock,expected])
        if done.exists():
            info=read(done)
            check(sha(path)==info["maps"] and info["fixed"]==stamp,"Cierre parcial distinto")
        else:
            y=y_only(inbox,rid)
            body=(messages/rid/"adaptive.bin").read_bytes()
            check(digest(body)==record["items"][rid]["hashes"]["adaptive"],"Otro canal")
            rgb,values=make_maps(y,bank,body)
            check(as_npy(rgb)==expected,"El análisis cambiaría la salida del examen")
            check(len(orderings(rid,values))==9,"Faltan las ordenaciones")
            np.save(path,values.astype("<f8"),allow_pickle=False)
            info=dict(fixed=stamp,maps=sha(path),rgb=expected)
            save(done,info)
        saved[rid]=info
        print("Mapas",j+1,flush=True)
    check(files==registered() and len(saved)==80,"Cierre incompleto")
    save(out/"timing.json",dict(last_session_s=perf_counter()-t))
    save(stop,dict(protocol="G33A",base=lock,files=files,items=saved))
    print("Mapas cerrados",sha(stop))


def analyze(data,groups):
    """data tiene forma foto × método × cobertura. Siempre se comparan las mismas fotos."""
    check(data.shape==(len(groups),len(ORDER),len(SIZES)) and (data>=0).all(),"Tabla incompleta")
    check((data[:,:,-1]==data[:,0:1,-1]).all(),"Error final desigual sobre el mismo RGB")
    weights=multiplicities(groups)
    estimates={}
    contrasts=[]
    for j,limit in enumerate(SIZES):
        matrix=data[:,:,j]
        avg=matrix.mean(0)
        tmp=(weights @ matrix)/len(groups)
        estimates[str(limit)]={k:float(v) for k,v in zip(ORDER,avg,strict=True)}
        for first,second in (("second","spread"),("second","shift"),("second","energy"),
                             ("second","random"),("second_tied","spread_tied"),
                             ("second_tied","energy_tied"),("spread","all"),("second","all")):
            a=ORDER.index(first)
            x=matrix[:,a]
            y=data[:,0,-1] if second=="all" else matrix[:,ORDER.index(second)]
            v=tmp[:,a]
            w=weights @ y/len(groups) if second=="all" else tmp[:,ORDER.index(second)]
            diff=avg[a]-y.mean()
            red=None
            if y.mean()>0 and w.min()>0:
                red=bounds(-100*diff/y.mean(),100*(w-v)/w)
            contrasts.append(dict(first=first,other=second,accepted=limit,n=len(groups),
                                   wins=int((x<y).sum()),losses=int((x>y).sum()),ties=int((x==y).sum()),
                                   delta=bounds(diff,v-w),pct=red))
    return dict(n=len(groups),estimates=estimates,contrasts=contrasts)


def grade(exam,predictions,alert,results,out,lock):
    outside(out)
    stop=out/"summary.json"
    check(not stop.exists() and sha(alert/"maps.json")==lock,"Cierre no válido")
    report=read(alert/"maps.json")
    check(report["files"]==registered() and sha(predictions/"predictions.json")==report["base"],
          "Se modificó una decisión")
    opening=registry(exam,read(predictions/"predictions.json")["commitment"])
    checks=read(results/"audit.json")
    check(checks["lock"]==report["base"] and sha(results/"summary.json")==checks["digests"]["summary.json"],
          "El examen no se cerró correctamente")
    official=read(results/"summary.json")
    omit=set(official["crosscheck"]["near"])
    data,groups,rows=[],[],[]
    for item in catalog():
        rid=item["id"]
        path=predictions/rid/"adaptive.npy"
        p=alert/rid/"maps.npy"
        check(sha(path)==report["items"][rid]["rgb"] and sha(p)==report["items"][rid]["maps"],
              "Imagen o mapa modificado")
        if rid in omit:
            continue
        ref,_=source(exam,rid,opening)
        x=np.load(path,allow_pickle=False)
        e=np.square(blocks(ref).astype(np.int64)-blocks(x)).sum(axis=(2,3)).ravel()
        rankings=orderings(rid,np.load(p,allow_pickle=False))
        grid=[]
        for k,order in rankings.items():
            errors=e[order].cumsum()
            line=[]
            for count in SIZES:
                risk=errors[count-1]/(12*count)
                line.append(risk)
                rows.append(dict(id=rid,group=item["group"],order=k,accepted=count,
                                 withheld=N-count,mse=risk,sse=int(errors[count-1])))
            grid.append(line)
        data.append(grid)
        groups.append(item["group"])
    stats=analyze(np.array(data),groups)
    check(len(data)==official["main"]["n"] and abs(stats["estimates"]["16384"]["spread"]
          -official["main"]["means"]["adaptive"])<1e-9,"No es la propuesta registrada")
    write_rows(out/"scenes.csv",rows)
    save(stop,dict(protocol="G33A",lock=lock,sha256=sha(out/"scenes.csv"),**stats))
    print("G33A",sha(stop))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest="stage",required=True)
    for mode,fields in (("freeze",("inbox","messages","predictions","training","out")),
                        ("score",("exam","predictions","alert","results","out"))):
        q=sub.add_parser(mode)
        for name in fields:
            q.add_argument("--"+name,type=Path,required=True)
        q.add_argument("--lock",required=True)
    a=vars(cli.parse_args())
    handler=freeze if a.pop("stage")=="freeze" else grade
    handler(**a)
