"""Ley de ventanas para cuatro píxeles. Aritmética entera, sin saturación.

Las funciones de sensor aceptan (...,4) en orden de lectura. Un bloque RGB
se representa como (...,3,4), con cada canal tratado de forma independiente.
"""
from __future__ import annotations
from functools import cached_property
from dataclasses import dataclass

import numpy as np


def _int(value):
    a = np.asarray(value)
    if a.dtype.kind not in "iu":
        raise ValueError("Se esperan enteros")
    if a.size and (int(a.max()) > 2**50 or int(a.min()) < -(2**50)):
        raise ValueError("Enteros fuera del rango admitido")
    return a.astype(np.int64, copy=False)


def blocks(rgb):
    """RGB H×W×3 a rejilla h×w×3×4. Sin mezclar canales o bloques."""
    x = np.asarray(rgb)
    if x.ndim != 3 or x.shape[2] != 3 or x.shape[0] % 2 or x.shape[1] % 2:
        raise ValueError("Se requiere RGB con lados pares")
    h, w = x.shape[0]//2, x.shape[1]//2
    return x.reshape(h,2,w,2,3).transpose(0,2,4,1,3).reshape(h,w,3,4)


def image(cells):
    b = np.asarray(cells)
    if b.ndim != 4 or b.shape[-2:] != (3,4):
        raise ValueError("Cada posición requiere tres canales y cuatro muestras")
    h,w = b.shape[:2]
    return b.reshape(h,w,3,2,2).transpose(0,3,1,4,2).reshape(2*h,2*w,3)


def _at(table, k):
    return np.where(k < 0, 0, table[np.clip(k, 0, len(table)-1)])


@dataclass(frozen=True)
class WindowSensor:
    """Sensor S más un índice circular. Las lecturas físicas son enteros con signo."""
    maximum: int = 255
    sum_error: int = 1
    auxiliary_error: int = 1

    def __post_init__(self):
        for x, lower, upper in ((self.maximum,1,255),(self.sum_error,0,1020),
                                (self.auxiliary_error,0,1020)):
            if type(x) is not int or not lower <= x <= upper:
                raise ValueError("Dominio o cota inválidos")

    @cached_property
    def cdf(self):
        # Coeficientes de (1+z+...+z^M)^k. Las sumas caben en int64.
        unit = np.ones(self.maximum+1, np.int64)
        poly = np.ones(1, np.int64)
        out = [poly]
        for _ in range(4):
            poly = np.convolve(poly, unit)
            out.append(np.cumsum(poly))
        for a in out:
            a.setflags(write=False)
        return tuple(out)

    @property
    def gap(self):
        return 2*self.auxiliary_error + 1

    @cached_property
    def peak(self):
        # El máximo global W determina la capacidad de la vuelta completa.
        t = np.arange(4*self.maximum+1)
        sizes = _at(self.cdf[4],t+2*self.sum_error) - _at(self.cdf[4],t-1)
        j = int(np.argmax(sizes))
        return j, int(sizes[j])

    @property
    def levels(self):
        return self.gap * self.peak[1]

    @property
    def bits(self):
        return (4*self.maximum+2*self.sum_error).bit_length(), (self.levels-1).bit_length()

    def interval(self, received):
        """Primer índice global admisible y extremo excluido de la ventana local."""
        y = _int(received)
        if np.any(y < -self.sum_error) or np.any(y > 4*self.maximum+self.sum_error):
            raise ValueError("Suma imposible")
        return (_at(self.cdf[4],y-self.sum_error-1),
                _at(self.cdf[4],y+self.sum_error))

    def count(self, received):
        low, high = self.interval(received)
        return high-low

    def log_volume(self, received_rgb):
        """Log2 del número de bloques RGB posibles. No estima probabilidad de error."""
        q = _int(received_rgb)
        if q.ndim < 1 or q.shape[-1] != 3:
            raise ValueError("Se requieren tres lecturas independientes")
        return np.log2(self.count(q).astype(np.float64)).sum(axis=-1)

    def _valid(self, cells):
        x = _int(cells)
        if x.ndim == 0 or x.shape[-1] != 4 or np.any(x < 0) or np.any(x > self.maximum):
            raise ValueError("Cuatro intensidades por canal dentro del dominio")
        return x

    def primary(self, cells):
        return self._valid(cells).sum(axis=-1)

    def rank(self, cells):
        """Índice global por suma y luego por orden lexicográfico de los cuatro valores."""
        x = self._valid(cells)
        remaining = x.sum(axis=-1)
        index = _at(self.cdf[4], remaining-1)
        for j,p in enumerate((3,2,1)):
            previous = remaining
            remaining = previous-x[...,j]
            index = index + _at(self.cdf[p], previous)-_at(self.cdf[p], remaining)
        return index

    def unrank(self, index):
        i = _int(index)
        if np.any(i<0) or np.any(i >= (self.maximum+1)**4):
            raise ValueError("Índice global inválido")
        v = np.searchsorted(self.cdf[4], i, side="right")
        r = i - _at(self.cdf[4], v-1)
        values = []
        for p in (3,2,1):
            cumulative = _at(self.cdf[p],v)
            u = np.searchsorted(self.cdf[p], cumulative-r)
            values.append(v-u)
            r = r - (cumulative - _at(self.cdf[p],u))
            v = u
        return np.stack([*values,v],axis=-1)

    def auxiliary(self, cells):
        """Centro de la segunda lectura, sin el error y sin el desplazamiento de origen."""
        return (self.rank(cells) % self.peak[1]) * self.gap

    def recover(self, received, auxiliary):
        """Solo recibe los dos campos perturbados. Una vuelta parcial admite un único índice."""
        lo,hi = self.interval(received)
        y = _int(auxiliary)
        if (y.shape!=lo.shape or np.any(y < -self.auxiliary_error)
                or np.any(y >= self.levels-self.auxiliary_error)):
            raise ValueError("Lectura auxiliar fuera de rango")
        code = (y+self.auxiliary_error)//self.gap
        index = lo + (code-lo) % self.peak[1]
        if np.any(index >= hi):
            raise ValueError("Lecturas incompatibles")
        return self.unrank(index)

    def uniform_draw(self, received, rng):
        """Muestra de control uniforme sobre la ventana. Sin suponer un prior fotográfico."""
        lo,hi = self.interval(received)
        return self.unrank(rng.integers(lo, hi, dtype=np.int64))
