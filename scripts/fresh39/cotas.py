"""Cotas de una reducción relativa a partir de una suma con tres valores posibles.

Se exige una sola verdad no observada para ambas propuestas generadas en una foto.
Toda comparación se hace con enteros. Las hipótesis no contienen frecuencias empíricas.
"""
from fractions import Fraction
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Support:
    reference_sse: int
    candidate_sse: int
    witness: np.ndarray

    def residual(self, numerator, denominator):
        # La cuenta agregada puede requerir más de 64 bits.
        return ((denominator - numerator)*int(self.reference_sse)
                - denominator*int(self.candidate_sse))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def kind(a, low, high):
    v=np.asarray(a)
    require(v.dtype.kind in "iu" and v.size and
            int(v.min())>=low and int(v.max())<=high, "Datos enteros fuera de escala")
    return v.astype(np.int64, copy=False)


def extreme_pair(reference, candidate, reading, numerator, denominator, maximum=255):
    """Minimiza (d-n) SSE_ref - d SSE_cand sobre verdades compatibles.

    Forma de la propuesta (dos realizaciones, ..., cuatro intensidades).
    n/d es una fracción entre cero y uno, no un porcentaje. Cada posición del
    eje de realizaciones comparte una misma verdad oculta. El testigo devuelto
    satisface la lectura, sin afirmar que fuera una escena físicamente probable.
    """
    require(type(maximum) is int and 1<=maximum<=255, "Escala incompatible")
    require(type(numerator) is int and type(denominator) is int and
            0<=numerator<=denominator<=3_700_000_000_000 and denominator>0,
            "Cociente fuera del dominio aritmético")
    a=kind(reference,0,maximum)
    b=kind(candidate,0,maximum)
    y=kind(reading,-1,4*maximum+1)
    require(a.shape==b.shape==(2,)+y.shape+(4,), "Dos realizaciones por lectura")
    require(y.size<=50_000_000, "Dividir el trabajo en escenas")
    # La parte cuadrática del residuo es -2*n*||x||². En la sección de suma fija
    # hay un mínimo en un vértice. El orden del término lineal decide la permutación.
    prices=2*(denominator*b.sum(0)-(denominator-numerator)*a.sum(0))
    idx=np.argsort(prices,axis=-1,kind="stable")
    prices=np.take_along_axis(prices,idx,axis=-1)
    steps=maximum*np.arange(4)
    best=None
    for offset in (-1,0,1):
        s=np.clip(y+offset,0,4*maximum)
        vertex=np.clip(s[...,None]-steps,0,maximum)
        score=(vertex*(prices-2*numerator*vertex)).sum(-1)
        if best is None:
            best=score
            sorted_x=vertex
        else:
            take=score<best
            best=np.where(take,score,best)
            sorted_x=np.where(take[...,None],vertex,sorted_x)
    x=np.empty_like(sorted_x)
    np.put_along_axis(x,idx,sorted_x,axis=-1)
    require(np.all(np.abs(x.sum(-1)-y)<=1), "Testigo fuera de la banda")
    da=((a-x)**2).sum(axis=(0,-1))
    db=((b-x)**2).sum(axis=(0,-1))
    # Comprobación independiente para cada grupo, antes de sumar cantidades grandes.
    const=(denominator-numerator)*(a*a).sum(axis=(0,-1))-denominator*(b*b).sum(axis=(0,-1))
    require(np.array_equal(const+best,(denominator-numerator)*da-denominator*db),
            "No se reprodujo el saldo enteramente")
    return Support(int(da.sum()),int(db.sum()),x.astype(np.uint8))


def min_ratio(evaluate, limit=64):
    """Óptimo por cocientes sucesivos. evaluate(n,d) devuelve los dos SSE y una huella.

    La función que llama debe justificar B(x)>0 sobre todo el conjunto y que sus
    sumas de cuadrados permiten la aritmética de extreme_pair. Si el testigo de
    cero es adverso no se aplica la prueba de vértices a razones negativas.
    """
    num,den=0,1
    trace=[]
    for _ in range(limit):
        base,cand,footprint=evaluate(num,den)
        base,cand=int(base),int(cand)
        require(base>0 and cand>=0, "Denominador nulo o pérdida negativa")
        gap=(den-num)*base-den*cand
        trial=dict(numerator=num,denominator=den,reference=base,candidate=cand,
                   signed_residual=str(gap),witness=footprint)
        trace.append(trial)
        if gap==0:
            return dict(exact=True,pct=100*num/den,trace=trace)
        if num==0 and gap<0:
            return dict(exact=False,adverse_pct=100*(base-cand)/base,trace=trace)
        require(num==0 or gap<0,"El cociente de un testigo no puede ser una cota inferior estricta")
        q=Fraction(base-cand,base)
        require(q>=0 and q<=1,"Fuera del dominio del método")
        num,den=q.numerator,q.denominator
    return dict(exact=False,upper_pct=100*num/den,trace=trace)
