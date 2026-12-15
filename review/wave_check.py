"""Recalcular G34 leyendo archivos, sin importar funciones de Forge ni su evaluador."""
from argparse import ArgumentParser
from collections import Counter
import csv
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
import struct

import numpy as np

GROUPS=("mountains","forests","waterfalls","flowers","fruit","bridges","ships","buildings")
STRONG=("group","sparse","packet","ctx_group","ctx_sparse","ctx_packet","fixed_one","fixed_two",
        "plain_one","plain_two","adaptive","plain_adaptive","sign","pair","classic")
ADDITIONAL=("prior","plain_prior","mean","random","repeat","same_sum","paid")
EXPECTED=(*STRONG,*ADDITIONAL,"ideal","edge","ctx_edge","wave","oracle","v999","v995","v99","v98","v95",
          "v50","v0","count2048","count1024","count512","count128","count64","classic512",
          "paid_wave","paid_equal_light","extra_wave","extra_direct")


def verify(ok,msg):
    if not ok:
        raise ValueError(msg)


def number(a,b):
    verify(isclose(float(a),float(b),rel_tol=1e-9,abs_tol=2e-9),f"Valores distintos {a}, {b}")


def sha(p):
    return sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def table(path,name,length):
    with path.open(newline="",encoding="utf8") as f:
        data=list(csv.DictReader(f))
    result={(z["id"],z[name]):z for z in data}
    verify(len(data)==len(result)==length,"Filas no únicas o incompletas")
    return result


def integer_values(data,n,width):
    bits=np.unpackbits(np.frombuffer(data,dtype="u1"))
    verify(len(bits)==(width*n+7)//8*8 and not bits[width*n:].any(),"Relleno incorrecto")
    return bits[:width*n].reshape(n,width) @ (2**np.arange(width-1,-1,-1,dtype=np.int64))


def photon_count(rid,k,j):
    label=("extra"+str(5171+j) if k.startswith("extra_") else "2passes"+str(j))
    seed=int(sha256((label+"/"+rid).encode()).hexdigest()[:16],16)
    n=840 if k.startswith("paid_") else 14336
    if k=="oracle":
        return 0
    lam=4096
    if k=="paid_equal_light":
        lam=4096*14336/840
    if k.startswith("count"):
        lam=int(k[5:])
    if k=="classic512":
        lam=512
    return int(np.random.default_rng(seed).poisson(lam,n).sum())


def channel(raw,kind):
    timed=kind in ("paid_wave","paid_equal_light")
    verify(len(raw)==(2011 if timed else 2048),"Presupuesto incorrecto")
    words=struct.unpack(">60H" if timed else ">1024H",raw[:120] if timed else raw)
    verify(max(words)//3<16384,"Hay índices sin asignar")
    if timed:
        first=integer_values(raw[120:1538],630,18)//3
        second=integer_values(raw[1538:],210,18)//3
        verify(len(set(first))==630 and len(set(second))==210 and max(first.max(),second.max())<49152,
               "No se puede decodificar la comunicación de vuelta")
        hits=np.array([(words[i//14]//3)>>(i%14)&1 for i in range(630)],bool)
        hot=first[hits][:210]
        verify(np.array_equal(second[:len(hot)],hot)
               and not set(second[len(hot):]).intersection(first),"El segundo lote cambió de posición")


def recompute(samples,groups,record,draws=100000):
    n=len(groups)
    verify(record["n"]==n and record["seed"]==34261215 and record["bootstrap"]==draws,
           "Muestreo incorrecto")
    methods=list(samples)
    verify(set(methods)==set(EXPECTED)==set(record["means"]), "Método no registrado")
    avg={name:float(np.mean(x)) for name,x in samples.items()}
    for name in methods:
        number(avg[name],record["means"][name])
    # La implementación principal acumula multiplicidades. Aquí se seleccionan filas.
    rng=np.random.default_rng(34261215)
    chosen=np.empty((draws,n),np.uint16)
    start=0
    for label in GROUPS:
        local=np.array([k for k,g in enumerate(groups) if g==label])
        chosen[:,start:start+len(local)]=local[rng.integers(0,len(local),size=(draws,len(local)))]
        start+=len(local)
    verify(start==n,"Estratos incompletos")
    boot={k:np.mean(samples[k][chosen],axis=1) for k in methods}
    def compare(a,others,val):
        other=min(others,key=avg.get)
        verify(val["control"]==other and val["candidate"]==a,"Selección diferente")
        x=samples[a]
        y=samples[other]
        number(val["wins"],(x<y).sum())
        number(val["ties"],(x==y).sum())
        number(val["losses"],(x>y).sum())
        number(val["reach20"],(x*5<=y*4).sum())
        number(val["mean_individual"],(100*(1-x/y)).mean())
        number(val["median"],np.median(100*(1-x/y)))
        r=np.minimum.reduce([boot[b] for b in others])
        for tag,estimate,trial in (("pct",100*(1-avg[a]/avg[other]),100*(1-boot[a]/r)),
                                   ("delta",avg[a]-avg[other],boot[a]-r)):
            number(estimate,val[tag]["value"])
            for k,quant in (("lo",2.5),("hi",97.5)):
                number(val[tag][k],np.percentile(trial,quant))
    for name in methods:
        if name!="edge":
            compare(name,["edge"],record["vs_edge"][name])
        if name!="wave":
            compare("wave",[name],record["wave_vs"][name])
    for name,combined in (("protected",STRONG),("all_capped",(*STRONG,*ADDITIONAL)),
                          ("fixed",("fixed_one","fixed_two","plain_one","plain_two","sign","pair")),
                          ("matched_counts",("sign","pair","classic"))):
        group=record["pools"][name]
        verify(set(group["members"])==set(combined),"Familia distinta")
        compare("wave",combined,group)
        max_dev=np.maximum.reduce([abs(100*(avg["wave"]/avg[k]-boot["wave"]/boot[k])) for k in combined])
        half=np.percentile(max_dev,95)
        number(half,group["band"])
        number(group["pct"]["value"]-half,group["simultaneous_low"])
    gain=record["vs_edge"]["wave"]["pct"]
    answer="supported" if gain["lo"]>=20 else "below" if gain["hi"]<20 else "inconclusive"
    verify(record["assessment"]==answer and record["cross20"]==(gain["value"]>=20),"Dictamen erróneo")
    return 2*(len(methods)-1)+4


def review(source,exam,messages,predictions,out):
    verify(not out.exists(),"Este informe ya existe")
    doc=read(source/"audit.json")
    for f,h in doc["digests"].items():
        verify(sha(source/f)==h,"Tabla modificada")
    final=read(predictions/"predictions.json")
    packets=read(messages/"packets.json")
    verify(sha(predictions/"predictions.json")==doc["lock"] and sha(messages/"packets.json")==final["source"]
           and final["commitment"]==packets["commitment"]==sha(exam/"commitment.json"),"Enlace de huellas")
    original=read(exam/"vault/reference.json")
    verify(sha(exam/"vault/reference.json")==read(exam/"commitment.json")["reference"],"Cambió el registro")
    trial=table(source/"trials.csv","condition",6880)
    reported=table(source/"scenes.csv","method",3520)
    result=read(source/"summary.json")
    manifest=read(Path(__file__).resolve().parents[1]/"data/wave-commons.json")["items"]
    verify(len(manifest)==80 and Counter(t["group"] for t in manifest)==Counter({g:10 for g in GROUPS}),
           "No son ochenta escenas con la distribución registrada")
    data={k:[] for k in EXPECTED}
    groups=[]
    count=reverse=0
    for i,item in enumerate(manifest):
        rid=item["id"]
        path=exam/"vault"/(rid+".npy")
        verify(sha(path)==original[rid]["x"],"No es la referencia")
        ref=np.load(path,allow_pickle=False).astype(np.int64)
        y=integer_values((exam/"inbox"/(rid+".sum")).read_bytes(),49152,10).reshape(128,128,3)-1
        msg=packets["items"][rid]
        bins=messages/rid
        for name,hash_value in msg["hashes"].items():
            fp=bins/(name+".bin")
            verify(sha(fp)==hash_value,"Mensaje alterado")
            if name in msg["counts"]:
                k,j=name.rsplit("-",1)
                number(msg["counts"][name],photon_count(rid,k,int(j)))
                channel(fp.read_bytes(),k)
                count+=1
                reverse+=int(k.startswith("paid_"))*840
        edge=np.unpackbits(np.frombuffer((bins/"edge.bin").read_bytes()[:2048],dtype="u1"))
        pos=edge.astype(bool).reshape(128,128).repeat(2,0).repeat(2,1)
        verify(edge.sum()==1638,"Control con otro presupuesto")
        frames,errors={},{}
        closing=final["items"][rid]
        verify(msg["questions"]==closing["questions"] and msg["expected"]==closing["expected"],
               "La lectura y el emisor no coinciden")
        for tag,signature in closing["hashes"].items():
            file=predictions/rid/(tag+".npy")
            verify(sha(file)==signature,"RGB alterado")
            x=np.load(file,allow_pickle=False)
            verify(x.dtype==np.uint8 and x.shape==(256,256,3),"RGB inválido")
            recorded=x.reshape(128,2,128,2,3).astype(np.int64).sum((1,3))
            verify((np.abs(recorded-y)<=1).all(),"Primera lectura incorrecta")
            sse=int(np.square(ref-x).sum())
            verify(sse==int(trial[rid,tag]["sse"]),"Puntuación individual distinta")
            k=tag.rsplit("-",1)[0] if tag in msg["counts"] else tag
            errors.setdefault(k,[]).append(sse)
            if tag in ("mean","edge","ctx_edge","prior","same_sum"):
                frames[tag]=x
        verify(np.array_equal(frames["same_sum"],frames["prior"]),"Relectura informativa")
        for a,b in (("edge","mean"),("ctx_edge","prior")):
            verify(np.array_equal(frames[a],np.where(pos[:,:,None],ref,frames[b])),"Control inexacto")
        valid=rid not in result["crosscheck"]["near"]
        if valid:
            groups.append(item["group"])
        for k in EXPECTED:
            v=sum(errors[k])/(len(errors[k])*ref.size)
            row=reported[rid,k]
            number(row["mse"],v)
            number(row["draws"],len(errors[k]))
            verify(row["group"]==item["group"],"Grupo incorrecto")
            if valid:
                data[k].append(v)
        if (i+1)%20==0:
            print("Revisión",i+1,flush=True)
    contrasts=recompute({k:np.array(v) for k,v in data.items()},groups,result["main"])
    report=dict(protocol="Independent G34 checks",images=len(groups),frames=len(trial),methods=len(EXPECTED),
                contrasts=contrasts,turns=count,reverse_indexes=reverse,bootstrap=100000,
                checked=sha(source/"audit.json"),ok=True)
    out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8",newline="\n")
    print(report)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for k in ("source","exam","messages","predictions","out"):
        cli.add_argument("--"+k,required=True,type=Path)
    review(**vars(cli.parse_args()))
