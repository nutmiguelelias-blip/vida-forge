"""Barrido G32. Funciones locales de calibración y de transporte de índices."""
from functools import lru_cache
import heapq
import numpy as np

from . import small_channel as sc
from .rate16 import decode_packet, encode_packet
from .window_policy import named_seed, pack, unpack
from .windows import blocks

SIDE = 128
SHAPE = (SIDE, SIDE)
N = SIDE**2
TOT = 10 * 3 * N
OLD_EXTRA = N + 81 * 1638
CANDIDATES = (tuple(("field", b) for b in range(2, 10))
              + tuple(("sparse", b) for b in range(1, 10))
              + tuple(("group", b) for b in range(1, 10))
              + (("ideal", 1), ("packet", 1)))
MATCHED = tuple(("matched", b) for b in range(1, 10))
CONTROLS = (("none", 0), ("fixed", 10))  # 10 es una etiqueta para el control fijo.
ALL = CANDIDATES + MATCHED + CONTROLS


def capacity(b):
    if type(b) is not int or not 1 <= b <= 16:
        raise ValueError("Anchura de campo inválida")
    return (1 << b) // 3


def group_count(b):
    if type(b) is not int or not 1 <= b <= 9:
        raise ValueError("Presupuesto inválido")
    return N * b // 9


def edge_count(b):
    group_count(b)
    return (N*b-N)//81


def budget(family, b):
    """Contar campos, máscara, alineación y reserva sin atribuirle información."""
    if (family, b) not in ALL:
        raise ValueError("Caso sin canal factible")
    reserved = N*b if family not in ("none", "fixed") else 0
    width, count, mask, forced, errors = 0, 0, 0, 0, 1
    if family == "field":
        width, count = b, N
    elif family in ("sparse", "group"):
        width, count = 9, group_count(b)
    elif family == "ideal":
        width, count, errors = 1, N, 0
    elif family == "packet":
        width, count = 16, N//16
    elif family in ("matched", "fixed"):
        k = edge_count(b) if family == "matched" else 1638
        width, count = 27, 3*k
        mask = N if k else 0
        if family == "fixed":
            reserved = OLD_EXTRA
    if family == "none":
        errors = 0
    if b == 9 and family in ("field", "sparse", "group"):
        # Reserva explícita de G31. La parte útil sigue siendo N × 9.
        forced = OLD_EXTRA - N*9
        reserved = OLD_EXTRA
    spent = width*count + mask
    if spent + forced > reserved:
        raise AssertionError("Se ha excedido el presupuesto")
    padded = spent + forced
    align = (-padded) % 8
    return dict(field_bits=width, fields=count, radius=errors, mask_bits=mask,
                payload_bits=spent, initial_bits=TOT, unused_bits=reserved-spent,
                reserved_bits=reserved, transmitted_reserve=forced,
                alignment_bits=align, bytes_extra=(padded+align)//8,
                total_bits=TOT+spent, total_reserved=TOT+reserved,
                wire_bytes=(TOT+padded+align)//8)


@lru_cache(maxsize=1)
def sequence():
    """Recorrer la malla a distintas escalas antes de repetir posición."""
    k = np.arange(N)
    x = np.zeros(N, int)
    y = np.zeros(N, int)
    for digit in range(7):
        x = 2*x + ((k >> (2*digit)) & 1)
        y = 2*y + ((k >> (2*digit+1)) & 1)
    seq = ((y + 73) % SIDE)*SIDE + (x + 37) % SIDE
    seq.setflags(write=False)
    return seq


def calibrate(images):
    """Orden voraz exacto por reducción de SSE antes de proyectar, sin usar el examen."""
    rows = []
    for im in images:
        if im.dtype != np.uint8 or im.shape != (256, 256, 3):
            raise ValueError("Cada ejemplo requiere 256 × 256 píxeles RGB8")
        rows.append(blocks(im).sum(axis=-2, dtype=np.int32).reshape(-1, 4))
    if not rows:
        raise ValueError("Faltan datos de calibración")
    x = np.vstack(rows)
    table = sc.words("multi").astype(np.int32)
    scores = 2*(table @ x.T) - 3*(table**2).sum(axis=1, keepdims=True, dtype=np.int32)
    current = np.zeros(len(x), np.int32)
    # Las ganancias marginales solo disminuyen. Una cota antigua evita cálculos
    # innecesarios, pero se actualiza siempre antes de elegir al ganador.
    def marginal(i):
        return int(np.maximum(0, scores[i]-current).sum(dtype=np.int64))

    heap = [(-marginal(i), i) for i in range(1, sc.COUNT)]
    heapq.heapify(heap)
    order, gains = [0], [0]
    while heap:
        _, idx = heapq.heappop(heap)
        score = marginal(idx)
        if heap and (-score, idx) > heap[0]:
            heapq.heappush(heap, (-score, idx))
            continue
        order.append(idx)
        gains.append(score)
        current = np.maximum(current, scores[idx])
    return order, gains


def alphabet(order, length):
    order = np.asarray(order)
    if (order.dtype.kind not in "iu" or order.shape != (169,) or order[0] != 0
            or not np.array_equal(np.sort(order), np.arange(169)) or not 1 <= length <= 169):
        raise ValueError("Orden de calibración inválido")
    return np.sort(order[:length])


def group_parts(b):
    """Segmentos consecutivos casi iguales, con los más largos primero."""
    count = group_count(b)
    q, r = divmod(N, count)
    for size, start, stop in ((q+1, 0, r), (q, r, count)):
        if start < stop:
            lo = 0 if start == 0 else r*(q+1)
            pos = sequence()[lo:lo+size*(stop-start)].reshape(stop-start, size)
            yield slice(start, stop), pos, 1+168//size


class Sender:
    """El emisor solo conoce el original. El ruido se aplica tras calcular los símbolos."""

    def __init__(self, original, order):
        if original.shape != (256, 256, 3) or original.dtype != np.uint8:
            raise ValueError("Se esperaba RGB8 de 256 × 256")
        self.original = original
        self.order = order
        self.sums = blocks(original).sum(axis=-2, dtype=np.int64).reshape(-1, 4)
        self._cache = {}

    def options(self, length):
        """Índice local de tabla y mejora certificada en el peor caso de la suma."""
        if length not in self._cache:
            ids = alphabet(self.order, length)
            table = sc.words("multi")[ids]
            costs = 3*(table**2).sum(axis=-1)
            labels = []
            for start in range(0, N, 1024):
                gain = 2*(self.sums[start:start+1024] @ table.T) - costs
                labels.append(gain.argmax(axis=1))
            picked = np.concatenate(labels)
            risk = sc.worst_increase(self.original, ids[picked].reshape(SHAPE), "multi").ravel()
            self._cache[length] = np.where(risk <= 0, picked, 0), np.maximum(0, -risk)
        return self._cache[length]

    def group(self, b):
        result = np.zeros(group_count(b), np.int64)
        for slc, pos, length in group_parts(b):
            local, gain = self.options(length)
            # Cada dígito no nulo incluye la posición y el detalle. No hay otro índice.
            candidates = local[pos]
            scores = np.where(candidates != 0, gain[pos], -1)
            best = np.argmax(scores, axis=1)
            chosen = candidates[np.arange(len(pos)), best]
            result[slc] = np.where(chosen, best*(length-1)+chosen, 0)
        return result

    def encode(self, family, b, rid):
        if (family, b) not in CANDIDATES:
            raise ValueError("Presupuesto o rama inválidos")
        fields = budget(family, b)
        rng = np.random.default_rng(named_seed("g31" if b == 9 else "g32-"+family, rid))
        if b == 9:
            # En estas tres rutas se conserva incluso el orden de empaquetado de G31.
            idx, _ = self.options(169)
        elif family == "field":
            idx, _ = self.options(capacity(b))
        elif family == "sparse":
            idx = self.options(169)[0][sequence()[:group_count(b)]]
        elif family == "group":
            idx = self.group(b)
        elif family == "ideal":
            return pack(self.options(2)[0], 1)
        else:
            decision, benefit = self.options(2)
            return encode_packet(decision == 1, benefit, rng.integers(-1, 2, N//16))
        width = fields["field_bits"]
        if np.any(idx >= capacity(width)):
            raise ArithmeticError("No cabe la palabra protegida")
        levels = idx*3 + 1 + rng.integers(-1, 2, idx.shape)
        raw = pack(levels, width) + bytes((fields["transmitted_reserve"] + 7)//8)
        if len(raw) != fields["bytes_extra"]:
            raise ArithmeticError("Presupuesto incumplido")
        return raw


def _symbols(data, count, width, limit):
    labels = unpack(data, (count,), width)//3
    if np.any(labels >= limit):
        raise ValueError("Índice de canal sin asignar")
    return labels


def read_indices(data, family, b, order):
    """Devuelve la palabra de G31 y si se comunicó explícitamente para cada posición."""
    if (family, b) not in CANDIDATES or len(data) != budget(family, b)["bytes_extra"]:
        raise ValueError("Mensaje de tamaño o familia no admitidos")
    active = np.ones(N, bool)
    idx = np.zeros(N, np.int64)
    if b == 9:
        if any(data[N*9//8:]):
            raise ValueError("Reserva con información")
        idx = _symbols(data[:N*9//8], N, 9, 169)
    elif family == "field":
        table = alphabet(order, capacity(b))
        idx = table[_symbols(data, N, b, len(table))]
    elif family == "sparse":
        pos = sequence()[:group_count(b)]
        active[:] = False
        active[pos] = True
        idx[pos] = _symbols(data, len(pos), 9, 169)
    elif family == "group":
        labels = _symbols(data, group_count(b), 9, 169)
        active[:] = False
        for slc, pos, length in group_parts(b):
            symbols = labels[slc]
            if np.any(symbols > pos.shape[1]*(length-1)):
                raise ValueError("Posición inexistente en el grupo")
            use = symbols > 0
            j, k = divmod(symbols[use]-1, length-1)
            dest = pos[use, j]
            idx[dest] = alphabet(order, length)[k+1]
            active[dest] = True
            if pos.shape[1] == 1:
                active[pos[:, 0]] = True
    else:
        active = (unpack(data, (N,), 1).astype(bool) if family == "ideal"
                  else decode_packet(data, (N,)))
        idx[active] = alphabet(order, 2)[1]
    return idx.reshape(SHAPE), active.reshape(SHAPE)


def receive(y, data, family, b, order, prior=None):
    """Una sola variante a la vez, sin los píxeles originales ni decisiones sin codificar."""
    if y.shape != (*SHAPE, 3):
        raise ValueError("Buzón de tamaño inesperado")
    idx, active = read_indices(data, family, b, order)
    result = sc._render(y, sc.words("multi")[idx], prior)
    if prior is not None:
        keep = np.repeat(np.repeat(~active, 2, 0), 2, 1)
        result[keep] = prior[keep]
    return result
