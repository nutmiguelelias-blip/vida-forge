"""Recalcular R39 desde las sumas de cuadrados anónimas. No importa VIDA ni lee summary.json.

Con Python estándar se obtiene el contraste puntual. Añadir --intervalo requiere NumPy
para generar las mismas multiplicidades de la prueba y permite contrastar el intervalo.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import csv
import json
import re

DRAWS=200_000
SEED=39161216
THRESHOLD=Fraction(955,100)
CHANNELS=3*256*256


def need(condition,message):
    if not condition:
        raise ValueError(message)


def totals(data,aliases,origin):
    # Solo se utilizan id, replica, code y sse. Ningún porcentaje precalculado.
    codes=set(aliases.values())
    need(len(aliases)==11 and codes=={f"C{i:02d}" for i in range(11)},"Diccionario inválido")
    need({"prudent","certified"}<=set(aliases),"Falta un competidor")
    group={q["id"]:q["group"] for q in origin}
    counts=Counter(group.values())
    need(len(group)==len(origin)==144 and len(counts)==12 and set(counts.values())=={12},
         "Muestra o estratos incompletos")
    need(all(re.fullmatch(r"[0-9a-f]{24}",rid) for rid in group),"Clave incorrecta")
    errors={}
    for r in data:
        rid=r["id"]
        need(rid in group and r["replica"] in {"0","1"} and r["code"] in codes,"Fila no admitida")
        slot=(rid,r["replica"],r["code"])
        need(slot not in errors,"Fila repetida")
        value=int(r["sse"])
        need(0<=value<=CHANNELS*255**2,"Pérdida fuera del intervalo RGB")
        errors[slot]=value
    need(len(errors)==len(group)*2*len(codes),"El juez no evaluó todas las opciones")
    def one(rid,key):
        return sum(errors[rid,rep,aliases[key]] for rep in ("0","1"))
    pairs=[(group[i],i,one(i,"prudent"),one(i,"certified")) for i in group]
    need(all(o>0 for _,_,_,o in pairs),"Revisar fotos sin error del rival")
    return sorted(pairs)


def gain(change,control):
    return Fraction(100*(control-change),control)


def estimate(pairs):
    t=sum(r[2] for r in pairs)
    g=sum(r[3] for r in pairs)
    den=2*len(pairs)*CHANNELS
    margin=(10000-955)*g-10000*t
    return dict(photos=len(pairs),sse_t=t,sse_g=g,mse_t=t/den,mse_g=g/den,
                pct=float(gain(t,g)),margin_955=margin,point_at_least_955=margin>=0,
                wins=sum(a<b for _,_,a,b in pairs),
                ties=sum(a==b for _,_,a,b in pairs),
                losses=sum(a>b for _,_,a,b in pairs))


def interval(pairs,draws=DRAWS):
    import numpy as np
    rng=np.random.default_rng(SEED)
    totals=np.zeros((draws,2),dtype=np.int64)
    for key in sorted({r[0] for r in pairs}):
        block=np.array([r[2:] for r in sorted(pairs) if r[0]==key],dtype=np.int64)
        weights=rng.multinomial(len(block),[1/len(block)]*len(block),size=draws)
        # Todas las cuentas se hacen sobre enteros antes de formar los cocientes.
        totals+=weights@block
    need((totals[:,1]>0).all(),"Réplica con denominador cero")
    # Comparar fracciones incluso en los empates, sin redondear el umbral.
    ordered=sorted(gain(int(a),int(b)) for a,b in totals)

    def percentile(k):
        rank=Fraction((draws-1)*k,40)
        i=rank.numerator//rank.denominator
        frac=rank-i
        return (1-frac)*ordered[i]+frac*ordered[min(i+1,draws-1)]
    low,high=percentile(1),percentile(39)
    return dict(ci=[float(low),float(high)],positive=low>0,
           decision="meets" if low>=THRESHOLD else "below" if high<THRESHOLD else "uncertain",
           draws=draws,seed=SEED)


def calculate(root,with_interval):
    def read(name):return json.loads((root/name).read_bytes())
    path=root/"anonymous.csv"
    need(sha256(path.read_bytes()).hexdigest()==read("audit.json")["capsule"],"Cambió la tabla")
    with path.open(encoding="utf8",newline="") as f:
        paired=totals(csv.DictReader(f),read("aliases.json"),read("sources.json")["entries"])
    result=estimate(paired)
    if with_interval:
        result.update(interval(paired))
    return result


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--base",type=Path,default=Path(__file__).resolve().parents[2]/"results/fresh39")
    p.add_argument("--intervalo",action="store_true")
    a=p.parse_args()
    print(json.dumps(calculate(a.base,a.intervalo),indent=2))
