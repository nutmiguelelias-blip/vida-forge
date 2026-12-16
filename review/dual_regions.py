"""Certificado aritmético de la reducción del problema lineal a una caja finita.

Solo usa la biblioteca estándar. Se comprueban cotas en poliedros racionales,
sin redondear vértices y sin elegir candidatos mediante números flotantes.
"""
from fractions import Fraction
from itertools import combinations
from math import lcm
import json

# Cada fila significa alfa*A + beta*p + gamma*q + delta*w >= término.
BASE = [(1,0,0,0,3), (0,1,0,0,3), (0,-1,1,0,3), (0,0,-1,1,3),
        (0,0,1,0,387), (0,-1,0,1,387), (-1,0,0,-1,-443522)]
# Si no se cumple una desigualdad sobre enteros se resta una unidad.
YOK = (-2,255,1,-2,3)
XOK = (-2,-1,-255,256,3)
UPPER_HALF = (0,0,2,-1,0)


def negate(row):
    a,p,q,w,c = row
    return -a,-p,-q,-w,1-c


def vertex(rows):
    """Intersección de cuatro hiperplanos, si es única."""
    matrix = [list(map(Fraction,row)) for row in rows]
    for j in range(4):
        pivot = next((i for i in range(j,4) if matrix[i][j]),None)
        if pivot is None:
            return None
        matrix[j],matrix[pivot] = matrix[pivot],matrix[j]
        matrix[j] = [x/matrix[j][j] for x in matrix[j]]
        for i in range(4):
            if i != j and matrix[i][j]:
                matrix[i] = [x-matrix[i][j]*y for x,y in zip(matrix[i],matrix[j])]
    # Representación con un denominador común para verificar los márgenes.
    den = lcm(*(r[4].denominator for r in matrix))
    return tuple(int(r[4]*den) for r in matrix)+(den,)


def vertices(domain):
    # BASE acota todas las variables. Todo poliedro no vacío y acotado
    # tiene vértices, y cada función lineal alcanza sus extremos en ellos.
    found = set()
    for selected in combinations(domain,4):
        v = vertex(selected)
        if v and all(sum(x*y for x,y in zip(row[:4],v[:4])) >= row[4]*v[4]
                     for row in domain):
            found.add(v)
    return sorted(found)


def triples(stage):
    """Devolver la cuenta y los extremos en v para cada u,t."""
    count = 0
    ends = []
    for t in (-1,0,1):
        for u in range(-255,256,2):
            selected = []
            for v in range(-255,256,2):
                band = abs(u+v)<=256
                square = max(abs(u),abs(v))<=249
                if stage=="zero":
                    ok = band and t==0
                elif stage=="coarse":
                    ok = square and abs(u+v)<=248
                elif stage=="central":
                    ok = band
                elif stage=="row":
                    ok = band and t*(u+v)!=256
                elif stage=="corner":
                    ok = band and not (t*u==1 and t*v==255)
                elif stage=="split":
                    ok = square and abs(2*u+v)<=500
                else:
                    ok = abs(u+v-2*t)<=256
                    if t*(u+v)==-254:
                        # t=-1 y su reflejo central t=+1.
                        limit = {"shift":257,"near":3,"edge":1,"extend":1}[stage]
                        ok = -t*v>=limit
                    if stage=="extend" and t==0 and abs(u+v)==258 and abs(u) in (3,5,7):
                        ok=True
                if ok:
                    selected.append(v)
            if selected:
                count += len(selected)
                ends.extend((u,v,t) for v in {selected[0],selected[-1]})
    return count,ends


def certify():
    rows = []

    def add(domain, stage, expected):
        verts = vertices(domain)
        if not verts:
            raise RuntimeError("Etapa vacía "+stage)
        count, ends = triples(stage)
        if 3*count != expected:
            raise RuntimeError("Recuento incorrecto "+stage)
        # Para una terna fija ambas proyecciones son lineales en los pesos.
        # Para cada t,u y pesos fijos son afines en v. Basta verificar extremos.
        slack = None
        for a,p,q,w,den in verts:
            worst = max(max(abs(p*u+q*v+2*a*t),
                            abs((w-p)*u+(w-q)*v-2*(w+a)*t)) for u,v,t in ends)
            margin = Fraction(256*w-worst,den)
            if margin < 3:
                raise RuntimeError((stage, a,p,q,w,den,margin))
            if slack is None or margin < slack:
                slack = margin
        rows.append(dict(stage=stage,triples=count,vertices=len(verts),
                         minimum_margin=str(slack),span=3*count))
        # Las cotas antiguas de w van implícitas en la nueva cota más fuerte.
        return [r for r in domain if r[:4]!=(0,0,0,1)]+[(0,0,0,1,3*count)]

    def empty(domain):
        if vertices(domain):
            raise RuntimeError("La rama conserva un vértice.")

    current = add(BASE,"zero",147840)
    current = add(current,"coarse",420750)
    empty(add(current+[XOK,YOK],"central",443520))
    upper = add(current+[negate(XOK)],"row",442752)
    empty(add(upper,"corner",443514))
    lower = current+[negate(YOK)]
    empty(add(lower+[UPPER_HALF],"split",492192))
    rest = add(lower+[negate(UPPER_HALF)],"shift",442740)
    rest = add(rest,"near",443502)
    rest = add(rest,"edge",443508)
    empty(add(rest+[(0,0,1,0,3535)],"extend",443526))
    # Todo caso que no quedó excluido está en la caja de la criba final.
    last = rest+[(0,0,-1,0,-3534)]
    vv = vertices(last)
    if not vv or not all(3*d<=a<=14*d and 387*d<=q<=3534*d and
                         3*d<=p<=q-3*d and 443508*d<=w<=443522*d-a
                         for a,p,q,w,d in vv):
        raise RuntimeError("Caja final incorrecta.")
    return rows



def certify_range():
    """Proyección de las tres primeras entradas, con la cuarta igual a cero.

    Incorpora la cota del mayor peso ya obtenida. Descartar un máximo menor
    y minimizar la suma son dos fases distintas.
    """
    domain = BASE[:-1] + [(1,0,0,1,443523),(-4,-1,-1,-1,-446979)]
    stages = []
    for step in (1,2):
        turns = [(u,t) for t in (-1,0,1) for u in range(-255,256,2)
                 if (abs(u)<=247 if step==1 else t*u!=-255)]
        verts = vertices(domain)
        margin = min(Fraction(256*q-max(abs(p*u+2*a*t),abs((q-p)*u-2*(a+q)*t)),den)
                     for a,p,q,w,den in verts for u,t in turns)
        if margin < 3:
            raise RuntimeError("Margen insuficiente.")
        stages.append(dict(turns=len(turns),vertices=len(verts),
                           minimum_margin=str(margin),span=3*len(turns)))
        domain.append((0,0,1,0,3*len(turns)))
    vv = vertices(domain)
    if not vv or not all(3*d<=a<=385*d and 2298*d<=q<=3444*d and
                         3*d<=p and p+q<=3447*d and 443523*d<=a+w
                         and 4*a+p+q+w<=446979*d and
                         255*(p+q)+2*a+2*d<2*w for a,p,q,w,d in vv):
        raise RuntimeError("Condiciones finales del rango incorrectas.")
    return stages


if __name__=="__main__":
    print(json.dumps(dict(maximum=certify(),range=certify_range()),indent=2))
