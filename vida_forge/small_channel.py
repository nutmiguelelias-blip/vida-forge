"""Canal de 9 bits con ruido acotado para grupos de cuatro píxeles RGB.

El emisor conoce el original sin ruido. El receptor solo usa la suma observada
y un índice. Una palabra identifica una forma y no identifica la escena.
"""
from itertools import product
import numpy as np

from .window_policy import constrain, pack, unpack
from .windows import blocks, image

# Filas de detalle ortogonales. Orden espacial de lectura TL, TR, BL, BR.
BASIS = np.array(((1, -1, 1, -1), (1, 1, -1, -1), (1, -1, -1, 1)), np.int64)
SCALES = (2, 5, 11, 23, 47, 95)
AXIAL = (*range(1, 17), 18, 20, 23, 26, 29, 33, 39, 47, 57, 72, 95, 128)
COUNT = 169


def words(kind="multi"):
    """Dos alfabetos públicos del mismo tamaño. El cero es el primer índice."""
    if kind not in ("multi", "axis"):
        raise ValueError("Diccionario desconocido")
    signs = [d for d in product((-1, 0, 1), repeat=3) if any(d)]
    axes = [d for d in signs if sum(map(abs, d)) == 1]
    coeffs = [np.zeros(3, np.int64)]
    if kind == "multi":
        coeffs += [a * np.array(d) for a in SCALES for d in signs]
    coeffs += [a * np.array(d) for a in ((1, 128) if kind == "multi" else AXIAL)
               for d in axes]
    return np.array(coeffs) @ BASIS


def indices(original, kind):
    """Elige por SSE antes de recortar. La media por color se cancela porque ∑r=0."""
    x = blocks(original)
    if x.dtype != np.uint8 or not x.size:
        raise ValueError("Se esperaba una imagen RGB8 de lados positivos y pares")
    table = words(kind)
    energy = 3 * (table**2).sum(-1)
    # No se materializa una copia completa de la imagen por palabra.
    rgb_sum = x.sum(axis=-2, dtype=np.int64).reshape(-1, 4)
    pieces = []
    for start in range(0, len(rgb_sum), 1024):
        gain = 2 * (rgb_sum[start:start+1024] @ table.T) - energy
        pieces.append(np.argmax(gain, axis=-1))
    return np.concatenate(pieces).reshape(x.shape[:2])


def received_indices(labels, noise):
    """Emula el campo perturbado. Para los índices 0…168 caben todas las lecturas."""
    labels, noise = np.asarray(labels), np.asarray(noise)
    if (labels.dtype.kind not in "iu" or noise.dtype.kind not in "iu"
            or labels.shape != noise.shape or labels.ndim != 2 or not labels.size
            or np.any(labels < 0) or np.any(labels >= COUNT)
            or np.any(noise < -1) or np.any(noise > 1)):
        raise ValueError("Índices o errores de canal inválidos")
    return 3 * labels.astype(np.int64) + 1 + noise.astype(np.int64)


def packet(labels, noise):
    return pack(received_indices(labels, noise), 9)


def unpack_indices(data, shape):
    if len(shape) != 2 or min(shape) <= 0:
        raise ValueError("Malla inválida")
    idx = unpack(data, shape, 9) // 3
    if np.any(idx >= COUNT):
        raise ValueError("Palabra no asignada")
    return idx


def repeated(y):
    """Control G28. Se conserva su redondeo y orden de operaciones."""
    y = np.asarray(y)
    if (y.ndim != 3 or y.shape[-1] != 3 or not y.size or y.dtype.kind not in "iu"
            or np.any(y < -1) or np.any(y > 1021)):
        raise ValueError("Las lecturas requieren tres sumas enteras en [-1,1021]")
    gray = np.clip(y / 1020, 0., 1.).astype(np.float32)
    return np.rint(gray * 255).astype(np.uint8).repeat(2, 0).repeat(2, 1)


def _render(y, residual, prior=None):
    """Reconstruye la intensidad a partir de la palabra y conserva las diferencias de color."""
    base = repeated(y)
    if residual.shape != (*y.shape[:2], 4):
        raise ValueError("Falta una palabra por bloque")
    if prior is None:
        start = blocks(base).astype(np.int64)
    else:
        if prior.dtype != np.uint8 or prior.shape != base.shape:
            raise ValueError("La propuesta de color debe ser RGB8 del mismo tamaño")
        p = blocks(prior).astype(np.float64)
        if np.any(np.abs(p.sum(-1) - y) > 1):
            raise ValueError("La propuesta de color debe estar proyectada")
        neutral = p.mean(axis=-2, keepdims=True)
        start = p - (neutral - neutral.mean(axis=-1, keepdims=True))
    proposal = image(np.clip(start + residual[..., None, :], 0, 255))
    return constrain(proposal, np.asarray(y, dtype=np.int64))


def decode(y, data, kind="multi", prior=None):
    """No recibe el original, la etiqueta previa al ruido ni otras lecturas."""
    y = np.asarray(y)
    idx = unpack_indices(data, y.shape[:2])
    return _render(y, words(kind)[idx], prior)


def worst_increase(original, labels, kind):
    """Máximo incremento de SSE RGB por posición, con el receptor de media repetida.

    Cada color se decodifica por separado para una palabra fija. Por ello se
    suman tres máximos de tres elementos, equivalentes a probar 27 triples.
    """
    x = blocks(original)
    labels = np.asarray(labels)
    if (x.dtype != np.uint8 or not x.size or labels.shape != x.shape[:2]
            or labels.dtype.kind not in "iu" or np.any(labels < 0)
            or np.any(labels >= COUNT)):
        raise ValueError("Original o índices inválidos")
    x = x.astype(np.int64)
    m = x.sum(-1)
    residual = words(kind)[labels]
    deltas = []
    for error in (-1, 0, 1):
        sums = m + error
        a = blocks(constrain(repeated(sums), sums)).astype(np.int64)
        b = blocks(_render(sums, residual)).astype(np.int64)
        deltas.append(((b - x)**2 - (a - x)**2).sum(axis=-1))
    return np.maximum.reduce(deltas).sum(axis=-1)


def choose(original, kind="multi", guarded=True):
    """El filtro solo puede reemplazar una palabra arriesgada por el código cero."""
    labels = indices(original, kind)
    if not guarded:
        return labels
    risk = worst_increase(original, labels, kind)
    return np.where(risk > 0, 0, labels)


def encode(original, noise, kind="multi", guarded=True):
    """Un mensaje por bloque sin depender de los errores del primer canal."""
    return packet(choose(original, kind, guarded), noise)
