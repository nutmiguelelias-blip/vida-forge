"""G30. Controles sobre la información disponible antes de guiar o preguntar."""
import numpy as np

from .window_policy import SENSOR, edge_energy, guidance_map, named_seed

EXTRA=("rounded","brightness","edge_rank")


def quantized(y):
    SENSOR.interval(y)
    return 4*np.clip(np.rint(np.asarray(y)/4.),0,255).astype(np.int64)


def _rank_map(field,size=16):
    h,w=field.shape
    if h!=w or h%size:
        raise ValueError("Malla incompatible")
    aggregate=field.reshape(size,h//size,size,w//size).mean((1,3))
    levels=np.sort(aggregate.ravel())
    left=np.searchsorted(levels,aggregate,"left")
    right=np.searchsorted(levels,aggregate,"right")
    rank=(left+right)*.5/len(levels)
    return (.1+.3*(1-rank)).astype(np.float32)


def extra_rates(y):
    q=quantized(y)
    # El primer mapa se puede obtener solo con los promedios ya redondeados.
    r=guidance_map(q)
    g=_rank_map(-((y/4.-127.5)**2).mean(axis=-1))
    v=_rank_map(edge_energy(y))
    return np.stack((r,g,v)).reshape(3,256,1)


def rounded_mask(y,opaque,k):
    scores=SENSOR.log_volume(quantized(y))
    if type(k) is not int or not 1<=k<=scores.size:
        raise ValueError("Presupuesto inválido")
    tie=np.random.default_rng(named_seed("tie",opaque)).random(scores.size)
    arr=np.zeros(scores.size,dtype=bool)
    arr[np.lexsort((tie,-scores.ravel()))[:k]]=True
    return arr.reshape(scores.shape)
