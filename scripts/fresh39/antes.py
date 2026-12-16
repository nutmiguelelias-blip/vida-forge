"""R39/R40. Comprobador separado. No recibe fotos ni claves de la reserva.

Se prueban los candidatos ya fijados y la posibilidad de certificar la fracción
de mejora desde las dos semillas simultáneamente, con un único original por foto.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from time import perf_counter
from collections import Counter
import shutil

import numpy as np

from cotas import extreme_pair
from inputs_a import ROOT, read, sha, unique, encoded, check, H
from vida_forge.window_policy import unpack
from vida_forge.windows import blocks


def read_y(inbox,rid,expected):
    raw=(inbox / (rid+".sum")).read_bytes()
    check(H(raw)==expected and len(raw)==61440, "Medición no comprometida")
    return unpack(raw,(128,128,3),10)-1


def rank(inbox, output, fixture=False):
    observations=read(inbox/"indice.json" if fixture else inbox/"index.json")
    n=len(observations)
    check(n==(6 if fixture else 144),"La muestra no está completa")
    results=[]
    for name,v in sorted(observations.items()):
        y=read_y(inbox,name,v["input"] if fixture else v)
        rough=sum(int(np.abs(np.diff(y,axis=k)).sum()) for k in (0,1))
        results.append(dict(id=name,variation_sum=rough))
    results.sort(key=lambda x:(x["variation_sum"],x["id"]))
    denom=2*128*127*3
    place={r["id"]:dict(rank=i+1,variation_sum=r["variation_sum"],
                           variation=r["variation_sum"]/denom)
           for i,r in enumerate(results)}
    unique(output,encoded(place))
    print("Orden por variación guardado",n,sha(output))


def copy_delivery(source,target,items):
    # Solo se aceptan archivos de entrega nombrados en el encargo de cada caja.
    meta=read(source/"resultado.json")
    target.mkdir(parents=True, exist_ok=True)
    for name in items:
        p=source/name
        d=target/name
        if not d.exists():shutil.copyfile(p,d)
        check(sha(p)==sha(d),"La copia de un entregable no coincide")
    return meta


def receive_supplement(origin,target):
    state=copy_delivery(origin,target,("tramas.zip","propiedades.csv","costes.json"))
    check(sha(target/"costes.json")==state["digest"],"El cierre de la regla adicional ha cambiado")
    r=read(target/"costes.json")
    check(sha(target/"tramas.zip")==r["container"] and
          sha(target/"propiedades.csv")==r["properties"],"Tramas incoherentes")
    with ZipFile(target/"tramas.zip") as z:
        check(len(z.namelist())==len(set(z.namelist()))==len(r["hashes"]),"Índice de tramas")
        for k,h in r["hashes"].items():
            b=z.read(k)
            check(len(b)==196608 and H(b)==h,"Discrepancia en una salida adicional")
    return state["digest"]


def fixed_minimum(a,b,y,num,den):
    """Segundo algoritmo. Prueba las cuatro posiciones de la casilla parcial.

    No reutiliza el ordenamiento de coeficientes de la primera implementación.
    Las esquinas de una sección no vacía tienen ceros, 255 y a lo sumo
    una coordenada intermedia. Para cada posición de esa coordenada se elige
    la mejor asignación de las otras tres, probando sus mínimos y máximos.
    """
    a,b=a.astype(np.int64),b.astype(np.int64)
    add=(den-num)*(a*a).sum((0,-1))-den*(b*b).sum((0,-1))
    c=den*b.sum(0)-(den-num)*a.sum(0)
    table=np.moveaxis(c,-1,0)
    order=[]
    for j in range(4):
        r,s,t=[v for k,v in enumerate(table) if j!=k]
        all3=r+s+t
        order.append((table[j],np.minimum(r,np.minimum(s,t)),all3-np.maximum(r,np.maximum(s,t)),all3))
    best=None
    for offset in (-1,0,1):
        amount=np.clip(y+offset,0,1020)
        k=np.minimum(amount//255,3)
        rest=amount-k*255
        part=None
        for d,low,mid,high in order:
            z=np.where(k==0,0,np.where(k==1,low,np.where(k==2,mid,high)))
            q=2*(d*rest+z*255)
            part=q if part is None else np.minimum(part,q)
        result=add+part-2*num*(k*65025+rest**2)
        best=result if best is None else np.minimum(best,result)
    return best


def arr(raw):
    check(len(raw)==196608,"Tamaño RGB incorrecto")
    return np.frombuffer(raw,dtype=np.uint8).reshape(256,256,3)


def matrix_sum(p):
    return blocks(p).sum(-1,dtype=np.int64)


def check_decisions(folder,hand,secondary,target):
    # El único material de entrada es la observación y las propuestas selladas.
    inbox=folder/"buzon"
    labels=read(folder/"claves.json")
    reg=read(inbox/"indice.json")
    truth_free=read(secondary/"costes.json")
    choice=read(hand/"entrega.json")
    check(sha(inbox/"indice.json")==choice["inputs"]==truth_free["inputs"],"No se comparte la lectura")
    check(sha(folder/"claves.json")==choice["labels"],"Cambió la correspondencia")
    check(sha(hand/"salidas.zip")==choice["container"],"Cierre de propuestas incoherente")
    check(sha(secondary/"tramas.zip")==truth_free["container"],"Regla complementaria alterada")
    target.mkdir(exist_ok=False,parents=True)
    trials=set()
    for key in ("direct","combined"):
        for row in truth_free[key]["trace"]:
            trials.add((key,row["numerator"],row["denominator"]))
        for n,d in ((0,1),(1,100),(955,10000)):
            trials.add((key,n,d))
    traces={c:[0,0,sha256()] for c in sorted(trials)}
    true_pairs=0
    begin=perf_counter()
    tally=Counter()
    with ZipFile(hand/"salidas.zip") as aa, ZipFile(secondary/"tramas.zip") as bb:
        for rid,row in sorted(reg.items()):
            y=read_y(inbox,rid,row["input"])
            bundle=[]
            for k in (0,1):
                p=np.frombuffer((inbox/f"{rid}-{k}.rgb").read_bytes(),np.uint8).reshape(256,256,3)
                values={}
                for meth in ("native","certified","prudent","projected","forced"):
                    key=f"{rid}-{k}-{labels[meth]}.rgb"
                    raw=aa.read(key)
                    check(H(raw)==choice["rgb"][key],"Respuesta de caja distinta")
                    values[meth]=arr(raw)
                check(np.array_equal(p,values["native"]),"Control de propuesta distinto")
                raw=bb.read(f"{rid}-{k}.rgb")
                check(H(raw)==truth_free["hashes"][f"{rid}-{k}.rgb"],"Salida adicional incorrecta")
                c=arr(raw)
                g,a=values["certified"],values["prudent"]
                keep=(blocks(g)!=blocks(p)).any(-1)
                check(np.array_equal(blocks(c),np.where(keep[...,None],blocks(g),blocks(a))),
                      "No se reproduce la composición")
                ok=np.abs(matrix_sum(g)-y)<=1
                check(np.array_equal(np.abs(matrix_sum(a)-y)<=1,np.abs(matrix_sum(c)-y)<=1),
                      "No se reproduce la cobertura")
                check(not (keep & ~ok).any(),"El filtro inicial cambió un grupo sin cumplir la suma")
                for m in ("projected","forced"):
                    check((abs(matrix_sum(values[m])-y)<=1).all(),"Candidato compatible fallido")
                tally["changed_by_old"]+=int(keep.sum())
                tally["changed_by_new"]+=int(np.any(blocks(p)!=blocks(a),axis=-1).sum())
                tally["both_eligible"]+=int(np.sum(ok & (abs(matrix_sum(a)-y)<=1)))
                bundle.append(np.stack([blocks(g),blocks(a),blocks(c)]))
            z=np.stack(bundle,axis=1)
            true_pairs+=int((z[0,0]!=z[0,1]).sum())
            for (label,num,den),state in traces.items():
                a=z[0]
                b=z[1 if label=="direct" else 2]
                actual=extreme_pair(a,b,y,num,den)
                costs=fixed_minimum(a,b,y,num,den)
                x=actual.witness.astype(np.int64)
                brute=(den-num)*((a-x)**2).sum(axis=(0,-1))-den*((b-x)**2).sum(axis=(0,-1))
                check(np.array_equal(brute,costs),"Desacuerdo de los algoritmos de extremos")
                state[0]+=actual.reference_sse
                state[1]+=actual.candidate_sse
                state[2].update(actual.witness.tobytes())
    check(true_pairs==truth_free["different_prior_entries"] and true_pairs>0,"Denominador no certificado")
    out=[]
    for (label,num,den),(base,value,h) in traces.items():
        gap=(den-num)*base-den*value
        out.append(dict(label=label,numerator=num,denominator=den,ref_sse=base,
                        candidate_sse=value,margin=str(gap),universal=gap>=0,
                        witnessed_pct=100*(base-value)/base,witness=h.hexdigest()))
    for label in ("direct","combined"):
        for r in truth_free[label]["trace"]:
            a,b,d=traces[(label,r["numerator"],r["denominator"])]
            check((a,b,d.hexdigest())==(r["reference"],r["candidate"],r["witness"]),"Testigo de cociente distinto")
            check(str((r["denominator"]-r["numerator"])*a-r["denominator"]*b)==r["signed_residual"],
                  "Pérdida extrema incongruente")
    report=dict(source=sha(hand/"cerrado.json"),supplement=sha(secondary/"costes.json"),
                verified=len(out),different=true_pairs,results=out,controls=dict(tally))
    unique(target/"diagnostico.json",encoded(report))
    print("Cierre técnico del cálculo sin originales",sha(target/"diagnostico.json"),round(perf_counter()-begin,2))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("op",choices=["rank","check"])
    p.add_argument("--dest",required=True,type=Path)
    p.add_argument("--inbox",type=Path)
    p.add_argument("--fixture",action="store_true")
    for k in ("source","hand","secondary","extra_box"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    check(not a.dest.resolve().is_relative_to(ROOT),"No escribir en el repositorio")
    if a.op=="rank":
        rank(a.inbox,a.dest,a.fixture)
    else:
        receive_supplement(a.extra_box,a.secondary)
        check_decisions(a.source,a.hand,a.secondary,a.dest)
