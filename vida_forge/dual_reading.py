"""Dos lecturas enteras perturbadas. Implementa la construcción de Rescate.lean."""
from dataclasses import dataclass
from functools import cached_property
from itertools import combinations, product

from vida_forge.coded import Probe
from vida_forge.probes import _positive


@dataclass(frozen=True)
class DualProbe:
    maximum: int = 255
    sum_error: int = 1
    read_error: int = 1

    def __post_init__(self):
        _positive(self.maximum, self.sum_error)
        _positive(self.maximum, self.read_error)

    @cached_property
    def base(self):
        return Probe(self.maximum, 0)

    @cached_property
    def mask(self):
        g = 2*self.read_error+1
        h = 2*self.sum_error+1
        return tuple(g*(h*v+1) for v in self.base.mask)

    def observe(self, block):
        """Las lecturas físicas ideales antes de sumar los errores."""
        block = tuple(block)
        if len(block) != 4 or any(type(v) is not int or v < 0 or v > self.maximum for v in block):
            raise ValueError("Bloque fuera del dominio")
        return sum(block), sum(v*w for v,w in zip(block, self.mask))

    def recover(self, measured_sum, measured_weight):
        if type(measured_sum) is not int or type(measured_weight) is not int:
            raise ValueError("Se requieren lecturas enteras")
        g = 2*self.read_error+1
        h = 2*self.sum_error+1
        u = (measured_weight+self.read_error)//g
        v = (u-measured_sum+self.sum_error)//h
        original_sum = u-h*v
        return self.base.recover(original_sum, v)

    @property
    def widths(self):
        """Anchos para los posibles enteros de cada campo con desplazamiento de origen."""
        return ((4*self.maximum+2*self.sum_error).bit_length(),
                (self.maximum*sum(self.mask)+2*self.read_error).bit_length())


def direct_collision(mask, m, r, e):
    """Validación independiente por parejas, solo para dominios pequeños."""
    _positive(m, r)
    _positive(m, e)
    centers = [(sum(x),sum(a*b for a,b in zip(x,mask)),x)
               for x in product(range(m+1), repeat=4)]
    for (s, u, x), (t, v, y) in combinations(centers, 2):
        if abs(s-t) <= 2*r and abs(u-v) <= 2*e:
            return dict(x=x, y=y, common=((s+t)//2,(u+v)//2))
    return None
