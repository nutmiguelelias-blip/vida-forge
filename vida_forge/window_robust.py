"""Daño certificado y política minimax para sumas enteras de cuatro intensidades."""
from __future__ import annotations
import numpy as np

from .windows import blocks, image
from .window_policy import named_seed, SENSOR


def _range(y, sensor):
    sensor.interval(y)
    y=np.asarray(y,dtype=np.int64)
    return np.maximum(y-sensor.sum_error,0),np.minimum(y+sensor.sum_error,4*sensor.maximum)


def _ints(candidate,y,sensor):
    p=np.asarray(candidate)
    if (p.shape!=np.shape(y)+(4,) or p.dtype.kind not in "iu"
            or np.any(p<0) or np.any(p>sensor.maximum)):
        raise ValueError("Se requiere una cuádrupla válida por lectura")
    return p.astype(np.int64)


def _fill(s,maximum):
    """Partición extrema para una suma fija, en orden no creciente."""
    return np.clip(s[...,None]-maximum*np.arange(4),0,maximum)


def worst_pair_twice(a,b,y,*,sensor=SENSOR):
    """Máx. SSE(a,x)+SSE(b,x) sobre UN MISMO original por canal compatible.

    Para cada suma se concentran los valores más altos de x en las coordenadas
    en que a+b es más pequeño. Solo hacen falta los extremos de cada tramo.
    Se devuelve el doble de la media de pérdidas y se trabaja en enteros.
    """
    a,b=_ints(a,y,sensor),_ints(b,y,sensor)
    low,high=_range(y,sensor)
    ordered=np.sort(a+b,axis=-1)
    constant=(a*a+b*b).sum(axis=-1)
    def error(s):
        x=_fill(s,sensor.maximum)
        return constant+2*(x*(x-ordered)).sum(axis=-1)
    result=np.maximum(error(low),error(high))
    for k in (1,2,3):
        middle=k*sensor.maximum
        take=(low<middle)&(middle<high)
        if np.any(take):
            result=np.maximum(result,error(np.clip(middle,low,high)))
    return result


def max_damage(before,after,y,*,sensor=SENSOR):
    """Máx. SSE(after,x) − SSE(before,x). Un máximo ≤0 certifica la corrección."""
    p,q=_ints(before,y,sensor),_ints(after,y,sensor)
    low,high=_range(y,sensor)
    weights=np.sort(p-q,axis=-1)[...,::-1]
    # La diferencia de dos pérdidas cuadráticas es una función afín de la verdad.
    # Se llena primero donde el coeficiente es positivo y se respeta la banda.
    best=np.clip((weights>0).sum(-1)*sensor.maximum,low,high)
    return ((q*q-p*p)+2*weights*_fill(best,sensor.maximum)).sum(-1)


def certify(before,after,y):
    """Devuelve solo cambios sin daño global para cada canal del bloque.

    El resultado puede ser incompatible con la suma si se conserva la propuesta.
    No protege individualmente cada píxel de una cuádrupla aceptada.
    """
    p,q=blocks(before),blocks(after)
    bound=max_damage(p,q,y)
    accepted=bound<=0
    return image(np.where(accepted[...,None],q,p)),accepted,bound


def risk_map(predictions,y):
    """Cota exacta del error medio de dos propuestas, 12 muestras por posición."""
    if len(predictions)!=2:
        raise ValueError("Se requieren dos propuestas por posición")
    p,q=(blocks(z) for z in predictions)
    return worst_pair_twice(p,q,y).sum(axis=-1)/24


def minimax(scores,name,k):
    """Una respuesta cuesta lo mismo en cada posición y elimina todo su error."""
    scores=np.asarray(scores)
    if (scores.ndim!=2 or scores.dtype.kind not in 'fiu' or not np.isfinite(scores).all() or np.any(scores<0)
            or type(k) is not int or not 1<=k<=scores.size):
        raise ValueError("Mapa de riesgo o presupuesto no válido")
    tie=np.random.default_rng(named_seed("tie",name)).random(scores.size)
    # Nunca negamos el mapa. Los enteros sin signo desbordarían al invertir el orden.
    index=np.lexsort((-tie,scores.ravel()))[-k:]
    mask=np.zeros(scores.size,dtype=bool)
    mask[index]=True
    return mask.reshape(scores.shape)
