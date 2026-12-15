"""Medición de cuatro píxeles con suma exacta y una lectura entera acotada.

La máscara siempre se fija antes de conocer el bloque. Una máscara con pesos
grandes exige rango dinámico. No es una receta de exposición fotográfica.
"""
from dataclasses import dataclass
from functools import cached_property
from math import gcd

from vida_forge.probes import _positive


def residue_set(m):
    """Banda diagonal en el cuadrado de los dos píxeles interiores."""
    h = (m-1)//2
    n = m + 1
    for b in range(n):
        for c in range(max(0, h-b), min(n, h+n-b+1)):
            yield b, c


def lower_bound(m, e=0):
    """Cota por separación circular. Para M=1 cualquiera de las fórmulas coincide."""
    _positive(m, e)
    return (2*e+1) * ((m+1)**2 - m*m//4)


def exact_noiseless(m):
    """Óptimo sin ruido. El término extra se demuestra en la nota técnica."""
    _positive(m, 0)
    return lower_bound(m) + (2 if m >= 5 and m % 4 == 1 else 0)


@dataclass(frozen=True)
class Probe:
    maximum: int = 255
    error: int = 0

    def __post_init__(self):
        _positive(self.maximum, self.error)

    @property
    def n(self):
        return self.maximum + 1

    @property
    def gap(self):
        return 2*self.error + 1

    @cached_property
    def p(self):
        # El mayor entero hasta n/2 coprimo con n está a lo sumo dos lugares antes.
        h = self.n//2
        return next(p for p in range(h, 0, -1) if gcd(p, self.n) == 1)

    @cached_property
    def q(self):
        return self.n**2 - self.p*(self.maximum-self.p)

    @cached_property
    def inverse(self):
        return pow(self.p, -1, self.n)

    @property
    def mask(self):
        return (0, self.p*self.gap, self.n*self.gap, self.q*self.gap)

    def observe(self, block):
        """Devuelve la suma exacta y el centro de lectura, antes de perturbaciones."""
        x = tuple(block)
        if len(x) != 4 or any(type(v) is not int or v < 0 or v > self.maximum for v in x):
            raise ValueError("Se requieren cuatro píxeles del dominio")
        return sum(x), sum(a*b for a,b in zip(self.mask, x))

    def recover(self, total, reading):
        """Prueba como máximo dos valores de d y resuelve b con el inverso modular."""
        m, n, p, q = self.maximum, self.n, self.p, self.q
        if type(total) is not int or type(reading) is not int or not 0 <= total <= 4*m:
            raise ValueError("Medición inválida")
        z = (reading + self.error)//self.gap
        residual = z - p*total
        # -pM ≤ z-p·s-(q-p)d ≤ (n-p)M.
        lo = max(0, -(((n-p)*m-residual)//(q-p)))
        hi = min(m, (residual+p*m)//(q-p))
        for d in range(lo, hi+1):
            r = z - q*d
            b = (self.inverse*r) % n
            c = (r-p*b)//n
            a = total-b-c-d
            if 0 <= a <= m and 0 <= c <= m:
                return a, b, c, d
        raise ValueError("Lectura incompatible con el modelo declarado")


def capacity_witness(mask, m, e=0):
    """Devuelve un par ambiguo para cualquier máscara por debajo de la cota básica.

    Para máscaras más grandes puede no encontrar una colisión aunque la haya.
    El certificado completo para una máscara concreta se calcula por separado.
    """
    _positive(m, e)
    if len(mask) != 4 or any(type(v) is not int or v < 0 for v in mask):
        raise ValueError("Pesos no negativos requeridos")
    order = sorted(range(4), key=mask.__getitem__)
    base = mask[order[0]]
    w = [mask[i]-base for i in order]
    _, p, q, W = w
    gap = 2*e + 1

    def examples(delta):
        x, y = [0]*4, [0]*4
        for pos, value in zip(order, delta):
            x[pos], y[pos] = max(value, 0), max(-value, 0)
        vx, vy = (sum(a*b for a, b in zip(mask, u)) for u in (x, y))
        if (sum(x) != sum(y) or x == y or max(*x, *y) > m or abs(vx-vy) >= gap):
            raise ArithmeticError("Testigo incoherente")
        return dict(x=x, y=y, total=sum(x), centers=[vx, vy], shared_reading=(vx+vy)//2)

    for j in range(3):
        if w[j+1]-w[j] < gap:
            delta = [0]*4
            delta[j], delta[j+1] = 1, -1
            return examples(delta)
    tagged = sorted(((p*b+q*c) % W, b, c) for b,c in residue_set(m))
    first = tagged[0]
    tagged.append((first[0]+W, *first[1:]))
    for (u, b0, c0), (v, b1, c1) in zip(tagged, tagged[1:]):
        if v-u < gap:
            b, c = b1-b0, c1-c0
            d = (v-u-p*b-q*c)//W
            return examples((-b-c-d, b, c, d))
    if W < lower_bound(m, e):
        raise ArithmeticError("Falta la colisión garantizada")
    return None


def certificate(mask, m, e=0):
    """Comprueba TODAS las diferencias admisibles en O(M²) con W > 2e.

    Para cada (b,c) de la diferencia, el intervalo de d se deduce por división
    entera. Se elimina así el recorrido por los (M+1)^4 originales.
    """
    _positive(m, e)
    if len(mask) != 4 or any(type(v) is not int or v < 0 for v in mask):
        raise ValueError("Máscara inválida")
    order = sorted(range(4), key=mask.__getitem__)
    _, p, q, W = [mask[i]-mask[order[0]] for i in order]
    if W <= 2*e:
        return dict(valid=False, pairs=0, witness=capacity_witness(mask, m, e))
    checked = 0
    for b in range(-m, m+1):
        for c in range(-m, m+1):
            checked += 1
            z = p*b + q*c
            lo = max(-m, -m-b-c, -((2*e+z)//W))
            hi = min(m, m-b-c, (2*e-z)//W)
            if lo <= hi and (b or c or lo or hi):
                d = lo if lo != 0 else hi
                delta = [0]*4
                for k, value in zip(order, (-b-c-d, b, c, d)):
                    delta[k] = value
                return dict(valid=False, pairs=checked, delta=delta)
    return dict(valid=True, pairs=checked, blocks=(m+1)**4)
