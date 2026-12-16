"""R37. Elegir enteros que minimizan el peor aumento de error del bloque.

La banda restringe al original desconocido. La salida puede quedar fuera de ella.
La decisión se hace por canal de cuatro muestras. No se necesitan pesos aprendidos.
"""
from dataclasses import dataclass
import numpy as np

from .windows import WindowSensor, blocks, image
from .window_policy import SENSOR
from .window_robust import max_damage


@dataclass(frozen=True)
class Decision:
    values: np.ndarray
    worst_change: np.ndarray
    compatible: np.ndarray
    changed: np.ndarray


@dataclass(frozen=True)
class _Plan:
    before: np.ndarray
    reading: np.ndarray
    reflected: np.ndarray
    sign: np.ndarray
    target_step: np.ndarray
    floor: np.ndarray
    level: np.ndarray
    active: np.ndarray
    count: np.ndarray
    remainder: np.ndarray
    sensor: WindowSensor

    def choice(self, step, bound=None):
        q = self.before + self.sign[..., None] * step
        if bound is None:
            bound = max_damage(self.before, q, self.reading, sensor=self.sensor)
        ok = abs(q.sum(-1) - self.reading) <= self.sensor.sum_error
        return Decision(q.astype(np.uint8), bound, ok, (q != self.before).any(-1))

    def uniform(self, up):
        step = self.floor + (self.active & up[..., None])
        k = self.level + up
        # Una verdad en el extremo cercano que satura las casillas recortadas
        # alcanza este máximo. La identidad usa el tamaño real del paso.
        bound = -(step * step).sum(-1) - 2 * k * (self.target_step - step.sum(-1))
        return self.choice(step, bound)


def _plan(before, reading, sensor):
    p = np.asarray(before)
    y = np.asarray(reading)
    if y.dtype.kind not in "iu" or p.dtype.kind not in "iu":
        raise ValueError("Usa cuádruplas y lecturas enteras")
    if p.shape != y.shape + (4,) or not y.size:
        raise ValueError("Se necesita una cuádrupla por lectura")
    m = sensor.maximum
    if p.min() < 0 or p.max() > m:
        raise ValueError("Una intensidad está fuera de la escala")
    sensor.interval(y)
    p, y = p.astype(np.int64), y.astype(np.int64)
    s = p.sum(-1)
    sign = np.where(s > y + sensor.sum_error, -1, 1)
    # Una bajada de brillo se convierte en subida reflejando toda la escala.
    b = np.where(sign[..., None] < 0, m - p, p)
    d = np.maximum(np.abs(y - s) - sensor.sum_error, 0)
    cap = m - b
    k = np.zeros_like(d)
    # Reparto entero del déficit. Cada pasada llega al piso o agota otra casilla.
    for _ in range(4):
        left = d - np.minimum(cap, k[..., None]).sum(-1)
        count = (cap > k[..., None]).sum(-1)
        k = k + left // np.maximum(count, 1)
    floor = np.minimum(cap, k[..., None])
    active = cap > k[..., None]
    n = active.sum(-1)
    r = d - floor.sum(-1)
    if np.any((r < 0) | (r >= np.maximum(n, 1))):
        raise ArithmeticError("No se alcanzó el nivel común")
    return _Plan(p, y, b, sign, d, floor, k, active, n, r, sensor)


def _common(plan, ties):
    if ties not in ("up", "down"):
        raise ValueError("Elige 'up' o 'down' al desempatar")
    twice = 2 * plan.remainder
    up = (twice >= plan.count) if ties == "up" else (twice > plan.count)
    result = plan.uniform(up & (plan.remainder > 0))
    if np.any(result.worst_change > 0):
        raise ArithmeticError("Cambio sin garantía")
    return result


def round_safe(before, reading, *, sensor=SENSOR, ties="up"):
    """Minimiza el peor incremento de SSE entre todas las salidas enteras.

    before tiene forma (...,4). reading tiene la forma sin el último eje.
    up y down se refieren a la magnitud del cambio, incluso en una bajada.
    Consulta siempre compatible. La garantía se refiere a la pérdida de cuatro
    intensidades, no a cada píxel o a la percepción de la imagen.
    """
    return _common(_plan(before, reading, sensor), ties)


def alternatives(before, reading, *, sensor=SENSOR):
    """Ramas de R37. Solo balanced puede aumentar la pérdida frente al inicio."""
    a = _plan(before, reading, sensor)
    main = _common(a, "up")
    other = _common(a, "down")
    # Para la suma exacta damos las unidades sobrantes a los menores valores
    # activos de la señal reflejada. El índice decide cualquier empate.
    rank = np.argsort(np.where(a.active, a.reflected, sensor.maximum + 1),
                      kind="stable", axis=-1)
    rank = np.argsort(rank, axis=-1, kind="stable")
    balanced = a.choice(a.floor + (rank < a.remainder[..., None]))
    if not balanced.compatible.all():
        raise ArithmeticError("La proyección entera no respeta la suma")
    ceil = a.uniform(a.remainder > 0)
    # La híbrida respeta el orden que se fijó antes de aplicar estas opciones.
    z = main.values
    for alt in (ceil, balanced):
        use = ~main.compatible & alt.compatible & (alt.worst_change <= 0)
        z = np.where(use[..., None], alt.values, z)
    hybrid = a.choice((z.astype(np.int64) - a.before) * a.sign[..., None])
    if np.any(hybrid.worst_change > 0):
        raise ArithmeticError("Alternativa sin garantía")
    return dict(common=main, down=other, balanced=balanced, hybrid=hybrid)


def safe_rgb(rgb, reading, *, hybrid=False):
    """Devuelve una matriz RGB y su decisión por bloque y canal, sin editar rgb."""
    p = blocks(rgb)
    result = alternatives(p, reading)["hybrid"] if hybrid else round_safe(p, reading)
    return image(result.values), result
