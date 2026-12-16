"""Oráculos pequeños para el suplemento. Se recorren todos los enteros admisibles."""
from itertools import product
from fractions import Fraction
import json
import numpy as np
from vida_forge.safe_band import inside_band
from vida_forge.windows import WindowSensor
from cotas import extreme_pair, min_ratio


def check(v,m):
    if not v:raise ValueError(m)


def terminal(m):
    p=np.array(list(product(range(m+1),repeat=4)),dtype=np.int32)
    cases=0
    compared=0
    altered=0
    fixed=0
    unresolved=0
    competing=0
    sensor=WindowSensor(m,1,1)
    for y in range(-1,4*m+2):
        x=p[np.abs(p.sum(-1)-y)<=1]
        costs=((p[:,None,:]-x[None,:,:])**2).sum(-1,dtype=np.int32)
        ys=np.full(len(p),y)
        choice=inside_band(p,ys,sensor=sensor)
        z=choice.prudent.values
        again=inside_band(z,ys,sensor=sensor).prudent.values
        altered+=int((z!=again).any(-1).sum())
        effective=np.ravel_multi_index(z.T.astype(int),(m+1,)*4)
        unresolved+=int((~choice.feasible).sum())
        for i in range(0,len(p),16):
            ids=effective[i:i+16]
            each=costs[ids]
            weak=(costs[None,:,:]<=each[:,None,:]).all(-1)
            check(weak[np.arange(len(ids)),ids].all(),"Falta la identidad")
            competing+=int(weak.sum()-len(ids))
            cases+=len(ids)
            compared+=len(ids)*len(p)*len(x)
        fixed+=int((z==p).all(-1).sum())
    return dict(maximum=m,cases=cases,triples=compared,unchanged=fixed,abstained=unresolved,
                changed_second_pass=altered,other_noninferior=competing)


def paired(m):
    # Confrontar el coste de los vértices con los puntos interiores, sin ordenar pesos.
    rng=np.random.default_rng(74390+m)
    sensor=WindowSensor(m,1,1)
    pts=np.array(list(product(range(m+1),repeat=4)),dtype=np.int64)
    samples=0
    tested=0
    for y in range(-1,4*m+2):
        x=pts[np.abs(pts.sum(-1)-y)<=1]
        pair=rng.integers(0,m+1,(2,48,4),dtype=np.int64)
        a=rng.integers(0,m+1,(2,48,4),dtype=np.int64)
        ys=np.full(48,y)
        c1=((pair[:,:,None]-x)**2).sum((0,3))
        c2=((a[:,:,None]-x)**2).sum((0,3))
        for n,d in [(0,1),(1,100),(955,10000),(1,2),(1,1),(11,17)]:
            k=extreme_pair(pair,a,ys,n,d,m)
            real=(d-n)*c1-d*c2
            points=(d-n)*((pair-k.witness)**2).sum((0,2))-d*((a-k.witness)**2).sum((0,2))
            check(np.array_equal(points,real.min(1)), "Cota de vértice incorrecta")
            check(k.residual(n,d)==int(real.min(1).sum()), "Saldo distinto por escena")
            samples+=len(ys)
            tested+=len(ys)*len(x)
    return dict(inputs=samples,tests=tested)


def shared():
    # Dos grupos pequeños. Recorrer su producto cartesiano completo certifica el cociente.
    rng=np.random.default_rng(152091)
    good=0
    tested=0
    for t in range(150):
        m=(t%3)+1
        s=WindowSensor(m,1,1)
        cube=np.array(list(product(range(m+1),repeat=4)),dtype=np.int64)
        p=rng.integers(0,m+1,size=(2,2,4))
        if np.array_equal(p[0],p[1]):continue
        y=rng.integers(-1,4*m+2,size=2)
        z=inside_band(p,np.tile(y,(2,1)),sensor=s).prudent.values
        def test(n,d):
            q=extreme_pair(p,z,y,n,d,m)
            return q.reference_sse,q.candidate_sse,"ejemplo"
        r=min_ratio(test)
        choices=[cube[abs(cube.sum(1)-k)<=1] for k in y]
        x=np.stack(np.meshgrid(*[np.arange(len(v)) for v in choices],indexing="ij"),-1).reshape(-1,2)
        v=np.stack([choices[i][x[:,i]] for i in range(2)],axis=1)
        ref=((v[:,None]-p)**2).sum((1,2,3))
        opt=((v[:,None]-z)**2).sum((1,2,3))
        b=min(Fraction(int(a-c),int(a)) for a,c in zip(ref,opt))
        last=r["trace"][-1]
        check(r["exact"] and b==Fraction(last["numerator"],last["denominator"]),"Cociente incorrecto")
        good+=1
        tested+=len(v)
    return dict(tests=good,possibilities=tested)


def large():
    # Con los topes de la aplicación los cálculos intermedios también caben en int64.
    rng=np.random.default_rng(19370)
    a=rng.integers(0,256,size=(2,1023,4),dtype=np.int64)
    b=255-a
    y=np.arange(-1,1022)
    nmax=3_700_000_000_000
    for n in (0,1,nmax//2,nmax-2,nmax):
        support=extreme_pair(a,b,y,n,nmax)
        truth=support.witness.astype(np.int64)
        actual=((nmax-n)*int(((a-truth)**2).sum())-nmax*int(((b-truth)**2).sum()))
        check(support.residual(n,nmax)==actual,"Error al sumar enteros")
    return 5*len(y)


def report():
    return dict(terminal=[terminal(i) for i in range(1,5)],
                paired=[paired(i) for i in range(1,6)],ratios=shared(),byte_scale=large())


if __name__=="__main__":print(json.dumps(report(),indent=2))
