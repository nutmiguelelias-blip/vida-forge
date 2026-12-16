"""Caja complementaria. Sin claves ni referencia. Usa las dos semillas a la vez."""
import csv
import hashlib
import sys
from pathlib import Path
from time import monotonic
from zipfile import ZipFile, ZipInfo,ZIP_STORED
import numpy as np

sys.path.insert(0,str(Path("material").resolve()))
from precinto import BASE, IN, start, verify, finish, digest, sha, read, unpack_y, write, jsonbytes
from vida_forge.windows import blocks, image
from vida_forge.window_policy import constrain
from vida_forge.window_robust import certify, max_damage
from vida_forge.safe_band import inside_band
from cotas import min_ratio, extreme_pair


def load_one(rid, record):
    buf=(IN/"buzon"/(rid+".sum")).read_bytes()
    verify(digest(buf)==record["input"],"Medición inesperada")
    y=unpack_y(buf)
    a=[]
    for k in (0,1):
        raw=(IN/"buzon"/f"{rid}-{k}.rgb").read_bytes()
        verify(digest(raw)==record["candidates"][k],"Propuesta diferente")
        a.append(np.frombuffer(raw,dtype=np.uint8).reshape(256,256,3))
    return y,a


def fixed(stream,key,a):
    info=ZipInfo(key,(2026,12,16,0,0,0))
    info.compress_type=ZIP_STORED
    stream.writestr(info,a.tobytes())


def make(p,y):
    g=certify(p,constrain(p,y),y)[0]
    a,b=blocks(p),blocks(g)
    direct=inside_band(a,y).prudent
    c=inside_band(b,y).prudent
    v=c.values
    touched=(a!=b).any(-1)
    moved=(v!=b).any(-1)
    oldvalid=np.abs(b.sum(axis=-1,dtype=np.int64)-y)<=1
    ok1=inside_band(v,y).prudent.values
    ok2=inside_band(direct.values,y).prudent.values
    hit=direct.compatible
    q=max_damage(b,v,y)
    d=max_damage(b,direct.values,y)
    stats=dict(groups=int(touched.size),prior_changes=int(touched.sum()),
            kept=int((touched&~moved).sum()),added=int(moved.sum()),
            combined_miss=int((~c.compatible).sum()),initial_miss=int((~oldvalid).sum()),
            was_valid_now_missed=int((oldvalid&~c.compatible).sum()),
            coverage_differences=int((hit!=c.compatible).sum()),
            changes_repeating_direct=int((ok2!=direct.values).sum()),
            changes_repeating_combined=int((ok1!=v).sum()),
            maximum_vs_prior=int(q.max()),maximum_vs_input=int(max_damage(a,v,y).max()),
            possible_harm_prior=int((q>0).sum()),possible_harm_input=int((max_damage(a,v,y)>0).sum()),
            direct_may_harm_prior=int((d>0).sum()),guaranteed_sum=int(-q.sum()),
            combined_rule_difference=int((v!=np.where(touched[...,None],b,direct.values)).any(-1).sum()))
    return stats, b, direct.values, v


def main():
    stamp=start("# Aplicación sucesiva a lecturas fijas\n\nSe espera que el número de grupos por imagen y realización sea 49 152. Si una opción tiene cero coste frente a sí misma y es compatible, otra aplicación prudente debe conservarla. Ningún original se abre aquí.",
                ["sucesion.py","cotas.py","precinto.py","vida_forge","buzon"])
    inputs=IN/"buzon"
    index=read(inputs/"indice.json")
    repo=BASE/"intermedio"
    repo.mkdir()
    tables=[]
    sigs={}
    differing=0
    with ZipFile(BASE/"tramas.zip","x") as stream:
        for rid,row in sorted(index.items()):
            y,initial=load_one(rid,row)
            paired=[]
            for k,p in enumerate(initial):
                stats,g,a,c=make(p,y)
                tables.append(dict(id=rid,replica=k,**stats))
                paired.append(np.stack([g,a,c]))
                rgb=image(c)
                key=f"{rid}-{k}.rgb"
                sigs[key]=digest(rgb.tobytes())
                fixed(stream,key,rgb)
            pack=np.stack(paired,axis=1)
            differing+=int((pack[0,0]!=pack[0,1]).sum())
            # El archivo de trabajo no contiene la respuesta de referencia.
            np.save(repo/(rid+".npy"),pack,allow_pickle=False)
    verify(differing>0,"Se requiere estudiar el caso de denominador cero")
    with (BASE/"propiedades.csv").open("x",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(tables[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(tables)

    def solver(choice):
        def compute(n,d):
            r=c=0
            hh=hashlib.sha256()
            for rid in sorted(index):
                y=unpack_y((inputs/(rid+".sum")).read_bytes())
                a=np.load(repo/(rid+".npy"),allow_pickle=False)
                o=extreme_pair(a[0],a[choice],y,n,d)
                r+=o.reference_sse
                c+=o.candidate_sse
                hh.update(o.witness.tobytes())
            return r,c,hh.hexdigest()
        return min_ratio(compute)

    note=dict(inputs=sha(inputs/"indice.json"),hashes=sigs,container=sha(BASE/"tramas.zip"),
              properties=sha(BASE/"propiedades.csv"),different_prior_entries=differing,
              direct=solver(1),combined=solver(2))
    write(BASE/"costes.json",jsonbytes(note))
    finish(dict(inputs=len(index),outputs=len(sigs),digest=sha(BASE/"costes.json"),elapsed_s=monotonic()-stamp),
           "EXACTO. Se guardaron "+str(len(sigs))+" salidas complementarias y cálculos con las dos realizaciones bajo una misma verdad.\n\n"
           "NO MEDIDO. No hubo acceso a originales ni a pérdidas empíricas. Las cotas se deben interpretar bajo las hipótesis de suma.")


if __name__=="__main__":main()
