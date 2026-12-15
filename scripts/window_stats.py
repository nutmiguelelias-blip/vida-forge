"""Estadística pareada. Una fila por escena, sin remuestreo de píxeles."""
from functools import lru_cache
import numpy as np
from scripts.window_input import CONTRACT

SEED=CONTRACT["bootstrap_seed"]
DRAWS=CONTRACT["bootstrap_draws"]


@lru_cache(maxsize=10)
def _weights(groups):
    if not groups:
        raise ValueError("No hay observaciones")
    rng=np.random.default_rng(SEED)
    w=np.zeros((DRAWS,len(groups)),float)
    for label in sorted(set(groups)):
        members=np.flatnonzero(np.array(groups)==label)
        choices=rng.choice(members,(DRAWS,len(members)),replace=True)
        np.add.at(w,(np.arange(DRAWS)[:,None],choices),1.)
    w/=len(groups)
    w.setflags(write=False)
    return w


def _summary(estimate,values,n):
    lo,hi=np.quantile(values,[.025,.975])
    return dict(n=n,mean=float(estimate),lo=float(lo),hi=float(hi))


def interval(delta,groups):
    """Percentiles sobre la media por escena de las diferencias pareadas."""
    x=np.asarray(delta,dtype=float)
    if x.shape!=(len(groups),) or not np.isfinite(x).all():
        raise ValueError("Se necesita una diferencia finita por escena")
    result=_summary(x.mean(),_weights(tuple(groups))@x,len(groups))
    result.update(less=int((x<0).sum()),same=int((x==0).sum()),more=int((x>0).sum()))
    return result


def paired(new,control,groups,relative=True):
    """La reducción relativa usa el cociente de medias, no el promedio de cocientes."""
    a,b=[np.asarray(x,dtype=float) for x in (new,control)]
    if a.shape!=b.shape or a.ndim!=1:
        raise ValueError("Se necesitan parejas completas")
    delta=interval(a-b,groups)
    out=dict(candidate=float(a.mean()),control=float(b.mean()),delta=delta)
    if relative:
        w=_weights(tuple(groups))
        numerator,denominator=w@a,w@b
        out["reduction_pct"]=None
        if (denominator>0).all():
            out["reduction_pct"]=_summary(100*(1-a.mean()/b.mean()),
                                         100*(1-numerator/denominator),len(groups))
    return out
