"""Suma mínima de los cuatro pesos. Se parte de D >= 443523 ya comprobado.

El recorrido no usa el inverso modular de la implementación en JavaScript.
Cada descarte construye una diferencia con las cuatro coordenadas permitidas.
"""
import json
import numpy as np

LIMIT = 446979
FLOOR = 443523
GAP = LIMIT-FLOOR
TOP = 385
R = 3*TOP+2


def triples(q):
    """Pares p,A que sobreviven al corte de diferencia d=0, y cuenta inicial."""
    p = np.arange(3, GAP-9-q+1, dtype=np.int32)
    maxa = int((GAP-q-3)//3)
    a = np.arange(3, maxa+1, dtype=np.int32)
    upper = GAP+1-p[:,None]-q-3*a
    total = int(np.maximum(upper,0).sum(dtype=np.int64))
    alive = upper>0
    # d=0. Basta B>0 por simetría. Con B=0 los límites excluyen todo C no nulo.
    b = np.arange(1,256,dtype=np.int32)
    pb = p[:,None]*b
    c = (-pb+q//2)//q
    k = pb+q*c
    offset = b+c
    # t=0 descarta la fila entera.
    reject = ((abs(k)<=2)&(abs(offset)<=255)&(abs(c)<=255)).any(axis=1)
    alive[reject] = False
    # Para t no nulo, k y A*t tienen el mismo signo porque A >= 3.
    for mag in (1,2):
        i,j = np.nonzero((~reject[:,None]) & (abs(c)<=255) &
                          (abs(k)<=mag*maxa+2) & (abs(k)>=3*mag-2) &
                          (abs(offset+mag*np.sign(k))<=255))
        z = abs(k[i,j])
        first = (z-2+mag-1)//mag
        for step in range(5 if mag==1 else 3):
            val = first + step
            ok = (abs(mag*val-z)<=2)&(val>=3)&(val<=maxa)
            alive[i[ok],val[ok]-3] = False
    i,j = np.nonzero(alive)
    return p[i],a[j],total


def compatible(p,q):
    """Bits por t de las diferencias d=1, para todos los residuos relevantes."""
    b = np.arange(-255,256,dtype=np.int32)
    pb = p[:,None]*b
    # D + A*(t-1) - FLOOR está entre -3*385 y 1149. Incluir ±2.
    cmin = (FLOOR-R-pb+q-1)//q
    table = np.zeros((len(p),2*R+1),dtype=np.uint8)
    # La franja es más corta que 2*q. Solo caben dos valores consecutivos de C.
    for c in (cmin,cmin+1):
        res = pb+q*c-FLOOR
        i,j = np.nonzero((abs(res)<=R)&(abs(c)<=255))
        if i.size==0:
            continue
        offset = b[j]+c[i,j]-1
        mask = np.zeros(i.size,dtype=np.uint8)
        for t in range(-2,3):
            mask |= np.uint8(1<<(t+2))*(abs(t+offset)<=255)
        np.bitwise_or.at(table,(i,res[i,j]+R),mask)
    # Un mismo tipo de colisión alcanza las dos posiciones vecinas por cada lado.
    dilated = table.copy()
    for j in (1,2):
        dilated[:,j:] |= table[:,:-j]
        dilated[:,:-j] |= table[:,j:]
    return dilated


def search():
    count = survived = fixed = 0
    remaining = []
    for q in range(2298,3445):
        p,a,initial = triples(q)
        count += initial
        fixed += len(p)
        if not len(p):
            continue
        distinct,idx = np.unique(p,return_inverse=True)
        table = compatible(distinct,q)
        take = GAP+1-3*a-p-q
        survived += int(take.sum(dtype=np.int64))
        # A cada triple le corresponden los enteros D de FLOOR a su límite.
        idx = np.repeat(idx,take)
        aa = np.repeat(a,take)
        first = np.cumsum(take,dtype=np.int64)-take
        inc = np.arange(len(aa),dtype=np.int32)-np.repeat(first.astype(np.int32),take)
        ok = np.ones(inc.size,dtype=bool)
        for t in (1,0,-1,2,-2):
            j = np.flatnonzero(ok)
            pos = inc[j]+(t-1)*aa[j]+R
            if len(pos) and (pos.min()<2 or pos.max()>2*R-2):
                raise ValueError("Falta una franja de residuos.")
            ok[j] &= (table[idx[j],pos] & (1<<(t+2)))==0
        for k in np.flatnonzero(ok):
            u,i = int(aa[k]),int(distinct[idx[k]])
            remaining.append([u,u+i,u+q,FLOOR+int(inc[k])])
    return dict(candidates=count,triples=fixed,after=[survived,len(remaining)],remaining=remaining)


if __name__=="__main__":
    print(json.dumps(search()))
