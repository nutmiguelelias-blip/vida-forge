"""Calificación del control de codificación. Depende únicamente de cierres ya publicados."""
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path

import numpy as np

from scripts.digital_run import KINDS,check_closed,registry,source,y_only,check_item,blocks,read,save,sha,check,catalog,outside
from scripts.wave_score import CONTROLS,OTHER,bounds,multiplicities,ratio,write_rows,SEED,BOOT
from scripts.window_plates import read_csv

# Los protocolos de distinta física se conservan identificados en cada lista.
DIRECT=("initial","raster","sort","one","gray","jpeg","webp")
POOLS={"all_protected":(*DIRECT,*CONTROLS,*OTHER,"wave","oracle","extra_wave","extra_direct",
                        "v999","v995","v99","v98","v95","v50","v0","count2048","count1024",
                        "count512","count128","count64","classic512","paid_wave","paid_equal_light"),
       "within_digital":(*DIRECT,"group","sparse","packet","ctx_group","ctx_sparse","ctx_packet","oracle"),
       "same_enumerator":("raster","sort","one","gray"),
       "file_codecs":("jpeg","webp"),"previous":(*CONTROLS,"wave","oracle")}


def score_table(values,names,groups,draws=BOOT):
    check(len(names)==len(groups) and len(set(names))==len(names),"Escenas repetidas")
    weights=multiplicities(groups,draws)
    methods=list(values)
    data=np.column_stack([values[k] for k in methods])
    check(data.shape==(len(names),len(methods)) and (data>0).all(),"Verificar denominadores")
    boot=(weights @ data)/len(names)
    keys=dict(zip(methods,range(len(methods))))
    avg=data.mean(0)
    candidate=keys["full"]
    def compare(label,rivals,band=False):
        indices=[keys[b] for b in rivals]
        best=indices[np.argmin(avg[indices])]
        y=boot[:,indices].min(1)
        x=boot[:,candidate]
        delta=data[:,best]-data[:,candidate]
        percent=ratio(data[:,candidate],data[:,best])
        value=ratio(avg[candidate],avg[best])
        result=dict(label=label,other=methods[best],n=len(names),
                delta=bounds(avg[candidate]-avg[best],x-y),
                pct=bounds(value,ratio(x,y)),
                wins=int((delta>0).sum()),losses=int((delta<0).sum()),ties=int((delta==0).sum()),
                median=float(np.median(percent)),mean_pct=float(percent.mean()),
                reach=int((data[:,candidate]*5<=data[:,best]*4).sum()))
        if band:
            peak=np.zeros(draws)
            for i in indices:
                peak=np.maximum(peak,np.abs(ratio(x,boot[:,i])-ratio(avg[candidate],avg[i])))
            radius=float(np.quantile(peak,.95))
            result.update(members=list(rivals),margin=radius,simultaneous_lo=float(value-radius),
                          simultaneous_hi=float(value+radius),positive=bool(value>radius))
        return result
    contrasts={k:compare(k,[k]) for k in methods if k!="full"}
    families={k:compare(k,rivals,True) for k,rivals in POOLS.items()}
    primary=contrasts["edge"]["pct"]
    det=("supported" if primary["lo"]>=20 else "below" if primary["hi"]<20 else "inconclusive")
    return dict(means=dict(zip(methods,map(float,avg))),n=len(names),draws=draws,seed=SEED,
                assessment=det,above=primary["value"]>=20,contrasts=contrasts,pools=families)


def run(exam,messages,results,predictions,wave,out,lock):
    outside(out)
    final=out/"summary.json"
    check(not final.exists(),"Ya existe el informe digital")
    doc=check_closed(predictions/"outputs.json",lock,"decode")
    received=check_closed(messages/"messages.json",doc["lock"],"emit")
    check(received["source"]==doc["source"],"Exámenes distintos")
    source_index=registry(exam,doc["source"])
    wi=read(wave/"predictions.json")
    base=read(results/"audit.json")
    check(sha(wave/"predictions.json")==base["lock"] and
          wi["commitment"]==doc["source"],"Insumos distintos")
    for p in ("summary.json","scenes.csv"):
        check(sha(results/p)==base["digests"][p],"Cambió el estudio del sensor")
    previous=read(results/"summary.json")
    skip=previous["crosscheck"]["near"]
    reference=read_csv(results/"scenes.csv")
    variants={(r["id"],r["method"]):float(r["mse"]) for r in reference}
    prior=list(previous["main"]["means"])
    timings=read(messages/"costs.json")
    rows,images,groups,names=[],[],[],[]
    scores=defaultdict(list)
    deltas={}
    for item in catalog():
        rid=item["id"]
        check_item(messages,rid,received["items"][rid],".bin")
        check_item(predictions,rid,doc["items"][rid],".npy")
        check(received["items"][rid]["expected"]==doc["items"][rid]["expected"],"Decodificación distinta")
        x,_=source(exam,rid,source_index)
        y=y_only(exam/"inbox",rid)
        baseline=np.load(wave/rid/"prior.npy",allow_pickle=False)
        expected=wi["items"][rid]["hashes"]["prior"]
        check(sha(wave/rid/"prior.npy")==expected,"Contexto alterado")
        edge=np.load(wave/rid/"edge.npy",allow_pickle=False)
        check(sha(wave/rid/"edge.npy")==wi["items"][rid]["hashes"]["edge"],
              "Bordes alterados")
        def errors(z):
            return np.square(blocks(z).astype(int)-blocks(x)).sum((2,3))
        prior_loss,edge_loss=errors(baseline),errors(edge)
        check(edge_loss.sum()/x.size==variants[rid,"edge"],"Control numérico distinto")
        valid=rid not in skip
        if valid:
            names.append(rid)
            groups.append(item["group"])
            for k in prior:
                scores[k].append(variants[rid,k])
        measures={}
        for name in KINDS:
            packet=messages/rid/(name+".bin")
            check(packet.stat().st_size==2048,"Tamaño incorrecto")
            z=np.load(predictions/rid/(name+".npy"),allow_pickle=False)
            check(z.dtype==np.uint8 and z.shape==x.shape and
                  np.max(abs(blocks(z).astype(int).sum(-1)-y))<=1,"Lectura incompatible")
            e=errors(z)
            mse=float(e.sum()/x.size)
            if valid:
                scores[name].append(mse)
            measures[name]=mse
            if name=="full":
                check(e.sum()<=prior_loss.sum(),"El emisor empeoró el error global de la propuesta inicial")
                if valid:
                    deltas[rid]=int((e==0).sum()-(edge_loss==0).sum())
            params=timings["elapsed"][rid]["details"][name]["proposal"]
            bits=params["used"]+64 if "used" in params else (params["compressed"]+5)*8
            check(0<bits<=14336,"Demasiados bits")
            rows.append(dict(id=rid,group=item["group"],used=valid,method=name,mse=mse,
                        sse=int(e.sum()),mae=float(np.abs(z.astype(int)-x).mean()),
                        exact=int((e==0).sum()),edge_exact=int((edge_loss==0).sum()),
                        worsened=int((e>prior_loss).sum()),improved=int((e<prior_loss).sum()),
                        change_of_loss=int((e!=prior_loss).sum()),active_bits=int(bits),
                        padded_bits=14336-int(bits),redundancy=2048,extra_bytes=2048))
        images.append(dict(id=rid,group=item["group"],used=valid,**measures,
                           **{k:variants[rid,k] for k in ("edge","ctx_edge","prior","wave","classic","oracle")},
                           gain_edge=ratio(measures["full"],variants[rid,"edge"]),
                           gain_wave=ratio(measures["full"],variants[rid,"wave"])))
    check(len(names)==previous["main"]["n"],"No se conservaron las exclusiones")
    summary=score_table(scores,names,groups)
    for k in prior:
        check(abs(summary["means"][k]-previous["main"]["means"][k])<1e-9,"Muestra desigual")
    write_rows(out/"scenes.csv",rows)
    write_rows(out/"photos.csv",images)
    save(out/"costs.json",dict(sender=timings,receiver=read(predictions/"costs.json")))
    save(final,dict(protocol="G35",outputs=lock,assessment=summary,
                    net_exact_blocks=sum(deltas.values()),prices=dict(base=61440,additional=2048,
                    total_bytes=63488),files={n:sha(out/n) for n in ("scenes.csv","photos.csv","costs.json")}))
    print("G35",len(names),sha(final))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for k in ("exam","messages","results","predictions","wave","out"):
        cli.add_argument("--"+k,type=Path,required=True)
    cli.add_argument("--lock",required=True)
    run(**vars(cli.parse_args()))
