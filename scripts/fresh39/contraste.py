"""Revisión numérica tras el cierre de las cajas de R39.

La tabla aleatoria ya no se edita. Esta lectura añade el sentido de cada código,
verifica las pérdidas y cierres y deriva el suplemento por separado.
"""
import argparse
import csv
import json
import math
from pathlib import Path
from zipfile import ZipFile
from collections import Counter

import numpy as np
from scipy.ndimage import uniform_filter

from inputs_a import ROOT, METHODS, read, sha, unique, encoded, check, H
from antes import arr, copy_delivery, read_y
from review.safe_scores import second_bound
from vida_forge.windows import blocks, image
from vida_forge.window_robust import max_damage
from vida_forge.window_policy import constrain
from vida_forge.safe_band import inside_band
from vida_forge.safe_rounding import alternatives
from scripts.window_input import SEEDS, effective_seed

COUNT=256*256*3
CELLS=128*128*3


def table(path):
    with path.open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))


def write_csv(file,items):
    with file.open("x",encoding="utf8",newline="") as f:
        data=csv.DictWriter(f,fieldnames=list(items[0]),lineterminator="\n")
        data.writeheader()
        data.writerows(items)


def signed_blocks(a):
    return np.stack([a[0::2,0::2],a[0::2,1::2],a[1::2,0::2],a[1::2,1::2]],axis=-1).astype(np.int64)


def ssim_check(x,y):
    # Equivalente al SSIM local de ventana 7×7, con varianza de muestra.
    # Se usa otra disposición de ejes y se excluyen los tres píxeles de margen.
    x,y=x.astype(np.float64),y.astype(np.float64)
    def local(z):
        return uniform_filter(z,size=(7,7,1),mode="reflect")[3:-3,3:-3]
    u,v=local(x),local(y)
    c=(local(x*y)-u*v)*(49/48)
    vv=(local(x*x)+local(y*y)-u*u-v*v)*(49/48)
    a=(2*u*v+2.55**2)/(u*u+v*v+2.55**2)
    b=(2*c+7.65**2)/(vv+7.65**2)
    return float(np.mean(a*b))


def observed(z,ref,y,p,prior_loss):
    candidate=signed_blocks(z)
    x=signed_blocks(ref)
    diff=abs(candidate-x)
    sq=(diff**2).sum(-1)
    change=sq-prior_loss
    before=abs(p-x)
    sse=int(sq.sum())
    absolute=int(diff.sum())
    result=dict(sse=sse,absolute=absolute,mse=sse/COUNT,mae=absolute/COUNT,
          psnr=10*math.log10(255**2*COUNT/sse) if sse else None,ssim=ssim_check(ref,z),
          unchanged=int((candidate==p).all(-1).sum()),
          incompatible=int((abs(candidate.sum(-1)-y)>1).sum()),
          worse=int((change>0).sum()),better=int((change<0).sum()),tie=int((change==0).sum()),
          harm_sse=int(change[change>0].sum()),repaired_sse=int(-change[change<0].sum()),
          pixel_harm=int((diff>before).sum()),pixel_improved=int((diff<before).sum()),
          exact_groups=int((sq==0).sum()),exact_rgb_blocks=int((sq==0).all(-1).sum()),
          exact_pixels=int((diff==0).all(2).sum()))
    return result,sq,candidate


def validate_row(old,check_row):
    for key,value in check_row.items():
        if value is None:
            check(old[key]=="","Pérdida infinita no identificada")
        elif isinstance(value,int):
            check(int(old[key])==value,"Discrepancia entera de "+key)
        else:
            check(math.isclose(value,float(old[key]),abs_tol=1e-9,rel_tol=1e-9),"Discrepancia en "+key)


def audit_proposals(v,y):
    p=v["native"]
    baseline=v["certified"]
    proj=v["projected"]
    # Contrastar el filtro previo por una segunda maximización, usando las tres sumas.
    lim=second_bound(p,proj,y)
    check(np.array_equal(np.where((lim<=0)[...,None],proj,p),baseline),"No se repitió G29")
    check(np.array_equal(blocks(constrain(image(p).astype(np.uint8),y)),proj),"Proyección diferente")
    alt=alternatives(p,y)
    for label in ("hybrid","common","balanced"):
        check(np.array_equal(v[label],alt[label].values),"R37 distinto")
    duo=inside_band(p,y)
    check(np.array_equal(duo.prudent.values,v["prudent"]) and
          np.array_equal(duo.forced.values,v["forced"]),"R38 distinto")
    t=v["prudent"]
    w=v["cascade"]
    check(np.array_equal(w,inside_band(baseline,y).prudent.values),"La composición ha cambiado")
    bad=np.roll(y,1,axis=1)
    check(np.array_equal(inside_band(p,bad).prudent.values,v["shift"]),"Cambio de medición distinto")
    check(np.array_equal(v["classic_plus"],inside_band(v["classic"],y).prudent.values),
          "Revisión clásica diferente")
    from_input=second_bound(p,t,y)
    from_old=second_bound(baseline,w,y)
    forced=second_bound(p,v["forced"],y)
    c_bnd=second_bound(p,w,y)
    wrong=abs(t.sum(-1)-y)>1
    check(np.array_equal(wrong,forced>0),"Abstención sin justificar")
    # Al monitorizar el fallo deliberado de registro, se aplica la banda usada por el método.
    check((second_bound(p,v["shift"],bad)<=0).all(),"El control de desalineación no estaba protegido en su propia banda")
    check((from_input<=0).all() and (from_old<=0).all() and (c_bnd<=0).all(),"Error de seguridad")
    check(np.array_equal(c_bnd,max_damage(p,w,y)) and np.array_equal(from_input,duo.prudent.worst_change),
          "Los dos máximos no coinciden")
    return dict(guaranteed_direct=int(-from_input.sum()),guaranteed_cascade=int(-c_bnd.sum()),
                guaranteed_old_to_cascade=int(-from_old.sum()),at_risk_if_forced=int((forced>0).sum()),
                old_valid=int((abs(baseline.sum(-1)-y)<=1).sum()))


def metadata(guard,ids,fixture):
    if fixture:
        return {rid:dict(group="qa",month=0,source="fixture") for rid in ids}
    meta=load_secure(guard)
    check(set(meta)==set(ids),"Se alteró el manifiesto")
    return {rid:dict(group=d["group"],month=d["month"],source=d["meta"]["source"])
            for rid,d in meta.items()}


def load_secure(guard):
    path=guard/"registro/seleccion.json"
    check(sha(path)==read(ROOT/"results/fresh39/sample.json")["private_manifest"],"Reserva incoherente")
    return {x["rid"]:x for x in read(path)["items"]}


def score(a):
    check(not a.out.resolve().is_relative_to(ROOT),"Los resultados se guardan fuera del código")
    a.out.mkdir(exist_ok=False,parents=True)
    receipt=copy_delivery(a.judge,a.out,["tabla.csv"])
    check(sha(a.out/"tabla.csv")==receipt["table"] and
          sha(a.hand/"entrega.json")==receipt["inputs"],"Tabla o entrada no sellada")
    released=read(a.hand/"cerrado.json")
    check(sha(a.hand/"salidas.zip")==released["container"],"Salidas alteradas")
    check(sha(a.source/"claves.json")==released["alias"],"La asignación de etiquetas cambió")
    codes=read(a.source/"claves.json")
    check(set(codes)==set(METHODS) and len(set(codes.values()))==len(METHODS),"Esquema diferente")
    idx=read(a.source/"buzon/indice.json")
    check(sha(a.source/"buzon/indice.json")==released["source"],"Buzón inválido")
    registry=read(a.hand/"entrega.json")["rgb"]
    aux=read(a.extra/"costes.json")
    stamps=read(a.pre/"diagnostico.json")
    check(stamps["source"]==sha(a.hand/"cerrado.json") and stamps["supplement"]==sha(a.extra/"costes.json"),
          "Revisión previa diferente")
    check(sha(a.extra/"tramas.zip")==aux["container"] and
          sha(a.extra/"propiedades.csv")==aux["properties"],"R40 diferente")
    if not a.fixture:
        check(a.order.name=="orden.json" and sha(a.order)==a.order_hash and
              sha(a.pre/"diagnostico.json")==a.pre_hash,"Fijación de grupos o certificado incorrectos")
        check(sha(a.guard/"fijado.json")==sha(ROOT/"results/fresh39/sample.json"),"No es la prueba nueva")
        check(len(idx)==144,"Muestra incompleta")
    else:
        check(len(idx)==6,"Error de separación sintética")
    order=read(a.order)
    labels=metadata(a.guard,idx,a.fixture)
    first=table(a.out/"tabla.csv")
    old={(v["id"],int(v["replica"]),v["code"]):v for v in first}
    check(len(old)==len(first)==len(idx)*2*len(METHODS),"Tabla incompleta")
    attr={(v["id"],int(v["replica"])):v for v in table(a.extra/"propiedades.csv")}
    results,rows=[],[]
    new_rank=[]
    refdir=a.hand/"originales"
    check_sources=read(refdir/"relacion.json")
    hist=Counter()
    with ZipFile(a.hand/"salidas.zip") as zz,ZipFile(a.extra/"tramas.zip") as uu:
        for i,(rid,record) in enumerate(sorted(idx.items())):
            raw=(refdir/(rid+".rgb")).read_bytes()
            check(H(raw)==check_sources[rid]["original"],"Cambió un original")
            x=arr(raw)
            x4=signed_blocks(x)
            y=read_y(a.source/"buzon",rid,record["input"])
            noises=y-x4.sum(-1)
            check(abs(noises).max()<=1,"Medición fuera de contrato")
            hist.update({j:int((noises==j).sum()) for j in [-1,0,1]})
            variability=sum(int(np.sum(abs(y.take(indices=range(127),axis=k)-
                                y.take(indices=range(1,128),axis=k)))) for k in [0,1])
            check(variability==order[rid]["variation_sum"],"La agrupación no se repite")
            new_rank.append((variability,rid))
            for r in (0,1):
                base=rid+"-"+str(r)
                p=arr((a.source/"buzon"/(base+".rgb")).read_bytes())
                check(H(p.tobytes())==record["candidates"][r],"Ha cambiado la propuesta")
                q=signed_blocks(p)
                prior=((q-x4)**2).sum(-1)
                data=dict(id=rid,**labels[rid],replica=r,nominal=SEEDS[r],seed=effective_seed(rid,SEEDS[r]),
                          rank=order[rid]["rank"],variation=variability)
                losses={}
                values={}
                for method in (*METHODS,"cascade"):
                    if method=="cascade":
                        name=base+".rgb"
                        payload=uu.read(name)
                        check(H(payload)==aux["hashes"][name],"Cambio en la segunda regla")
                    else:
                        name=base+"-"+codes[method]+".rgb"
                        payload=zz.read(name)
                        check(H(payload)==registry[name],"Cambio en la primera regla")
                    numbers,losses[method],values[method]=observed(arr(payload),x,y,q,prior)
                    if method!="cascade":
                        validate_row(old.pop((rid,r,codes[method])),numbers)
                    rows.append(dict(**data,method=method,**numbers))
                check(np.array_equal(q,values["native"]),"No fue la propuesta inicial")
                diagnostics=audit_proposals(values,y)
                untouched=np.all(values["certified"]==q,axis=-1)
                delta=losses["certified"]-losses["prudent"]
                benefit=losses["certified"]-losses["cascade"]
                check(np.array_equal(benefit,np.where(untouched,delta,0)),"No cierra la descomposición")
                check((benefit>=0).all() and (prior>=losses["cascade"]).all(),"Cascada perjudicial")
                check((prior>=losses["prudent"]).all(),"Pérdida no protegida")
                false_band=abs(np.roll(y,1,axis=1)-x4.sum(-1))>1
                check(not ((losses["shift"]>prior)&~false_band).any(),"Daño con señal válida")
                record_c=attr.pop((rid,r))
                check(diagnostics["guaranteed_old_to_cascade"]==int(record_c["guaranteed_sum"]),
                      "Diferencia en el margen garantizado")
                results.append(dict(**data,**diagnostics,untouched_groups=int(untouched.sum()),
                    saved_on_untouched=int(delta[untouched].sum()),saved_on_changed=int(delta[~untouched].sum()),
                    prudent_harms_old=int((delta<0).sum()),prudent_improves_old=int((delta>0).sum()),
                    cascade_harms_old=int((benefit<0).sum()),cascade_improves_old=int((benefit>0).sum()),
                    false_band_shift=int(false_band.sum()),guaranteed_bound_violations=0))
            if (i+1)%12==0:print("Cotejo",i+1,"/",len(idx),flush=True)
    check(not old and not attr,"Filas sin verificar")
    check(all(order[r]["rank"]==i+1 for i,(_,r) in enumerate(sorted(new_rank))),"Orden de estratos incorrecto")
    write_csv(a.out/"metrics.csv",rows)
    write_csv(a.out/"decomposition.csv",results)
    write_csv(a.out/"cascade.csv",table(a.extra/"propiedades.csv"))
    unique(a.out/"bounds.json",encoded(stamps))
    totals=dict(images=len(idx),rows=len(rows),anonymous_rows=len(first),classes=len(codes)+1,
                replicas=2,measurement_noise=dict(hist),metric_sha256=sha(a.out/"metrics.csv"),
                check_decomposition=sha(a.out/"decomposition.csv"),capsule=receipt["table"],
                elapsed_s=receipt["elapsed"],role="second-reader",fixture=a.fixture)
    unique(a.out/"audit.json",encoded(totals))
    print(json.dumps(totals,indent=2))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ("out","judge","hand","source","guard","extra","pre","order"):
        cli.add_argument("--"+k,required=True,type=Path)
    cli.add_argument("--fixture",action="store_true")
    cli.add_argument("--order-hash")
    cli.add_argument("--pre-hash")
    score(cli.parse_args())
