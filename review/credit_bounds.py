"""Cotas enteras para el porcentaje de remuestras que queda debajo del 20 %.

Análisis posterior a la prueba, con créditos como conglomerados. No simula
otra adquisición y no cambia las estimaciones principales por fotografía.
"""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import csv
import json
import unicodedata
import numpy as np

RESULTS = Path(__file__).resolve().parents[1]/"results"
UNIT = 1 << 56


def require(test, reason):
    if not test:
        raise ValueError(reason)


def bracket(values, step, unit=UNIT):
    """Acotar Pr(suma > 0) al extraer n valores de n con reemplazo.

    Se redondean hacia abajo tanto las marcas como la masa de probabilidad.
    Cada celda es una cota inferior. La masa que falta se cobra al peor caso.
    """
    n=len(values)
    require(n>0 and type(step) is int and step>0,"Escala o muestra inválida.")
    require(type(unit) is int and 0<unit and n*unit < (1<<64),"Riesgo de desbordamiento.")
    require(all(type(a) is int for a in values),"Se necesitan errores enteros.")
    v=[a//step for a in values]
    low=min(v)
    shifts=[k-low for k in v]
    width=max(shifts)
    p=np.array([unit],dtype=np.uint64)
    div=np.uint64(n)
    for j in range(1,n+1):
        acc=np.zeros(j*width+1,dtype=np.uint64)
        for start in shifts:
            acc[start:start+len(p)]+=p
        # La suma de acc es n veces la masa anterior, nunca mayor que n*unit.
        require(int(acc.sum(dtype=np.uint64))==n*int(p.sum(dtype=np.uint64)),
                "Se perdió masa antes de redondear.")
        acc//=div
        p=acc
    def above(bound):
        # Accedemos a todas las celdas con marca total estrictamente mayor.
        index=max(0,bound+1-n*low)
        return int(p[index:].sum(dtype=np.uint64))
    missing=unit-int(p.sum(dtype=np.uint64))
    lower=above(0)
    upper=above(-n)+missing
    require(0<=lower<=upper<=unit,"Cotas inconsistentes.")
    return dict(draws=n,step=step,cells=len(p),unit=unit,lost_units=missing,
                lower=lower,upper=upper,lower_pct=100*lower/unit,upper_pct=100*upper/unit,
                over_025=40*lower>unit,under_025=40*upper<unit)


def census():
    manifest=RESULTS.parent/"data"/"wave-commons.json"
    meta=json.loads(manifest.read_text(encoding="utf8"))
    authors={r["id"]:"".join(c for c in unicodedata.normalize("NFC",r["author"].casefold())
                            if c.isalnum()) for r in meta["items"]}
    source=RESULTS/"wave"/"trials.csv"
    other=RESULTS/"digital"/"scenes.csv"
    for p,log,field in [(source,"audit.json","digests"),(other,"summary.json","files")]:
        expected=json.loads((p.parent/log).read_text(encoding="utf8"))[field][p.name]
        require(sha256(p.read_bytes()).hexdigest()==expected,"La tabla cambió.")
    def get(p,key,targets):
        data={}
        with p.open(encoding="utf8",newline="") as f:
            for row in csv.DictReader(f):
                if row[key] in targets:
                    pair=(row["id"],row[key])
                    require(pair not in data,"Fila repetida.")
                    data[pair]=int(row["sse"])
        require(set(data)=={(i,k) for i in authors for k in targets},"Faltan casos.")
        return data
    tags=("wave-0","wave-1","wave-2")
    wave=get(source,"condition",("edge",*tags))
    digital=get(other,"method",("full",))
    # MSE_wave es el promedio de tres lecturas. El factor 196608 se cancela.
    # R < 20  <=>  5*MSE_método - 4*MSE_bordes > 0.
    a=defaultdict(int)
    b=defaultdict(int)
    for name,who in authors.items():
        base=wave[name,"edge"]
        require(base>0,"Cociente indefinido.")
        a[who]+=5*sum(wave[name,t] for t in tags)-12*base
        b[who]+=5*digital[name,"full"]-4*base
    require(len(authors)==80 and len(a)==len(b)==63,"Cohorte incorrecta.")
    return dict(scope="Exploratory credit bootstrap, strict R < 20 percent, integer bounds",
                images=len(authors),credits=len(a),
                wave=bracket(list(a.values()),16384),
                full=bracket(list(b.values()),524288))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path)
    a=cli.parse_args()
    report=census()
    print(json.dumps(report,indent=2))
    if a.out:
        with a.out.open("x",encoding="utf8",newline="\n") as f:
            f.write(json.dumps(report,indent=2)+"\n")
