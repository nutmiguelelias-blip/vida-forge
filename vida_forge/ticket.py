"""Índice exacto de los bloques 2×2 compatibles con una medición pública.

Cada bloque se recorre por filas, a b / c d. Solo el índice se empaqueta.
Las firmas, el canal, M, el orden y el número de bloques son datos externos.
"""
from bisect import bisect_left
from functools import lru_cache
from itertools import accumulate
from math import prod


def bits(n: int) -> int:
    """Menor longitud fija capaz de distinguir n casos. Admite una ficha vacía."""
    if type(n) is not int or n <= 0:
        raise ValueError("Se necesita al menos un caso posible")
    return (n - 1).bit_length()


@lru_cache(maxsize=16)
def _cumulative(m: int):
    # El número de sumas se obtiene con una ventana deslizante de ancho m+1.
    tables = [(1,)]
    for p in range(1, 5):
        previous = tables[-1]
        counts = []
        for s in range(p * m + 1):
            right = previous[min(s, len(previous) - 1)]
            left = previous[s - m - 1] if s > m else 0
            counts.append(right - left)
        tables.append(tuple(accumulate(counts)))
    return tuple(tables)


def _cdf(table, s):
    if s < 0:
        return 0
    return table[min(s, len(table) - 1)]


def _integers(seq, n):
    values = tuple(seq)
    if len(values) != n or any(type(v) is not int for v in values):
        raise ValueError("Longitud o tipo de campo inválido")
    return values


class FiberCodec:
    """S suma, R añade fila, C añade columna, D añade diagonal, Q media truncada."""

    def __init__(self, channel: str, maximum: int = 255):
        if type(maximum) is not int or not 1 <= maximum <= 255:
            raise ValueError("Se exige 1 ≤ M ≤ 255")
        if channel not in ("S", "R", "C", "D", "Q"):
            raise ValueError("Canal desconocido")
        self.channel = channel
        self.m = maximum
        self.tables = _cumulative(maximum)

    def measure(self, block):
        a, b, c, d = _integers(block, 4)
        if min(a, b, c, d) < 0 or max(a, b, c, d) > self.m:
            raise ValueError("Píxel fuera del rango del canal")
        s = a + b + c + d
        if self.channel == "Q":
            return (s // 4,)
        width = "SRCD".index(self.channel) + 1
        return (s, a + b, a + c, a + d)[:width]

    def _geometry(self, signature):
        k, m = self.channel, self.m
        y = _integers(signature, 1 if k == "Q" else "SRCD".index(k) + 1)
        s = y[0]
        if k in ("S", "Q"):
            lower, upper = (s, s) if k == "S" else (4 * s, 4 * s + 3)
            t = self.tables[4]
            n = _cdf(t, upper) - _cdf(t, lower - 1)
            if n:
                return n, lower
        elif k == "R":
            r = y[1]
            # La segunda fila suma s-r. Sus posibilidades cambian más rápido.
            p, q = m + 1 - abs(r - m), m + 1 - abs(s - r - m)
            if p > 0 and q > 0:
                return p * q, (max(0, r - m), max(0, s - r - m), q)
        else:
            r, t = y[1:3]
            lo = max(0, r - m, t - m, r + t - s)
            hi = min(m, r, t, r + t - s + m)
            if k == "C" and lo <= hi:
                return hi - lo + 1, lo
            if k == "D":
                a, parity = divmod(r + t + y[3] - s, 2)
                if parity == 0 and lo <= a <= hi:
                    return 1, a
        raise ValueError("Medición imposible")

    def count(self, signature) -> int:
        """Número de originales compatibles con una firma."""
        return self._geometry(signature)[0]

    def rank(self, block):
        """Devuelve la firma, el número de alternativas y el índice del original."""
        block = _integers(block, 4)
        y = self.measure(block)
        n, base = self._geometry(y)
        if self.channel in ("Q", "S"):
            # Orden por suma exacta, después por los píxeles a, b, c.
            v = sum(block)
            table = self.tables[4]
            i = _cdf(table, v - 1) - _cdf(table, base - 1)
            for p, x in zip((3, 2, 1), block):
                t = self.tables[p]
                i += _cdf(t, v) - _cdf(t, v - x)
                v -= x
        elif self.channel == "R":
            a0, c0, width = base
            i = (block[0] - a0) * width + block[2] - c0
        else:
            i = block[0] - base
        return y, n, i

    def unrank(self, signature, index: int):
        """Invierte rank sin consultar el bloque original."""
        y = tuple(signature)
        n, base = self._geometry(y)
        if type(index) is not int or not 0 <= index < n:
            raise ValueError("Índice sin original compatible")
        i = index
        if self.channel in ("Q", "S"):
            table = self.tables[4]
            offset = _cdf(table, base - 1)
            v = bisect_left(table, i + offset + 1)
            i -= _cdf(table, v - 1) - offset
            pixels = []
            for p in (3, 2, 1):
                t = self.tables[p]
                remaining = bisect_left(t, _cdf(t, v) - i)
                i -= _cdf(t, v) - _cdf(t, remaining)
                pixels.append(v - remaining)
                v = remaining
            return (*pixels, v)
        s, r = y[:2]
        if self.channel == "R":
            a0, c0, width = base
            row1, row2 = divmod(i, width)
            a, c = a0 + row1, c0 + row2
        else:
            a = base + i
            c = y[2] - a
        return a, r - a, c, s - r - c

    def lengths(self, signatures):
        counts = [self.count(y) for y in signatures]
        return sum(map(bits, counts)), bits(prod(counts))

    def pack(self, blocks):
        """Codifica en base mixta. Los bits de relleno altos son cero."""
        z, capacity = 0, 1
        signatures = []
        for block in blocks:
            y, n, i = self.rank(block)
            z = z * n + i
            capacity *= n
            signatures.append(y)
        return tuple(signatures), z.to_bytes((bits(capacity) + 7) // 8, "big")

    def unpack(self, signatures, payload: bytes):
        """Rechaza longitud inesperada, relleno distinto de cero e índices libres."""
        ys = tuple(tuple(y) for y in signatures)
        counts = [self.count(y) for y in ys]
        capacity = prod(counts)
        if type(payload) is not bytes or len(payload) != (bits(capacity) + 7) // 8:
            raise ValueError("Longitud de ficha inválida")
        z = int.from_bytes(payload, "big")
        if z >= capacity:
            raise ValueError("Ficha sin original compatible")
        output = []
        for y, n in zip(reversed(ys), reversed(counts)):
            z, i = divmod(z, n)
            output.append(self.unrank(y, i))
        return tuple(reversed(output))
