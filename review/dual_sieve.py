"""Comprobación entera de la zona finita de la cota para dos errores.

El verificador solo descarta una máscara si encuentra un testigo explícito.
No hace falta que este recorrido de diferencias produzca todos los testigos.
"""
from collections import Counter
import json
from math import comb
import numpy as np

LOW = 443508
HIGH = 443522
CASES = [(a,w) for a in range(3,15) for w in range(LOW,HIGH-a+1)]


def bands():
    # Coordenadas centradas impares. El producto cartesiano tiene 65 536 puntos.
    u,v = np.meshgrid(np.arange(-255,256,2),np.arange(-255,256,2))
    def count(x):
        return int(x.sum())
    basic = count(abs(u+v)<=256)
    minus = abs(u+v+2)<=256
    short = (abs(u)<=249)&(abs(v)<=249)
    coarse = count(short & (abs(u+v)<=248))
    split = count(short & (abs(2*u+v)<=500))
    row = count(u+v==256)
    lower = [3*basic, 9*coarse, 9*basic, 3*(3*basic-2*row),
             3*(3*basic-2), 9*split]
    for threshold in [257,3,1]:
        keep = minus & ((u+v<254)|(v>=threshold))
        lower.append(3*(basic+2*count(keep)))
    lower.append(lower[-1]+18)
    assert lower == [147840,420750,443520,442752,443514,492192,
                     442740,443502,443508,443526]
    assert 3*(comb(257,2)-1)==387*255
    assert len(CASES)==78
    return dict(basic=basic,coarse=coarse,split=split,shifted=count(minus),
                removed_row=count(u+v==254),successive_bounds=lower)


def exclusion(d):
    """Cada bit marcado corresponde a una combinación concreta (A,w) descartada."""
    # Las dos palabras de 64 bits contienen 78 indicadores en total.
    keep = np.zeros((1031, 121, 2), dtype=np.uint64)
    for i,(a,w) in enumerate(CASES):
        mask = np.uint64(1 << (i%64))
        for t in range(-2,3):
            # delta=(t+B+C-d, -B, -C, d). El primer componente debe caber.
            start = 515-255-t
            center = 60 + (w-LOW)*d+a*t
            keep[start:start+511,center-2:center+3,i//64] |= mask
    return keep


def sieve(p, q, d, live, lookup):
    """Seleccionar C por división entera, sin usar inversos modulares."""
    b = np.arange(1 if d==0 else -255,256,dtype=np.int32)
    target = LOW*d - p[:,None]*b
    c = (target + q//2)//q
    residual = q*c - target
    # Con d <= 2, un residuo fuera de [-30,52] nunca elimina una máscara.
    i,j = np.nonzero((abs(c)<=255) & (residual>=-30) & (residual<=52))
    if not len(i):
        return
    loc = 515 + b[j] + c[i,j] - d
    flags = lookup[loc, 60+residual[i,j]]
    # Un mismo p puede aportar muchos testigos para (A,w).
    np.bitwise_and.at(live,i,~flags)


def witness(a,p,q,w,d):
    """Búsqueda más lenta que produce una diferencia comprobable directamente."""
    for b in range(-255,256):
        for t in range(-2,3):
            c=(w*d+a*t-p*b+q//2)//q
            diff=(t+b+c-d,-b,-c,d)
            if max(map(abs,diff))>255 or not any(diff):
                continue
            weights=(a,a+p,a+q,a+w)
            val=sum(t*u for t,u in zip(diff,weights))
            if abs(val)<=2:
                assert abs(sum(diff))<=2
                return list(diff)
    return None


def left(p,live):
    for j in np.flatnonzero(live.any(1)):
        for k,(a,w) in enumerate(CASES):
            if int(live[j,k//64])>>(k%64)&1:
                yield a,int(p[j]),w


def scan():
    counts = bands()
    lookups = [exclusion(d) for d in range(3)]
    initial = np.array([2**64-1,2**(len(CASES)-64)-1],dtype=np.uint64)
    total = 0
    histogram = Counter()
    proofs = []
    for q in range(387,3535):
        p = np.arange(3, q-2, dtype=np.int32)
        total += len(p)
        live = np.tile(initial,(len(p),1))
        for d in range(3):
            if not len(p):break
            sieve(p,q,d,live,lookups[d])
            alive = live.any(1)
            p,live = p[alive],live[alive]
            histogram[d] += int(np.bitwise_count(live).sum())
            if d==1:
                for a,i,w in left(p,live):
                    diff=witness(a,i,q,w,2)
                    if diff is None:
                        raise ValueError(f"Revisar {(a,i,q,w)}")
                    proofs.append(dict(weights=[a,a+i,a+q,a+w],difference=diff))
        if len(p):
            raise ValueError(f"Quedan candidatos con q={q}")
    assert total==sum(q-5 for q in range(387,3535))
    return dict(bands=counts,pairs=total,offsets=len(CASES),candidates=total*len(CASES),
                after=[histogram[i] for i in range(3)],last=proofs)


if __name__=="__main__":
    print(json.dumps(scan(),ensure_ascii=False,indent=2))
