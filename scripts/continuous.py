"""Exclusión por regiones. Coordenadas homogéneas con enteros de Python."""
import argparse
from base64 import b64encode
from hashlib import sha256
import json
from math import gcd
from pathlib import Path
from time import perf_counter
import zlib

from vida_forge.coded import certificate
from vida_forge.probes import differences


def intersect(a, b, va, vb):
    # Las funciones lineales en los dos extremos tienen signos opuestos.
    u, v = abs(vb), abs(va)
    x, y, z = (u*s+v*t for s,t in zip(a,b))
    k = gcd(x,y,z)
    return x//k, y//k, z//k


def cut(poly, p, q, r):
    """Conserva el cierre de la parte estrictamente positiva de pX+qY+r."""
    vals = [p*x+q*y+r*z for x,y,z in poly]
    if max(vals) <= 0:
        return ()
    if min(vals) >= 0:
        return poly
    new = []
    for i, (b, vb) in enumerate(zip(poly, vals)):
        a, va = poly[i-1], vals[i-1]
        if va*vb < 0:
            new.append(intersect(a,b,va,vb))
        if vb >= 0:
            new.append(b)
    return tuple(new)


def rational_point(poly):
    # Media con pesos positivos proporcionales al denominador. Está en el interior.
    return tuple(map(sum, zip(*poly)))


def exclusion(m, T, max_nodes=2_000_000):
    if not 1 <= m <= 31 or not 1 <= T <= 1500:
        raise ValueError("Dominio de cálculo del piloto")
    start=perf_counter()
    order=differences(m)
    log=bytearray()
    work=[(((0,0,1),(T,T,2),(0,T,1)),0)]
    count=peak=0
    while work:
        poly, depth = work.pop()
        x,y,z=rational_point(poly)
        ty=T*z
        culprit=next(((a,b,c) for a,b,c in order if abs(a*x+b*y+c*ty)<=z),None)
        if culprit is None:
            # Un punto estrictamente admisible permite un ejemplo entero con g=2z+1.
            mask=(0,2*x,2*y,2*ty)
            control=certificate(mask,m,z)
            if not control["valid"]:
                raise ArithmeticError("Se perdió la separación")
            return dict(M=m,T=T,excluded=False, point=[x,y,z], integer_mask=mask,
                        noise=z, check=control, nodes=count, seconds=perf_counter()-start)
        p,q,r=culprit
        if count >= max_nodes:
            raise RuntimeError("Límite de particiones por caso")
        count+=1
        peak=max(peak,depth)
        log.extend((p+32,q+32,r+32))
        for sign in (-1,1):
            tail=cut(poly,sign*p,sign*q,sign*r*T-1)
            if tail:
                if tail == poly:
                    raise ArithmeticError("La partición no avanza")
                work.append((tail,depth+1))
    return dict(M=m,T=T,excluded=True,nodes=count,depth=peak,seconds=perf_counter()-start,
                format="preorder-positive-first/int8+32/zlib/base64",
                sha256=sha256(log).hexdigest(), witness=b64encode(zlib.compress(log,9)).decode("ascii"))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cases",nargs="+",default=["1/4","1/5","5/32","5/33","9/82","13/156","17/254"])
    p.add_argument("--max-nodes",type=int,default=2_000_000)
    a=p.parse_args()
    rows=[]
    for test in a.cases:
        m,T=map(int,test.split("/"))
        row=exclusion(m,T,a.max_nodes)
        print({k:v for k,v in row.items() if k not in ("format","witness","sha256")},flush=True)
        rows.append(row)
        a.out.write_text(json.dumps(rows,indent=2)+"\n",encoding="utf8",newline="\n")
