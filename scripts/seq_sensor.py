"""Emisor de G33. La única devolución a una pregunta es una decisión binaria."""
import numpy as np
from vida_forge.sequence import AXES, N, SHAPE, check
from vida_forge.windows import blocks


def sender(original, y):
    check(original.shape==(256,256,3) and original.dtype==np.uint8 and y.shape==SHAPE,
          "Formato del sensor inválido")
    x = blocks(original).reshape(N,12).astype(np.int32)
    raw = y.reshape(N,3)

    def measure(plan):
        loc, axis, threshold = plan.T
        values = np.einsum("ij,ij->i", x[loc], AXES[axis],dtype=np.int32)
        result = values >= threshold
        again = (threshold==8191) & (axis==1)
        result[again] = (raw[loc[again],0] & 1).astype(bool)
        return result
    return measure
