"""Archivo reversible de dos lecturas YA recibidas. No es un sensor nuevo."""
from dataclasses import dataclass, field
from functools import cached_property
from operator import index

import numpy as np

from .windows import WindowSensor


@dataclass(frozen=True)
class JointReadings:
    """Un número por par válido del sensor circular, sin presuponer probabilidades."""

    sensor: WindowSensor = field(default_factory=WindowSensor)

    @property
    def alphabet(self):
        """Número de pares posibles, incluidas las realizaciones del ruido."""
        s = self.sensor
        return (s.maximum + 1)**4 * (2*s.sum_error + 1) * s.gap

    @cached_property
    def prefix(self):
        """Primer índice de cada suma observada en orden creciente."""
        s = self.sensor
        sums = np.arange(-s.sum_error, 4*s.maximum + s.sum_error + 1)
        counts = s.count(sums)
        p = np.r_[np.int64(0), np.cumsum(counts, dtype=np.int64)]
        if int(p[-1])*s.gap != self.alphabet:
            raise ValueError("La tabla no cubre el alfabeto.")
        p.setflags(write=False)
        return p

    def bits(self, count=1):
        """Bits de longitud fija para count pares juntos. Se conoce count al leer."""
        if type(count) is not int or count < 1:
            raise ValueError("Se espera un número positivo de pares.")
        return (self.alphabet**count - 1).bit_length()

    def pack(self, received_sum, received_aux):
        """Asigna un índice conjunto a pares de la misma forma. Rechaza huecos."""
        s = self.sensor
        lo, hi = s.interval(received_sum)
        y = np.asarray(received_sum, dtype=np.int64)
        aux = np.asarray(received_aux)
        if aux.dtype.kind not in "iu" or aux.shape != y.shape:
            raise ValueError("Dos campos enteros de la misma forma.")
        if aux.size and (int(aux.min()) < -s.auxiliary_error or
                         int(aux.max()) >= s.levels - s.auxiliary_error):
            raise ValueError("Segunda lectura fuera de rango.")
        cell, rem = np.divmod(aux.astype(np.int64) + s.auxiliary_error, s.gap)
        # Deshacer la vuelta circular dentro de la ventana determinada por y.
        offset = (cell - lo) % s.peak[1]
        if np.any(lo + offset >= hi):
            raise ValueError("Las medidas son incompatibles.")
        return (self.prefix[y + s.sum_error] + offset)*s.gap + rem

    def unpack(self, code):
        """Recupera ambas lecturas con sus errores, sin recibir el bloque original."""
        s = self.sensor
        raw = np.asarray(code)
        if raw.dtype.kind not in "iu" or (raw.size and
                (int(raw.min()) < 0 or int(raw.max()) >= self.alphabet)):
            raise ValueError("Índice conjunto fuera del alfabeto.")
        position, rem = np.divmod(raw.astype(np.int64), s.gap)
        group = np.searchsorted(self.prefix, position, side="right") - 1
        y = group - s.sum_error
        lo, _ = s.interval(y)
        rank = lo + position - self.prefix[group]
        aux = (rank % s.peak[1])*s.gap + rem - s.auxiliary_error
        return y, aux

    def to_bytes(self, codes):
        """Escribe un grupo, dígito más significativo primero y relleno cero arriba."""
        number = 0
        n = 0
        for code in codes:
            if isinstance(code, (bool, np.bool_)):
                raise ValueError("Cada código debe ser entero.")
            digit = index(code)
            if not 0 <= digit < self.alphabet:
                raise ValueError("Código fuera del alfabeto.")
            number = number*self.alphabet + digit
            n += 1
        return number.to_bytes((self.bits(n) + 7)//8, "big")

    def from_bytes(self, data, count):
        """El protocolo externo fija el número de pares y las cotas de error."""
        if not isinstance(data, bytes) or len(data) != (self.bits(count) + 7)//8:
            raise ValueError("Longitud del grupo incorrecta.")
        number = int.from_bytes(data, "big")
        if number >= self.alphabet**count:
            raise ValueError("Relleno o índice inválido.")
        digits = np.empty(count, dtype=np.int64)
        for j in reversed(range(count)):
            number, digits[j] = divmod(number, self.alphabet)
        return digits
