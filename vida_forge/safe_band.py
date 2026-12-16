"""R38. Encontrar la mejor protección posible que sí respeta la suma.

El criterio es el máximo aumento de pérdida cuadrática de una cuádrupla,
respecto a la propuesta inicial, entre todas las verdades compatibles.
"""
from dataclasses import dataclass
import numpy as np

from .safe_rounding import Decision, round_safe
from .window_policy import SENSOR
from .windows import blocks, image


@dataclass(frozen=True)
class BandChoice:
    # Nunca se debe presentar la versión obligatoria como si siempre fuera segura.
    forced: Decision
    prudent: Decision
    feasible: np.ndarray


def inside_band(before, reading, *, sensor=SENSOR):
    """Mejor cota entre las salidas compatibles y opción segura con abstención.

    Las cuatro muestras de un mismo canal son enteras. Se permite un error
    entero de una unidad, sin recorte del valor leído. feasible refiere a un
    cambio de pérdida <= 0 y a una salida compatible, simultáneamente.
    """
    if sensor.sum_error != 1:
        raise ValueError("Esta fórmula requiere un radio de error entero de uno")
    free = round_safe(before, reading, sensor=sensor, ties="up")
    p = np.asarray(before, dtype=np.int64)
    y = np.asarray(reading, dtype=np.int64)
    m = sensor.maximum
    down = p.sum(-1) > y + 1
    b = np.where(down[..., None], m - free.values, free.values).astype(np.int64)
    missing = ~free.compatible

    # Si todavía falta una unidad, caben al menos tres subidas. Elegimos
    # el extremo de la banda que da el menor coste de protección.
    if np.any(missing & ((b < m).sum(-1) < 3)):
        raise ArithmeticError("No hay tres casillas activas")
    first = b.min(-1)
    last = m - b.max(-1)
    index = np.arange(4)
    one = index == b.argmin(-1)[..., None]
    three = index != b.argmax(-1)[..., None]
    inc = missing[..., None] & np.where((first <= last)[..., None], one, three)
    fixed = b + inc
    raw = np.where(down[..., None], m - fixed, fixed)
    valid = np.abs(raw.sum(-1) - y) <= 1
    if not valid.all() or raw.min() < 0 or raw.max() > m:
        raise ArithmeticError("Corrección fuera de la banda o del dominio")
    cost = np.where(missing, 1 + 2 * np.minimum(first, last), 0)
    bound = free.worst_change + cost
    ok = bound <= 0
    forced = Decision(raw.astype(np.uint8), bound, valid, (raw != p).any(-1))
    # Si el óptimo compatible es positivo, incluso el mejor arreglo arriesga
    # alguna verdad. Se conserva el resultado seguro que admite discrepancias.
    q = np.where(ok[..., None], forced.values, free.values)
    prudent = Decision(q, np.where(ok, bound, free.worst_change),
                       np.abs(q.sum(-1, dtype=np.int64) - y) <= 1, (q != p).any(-1))
    return BandChoice(forced, prudent, ok)


def protect_rgb(rgb, reading):
    """Leer sumas por canal y devolver la opción prudente más sus diagnósticos."""
    choice = inside_band(blocks(rgb), reading)
    return image(choice.prudent.values), choice
