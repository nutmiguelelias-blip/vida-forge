"""Paquetes de 16 decisiones. Una sola perturbación del entero por paquete."""
from functools import lru_cache

import numpy as np

from .window_policy import pack, unpack

SUFFIXES = (0, 32, 3, 12, 20, 24, 37, 42, 50, 25, 1, 2, 15, 60, 23, 33, 59, 22, 6, 63, 31)
SIZE = 21_845


@lru_cache(maxsize=1)
def catalog():
    """La posición de cada máscara en esta tabla es su código antes de protegerlo."""
    values = []
    for h in range(1024):
        values.extend(64*h+s for s in SUFFIXES)
    # Misma numeración que Vida.Mask16.palabra.
    values.extend(64*h+47 for h in range(341))
    masks = np.asarray(values, dtype=np.int64)
    lookup = np.full(65536, -1, np.int64)
    lookup[masks] = np.arange(SIZE)
    if np.count_nonzero(lookup >= 0) != SIZE:
        raise ArithmeticError("Catálogo repetido")
    masks.setflags(write=False)
    lookup.setflags(write=False)
    return masks, lookup


def choose_mask(requested, benefit):
    """Si se debe omitir una actuación, minimizar su beneficio mínimo perdido."""
    requested, benefit = np.asarray(requested), np.asarray(benefit)
    if (requested.dtype.kind not in "iu" or requested.ndim != 1
            or np.any(requested < 0) or np.any(requested > 65535)
            or benefit.shape != (len(requested), 16) or benefit.dtype.kind not in "iu"
            or np.any(benefit < 0) or np.any(benefit > 12*255**2)):
        raise ValueError("Máscaras o beneficios inválidos")
    masks, lookup = catalog()
    requested = requested.astype(np.int64)
    ids = lookup[requested].copy()
    missing = ids < 0
    cost = np.full(len(ids), 12*255**2 + 1, np.int64)
    # Recorremos los 16 bits. Los seis bajos bastan para cubrir todas las máscaras.
    # Un borrado alto también es válido si pierde menos y figura en el catálogo.
    for j in range(16):
        bit = 1 << j
        option = lookup[requested ^ bit]
        better = missing & ((requested & bit) != 0) & (option >= 0) & (benefit[:, j] < cost)
        ids[better] = option[better]
        cost[better] = benefit[better, j]
    if np.any(ids < 0) or np.any((masks[ids] & requested) != masks[ids]):
        raise ArithmeticError("El catálogo activó una decisión no solicitada")
    return ids


def grouped_indices(n):
    """El bit bajo es j=0. La rotación pública reparte el coste de las omisiones."""
    if n <= 0 or n % 16:
        raise ValueError("Se requieren grupos completos de 16")
    row = np.arange(n//16)[:, None]
    return 16*row + (np.arange(16) + row) % 16


def encode_packet(active, benefit, noise):
    active, benefit, noise = map(np.asarray, (active, benefit, noise))
    if (active.dtype != bool or active.shape != benefit.shape or noise.shape != (active.size//16,)
            or noise.dtype.kind not in "iu" or np.any(noise < -1) or np.any(noise > 1)):
        raise ValueError("La señal o el error del paquete son inválidos")
    pos = grouped_indices(active.size)
    requested = np.sum(active.ravel()[pos] << np.arange(16, dtype=np.int64), axis=1)
    ids = choose_mask(requested, benefit.ravel()[pos])
    return pack(3*ids + 1 + noise.astype(np.int64), 16)


def decode_packet(data, shape):
    n = int(np.prod(shape))
    pos = grouped_indices(n)
    ids = unpack(data, (n//16,), 16)//3
    if np.any(ids >= SIZE):
        raise ValueError("Símbolo de 16 bits fuera del catálogo")
    mask = catalog()[0][ids]
    actual = np.empty(n, dtype=bool)
    actual[pos] = ((mask[:, None] >> np.arange(16)) & 1) != 0
    return actual.reshape(shape)
