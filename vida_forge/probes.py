"""Mediciones activas de cuatro enteros. No presupone acceso a un sensor físico."""
from functools import lru_cache
from itertools import combinations, product
from math import gcd


def _positive(m, e):
    if type(m) is not int or m < 1 or type(e) is not int or e < 0:
        raise ValueError("M debe ser positivo y e no negativo, ambos enteros")


def weights(m, e=0):
    """Una lectura adicional suficiente para cualquier M, con suma exacta dada."""
    _positive(m, e)
    gap = 2 * e + 1
    return 0, gap, gap * (m + 1), gap * (m * (m + 1) + 2)


def observe(block, m, e=0):
    """Devuelve la suma y el valor ideal de la lectura adicional, sin saturación."""
    mask = weights(m, e)
    block = tuple(block)
    if len(block) != 4 or any(type(v) is not int or not 0 <= v <= m for v in block):
        raise ValueError("Bloque fuera del dominio")
    return sum(block), sum(v * w for v, w in zip(block, mask))


def recover(s, reading, m, e=0):
    """Recupera desde dos escalares. Se presupone error ≤ e solo en el segundo."""
    _positive(m, e)
    if type(s) is not int or type(reading) is not int or not 0 <= s <= 4*m:
        raise ValueError("Medición inválida")
    v = (reading + e) // (2*e + 1)
    # v - s = (M²+M+1)d + Mc - a. El último término pertenece a [-M, M²].
    d = (v - s + m) // (m*m + m + 1)
    c, b = divmod(v - (m*m + m + 2)*d, m + 1)
    a = s - b - c - d
    block = a, b, c, d
    if min(block) < 0 or max(block) > m:
        raise ValueError("Lectura incompatible con el modelo")
    return block


@lru_cache(maxsize=12)
def differences(m):
    """Un representante de cada dirección de colisión posible a suma constante."""
    _positive(m, 0)
    out = []
    for b, c, d in product(range(-m, m+1), repeat=3):
        a = -b - c - d
        if abs(a) > m or (d, c, b) <= (0, 0, 0) or gcd(b, c, d) != 1:
            continue
        out.append((b, c, d))
    return tuple(sorted(out, key=lambda v: max(map(abs, v))))


def first_conflict(mask, m, e=0):
    """Devuelve dos originales distintos si sus intervalos de lectura se cruzan."""
    _positive(m, e)
    p, q, w = (v - mask[0] for v in mask[1:])
    for b, c, d in differences(m):
        if abs(p*b + q*c + w*d) <= 2*e:
            delta = (-b-c-d, b, c, d)
            return tuple(max(v, 0) for v in delta), tuple(max(-v, 0) for v in delta)
    return None


def minimum(m, e=0):
    """Búsqueda exacta para dominios pequeños. Registra el descarte por amplitud."""
    _positive(m, e)
    counts = []
    for w in range(1, weights(m, e)[-1] + 1):
        winners = []
        for p, q in combinations(range(1, w), 2):
            if first_conflict((0, p, q, w), m, e) is None:
                winners.append((0, p, q, w))
        counts.append(dict(W=w, tested=(w-1)*(w-2)//2, valid=len(winners)))
        if winners:
            return dict(M=m, e=e, W=w, masks=winners, search=counts)
    raise ArithmeticError("No se encontró una máscara dentro de la cota")


def subsets():
    """Óptimos para las consultas de subconjuntos de un bloque binario."""
    points = tuple(product(range(2), repeat=4))
    # Una máscara y su complemento son equivalentes porque ya se sabe la suma.
    masks = tuple(product(range(2), repeat=3))[1:]
    def read(x, mask):
        return sum(a*b for a, b in zip(x[1:], mask))
    def distinct(seq):
        return len({(sum(x), *(read(x, mask) for mask in seq)) for x in points}) == len(points)
    fixed = next(seq for n in range(len(masks)+1) for seq in combinations(masks, n) if distinct(seq))

    @lru_cache(None)
    def plan(xs, objective):
        if len(xs) == 1:
            return 0, dict(block=xs[0])
        best = None
        for mask in masks:
            replies = sorted({read(x, mask) for x in xs})
            if len(replies) <= 1:
                continue
            choices = {str(v):plan(tuple(x for x in xs if read(x, mask) == v), objective)
                       for v in replies}
            costs = [choice[0] for choice in choices.values()]
            cost = 1 + max(costs) if objective == "depth" else len(xs) + sum(costs)
            if best is None or cost < best[0]:
                best = cost, dict(mask=(0, *mask), children={v:x[1] for v,x in choices.items()})
        return best

    groups = [tuple(x for x in points if sum(x) == s) for s in range(5)]
    optimum = [plan(group, "total") for group in groups]
    return dict(sum_classes=list(map(len, groups)), fixed=[(0, *mask) for mask in fixed],
                worst=max(plan(group, "depth")[0] for group in groups),
                total=sum(cost for cost, _ in optimum), n=len(points),
                costs_by_sum=[cost for cost, _ in optimum], policy=[tree for _, tree in optimum])


def query(block, policy):
    """Aplica únicamente las consultas del árbol, hasta determinar el bloque."""
    node = policy[sum(block)]
    reads = 0
    while "mask" in node:
        reply = sum(a*b for a,b in zip(block, node["mask"]))
        node = node["children"][str(reply)]
        reads += 1
    return tuple(node["block"]), reads
