"""Prueba finita independiente de IntegerCut, sin cargar redes ni fotografías."""
from fractions import Fraction as F
from itertools import product
from argparse import ArgumentParser
import json
from pathlib import Path

CENTER = (1,1,1,1)
PROJECTION = (F(3,4),F(3,4),F(5,4),F(5,4))
FOUR = ((0,1,1,1),(1,0,1,1),(1,1,2,1),(1,1,1,2))


def agrees(x):
    a,b,c,d = x
    return min(x)>=0 and max(x)<=255 and abs(sum(x)-4)<=1 and a+b<c+d


def loss(p,q):
    return sum((i-j)**2 for i,j in zip(p,q,strict=True))


def calculate():
    # Por no negatividad y suma a lo sumo 5, ningún compatible supera 5.
    all_valid = [p for p in product(range(6),repeat=4) if agrees(p)]
    if not all(x in all_valid for x in FOUR) or agrees(CENTER):
        raise AssertionError("Ejemplo mal construido")
    rows = []
    for p in all_valid:
        errors = [loss(p,x) for x in FOUR]
        delta = loss(CENTER,p)-loss(PROJECTION,p)
        if (max(errors)<2 or sum(errors)<6 or delta<F(1,4)
                or any(loss(PROJECTION,x)!=F(3,4) for x in FOUR)):
            raise AssertionError("Contraejemplo a la cuenta exacta")
        rows.append(dict(p=p,errors=errors,worst=max(errors),average=sum(errors)/4,
                         fractional_gain=float(delta)))
    return dict(witnesses=FOUR,center=CENTER,fractional=tuple(map(float,PROJECTION)),
                count=len(rows),feasible=rows,min_worst=min(r["worst"] for r in rows),
                min_sum=min(sum(r["errors"]) for r in rows),
                least_fractional_gain=min(r["fractional_gain"] for r in rows))


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    args = parser.parse_args()
    result = calculate()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in result.items() if k!="feasible"})
