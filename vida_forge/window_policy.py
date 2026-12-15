"""Políticas de corrección. No reciben imágenes originales ni el canal auxiliar completo."""
from hashlib import sha256
import numpy as np

from .windows import WindowSensor, blocks, image

SENSOR = WindowSensor(255,1,1)
POLICIES = ("random", "spread", "volume", "edge", "edge_volume", "disagreement")


def _sum_limits(y):
    SENSOR.interval(y)
    y = np.asarray(y, np.int64)
    return np.maximum(0, y-1), np.minimum(1020, y+1)


def sample_limits(y):
    """Cada píxel original pertenece a este intervalo, aunque los demás sean desconocidos."""
    low,high = _sum_limits(y)
    return np.maximum(low-765,0)[...,None], np.minimum(high,255)[...,None]


def constrain(candidate, y, *, integer=True):
    """Proyección por bloques sobre la caja y la banda de sumas compatibles.

    En coma flotante la proyección euclídea reduce o mantiene la distancia
    a cualquier verdad compatible. El redondeo entero se evalúa por separado.
    """
    x = blocks(candidate).astype(np.float64)
    if (x.shape[:-1] != y.shape or not np.isfinite(x).all()
            or np.any(x < 0) or np.any(x > 255)):
        raise ValueError("La entrada debe ser una imagen RGB en [0,255] compatible")
    low, high = _sum_limits(y)
    target = np.clip(x.sum(-1), low, high)
    p = x.copy()
    # Cuando se satura una coordenada el resto reparte la diferencia pendiente.
    for _ in range(4):
        residual = (target-p.sum(-1))[...,None]
        available = np.where(residual > 0, p < 255, p > 0)
        shift = residual / np.maximum(1, available.sum(-1, keepdims=True))
        p = np.clip(p + available*shift, 0, 255)
    if np.max(np.abs(p.sum(-1)-target)) > 1e-7:
        raise ArithmeticError("Proyección sin convergencia")
    if not integer:
        return image(p)
    # Redondeo con suma entera prefijada. El orden de los píxeles rompe empates.
    floor = np.floor(p).astype(np.int64)
    rest = np.rint(target).astype(np.int64)-floor.sum(-1)
    order = np.argsort(-(p-floor),axis=-1,kind="stable")
    ranks = np.argsort(order,axis=-1,kind="stable")
    cells = floor + (ranks < rest[...,None])
    if (np.any(cells < 0) or np.any(cells > 255) or
            np.any(np.abs(cells.sum(-1)-y)>1)):
        raise ArithmeticError("El resultado incumple la medida")
    return image(cells.astype(np.uint8))


def fixed_clip(candidate, y):
    """Control conservador. Puede dejar sumas incompatibles entre sí."""
    x=blocks(candidate)
    low,high=sample_limits(y)
    return image(np.clip(x,low,high).astype(np.uint8))


def named_seed(label, opaque):
    return int.from_bytes(sha256((label+"/"+opaque).encode()).digest()[:8],"big")


def edge_energy(y):
    """Energía media de las diferencias con los cuatro vecinos. Sin clave oculta."""
    rgb = y.astype(np.float64)/4
    a = np.pad(rgb, ((1,1),(1,1),(0,0)), mode="edge")
    neighbors = (a[1:-1,:-2],a[1:-1,2:],a[:-2,1:-1],a[2:,1:-1])
    return sum(((rgb-v)**2).mean(axis=-1) for v in neighbors)*.25


def priorities(y, opaque, predictions):
    """Un mapa por criterio. Desacuerdo usa dos candidatos del mismo generador."""
    if len(predictions)!=2:
        raise ValueError("El ensayo compara parejas")
    h,w = y.shape[:2]
    a,b = (blocks(x).astype(float) for x in predictions)
    if a.shape!=b.shape or a.shape[:-1]!=y.shape:
        raise ValueError("Candidatos incompatibles")
    volume = SENSOR.log_volume(y)
    variation = edge_energy(y)
    relative = volume / (3*np.log2(SENSOR.peak[1]))
    rng = np.random.default_rng(named_seed("random",opaque))
    scores = dict(random=rng.random((h,w)), volume=volume, edge=variation,
                  edge_volume=variation*relative,
                  disagreement=np.mean((a-b)**2,axis=(-2,-1)))
    return scores


def select(y, opaque, predictions, k):
    n = y.shape[0]*y.shape[1]
    if type(k) is not int or not 1 <= k <= n:
        raise ValueError("Presupuesto de bloques inválido")
    scores = priorities(y, opaque, predictions)
    # Desempate idéntico en todos los criterios dirigidos.
    tie = np.random.default_rng(named_seed("tie",opaque)).random(n)
    masks = {}
    for name in POLICIES:
        if name=="spread":
            start=named_seed("spread",opaque)%n
            ids=(np.arange(k)*n//k+start)%n
        else:
            ids=np.lexsort((tie,-scores[name].ravel()))[:k]
        mask=np.zeros(n,bool)
        mask[ids]=True
        masks[name]=mask.reshape(y.shape[:2])
    return masks


def guidance_map(received, size=16, kind="volume", seed=0):
    """Ganancia de conservación en la malla latente, con media constante de 0,25."""
    h,w = received.shape[:2]
    if h%size or w%size or h!=w:
        raise ValueError("Malla irregular")
    if kind=="uniform":
        return np.full((size,size),.25,np.float32)
    if kind not in ("volume","shuffle"):
        raise ValueError("Guía desconocida")
    scores=SENSOR.log_volume(received).reshape(size,h//size,size,w//size).mean((1,3)).ravel()
    # Rangos medios en empates. El máximo global W nunca se usa como mapa.
    sorted_values=np.sort(scores)
    left=np.searchsorted(sorted_values,scores)
    right=np.searchsorted(sorted_values,scores,side="right")
    ranks=(left+right)*.5 / len(scores)
    gain=.1+.3*(1.-ranks)
    if kind=="shuffle":
        gain=np.random.default_rng(seed).permutation(gain)
    return gain.reshape(size,size).astype(np.float32)


def pack(values, width):
    """Enteros de ancho fijo, bits altos primero. Se cobra el relleno al último byte."""
    x = np.asarray(values).ravel()
    if (x.dtype.kind not in "biu" or not 1<=width<=32 or
            np.any(x<0) or np.any(x>=1<<width)):
        raise ValueError("Una lectura no cabe en el campo")
    bits = (x.astype(np.uint64)[:,None] >> np.arange(width-1,-1,-1,dtype=np.uint64))&1
    return np.packbits(bits.astype(np.uint8)).tobytes()


def unpack(data, shape, width):
    n = int(np.prod(shape))
    if (not 1<=width<=32 or n<0 or len(data)!=(n*width+7)//8):
        raise ValueError("Longitud de lectura incorrecta")
    bits = np.unpackbits(np.frombuffer(data,np.uint8))
    if bits[n*width:].any():
        raise ValueError("Relleno no canónico")
    values=bits[:n*width].reshape(n,width) @ (1<<np.arange(width-1,-1,-1,dtype=np.int64))
    return values.reshape(shape)


def apply_reply(candidate, received, mask, reply):
    """El decodificador solo ve las respuestas solicitadas y la imagen ya corregida."""
    if mask.dtype!=bool or mask.shape!=received.shape[:2]:
        raise ValueError("Máscara inesperada")
    count=int(mask.sum())
    auxiliary=unpack(reply,(count,3),SENSOR.bits[1])-1
    cells=blocks(candidate).copy()
    cells[mask]=SENSOR.recover(received[mask],auxiliary)
    return image(cells)
