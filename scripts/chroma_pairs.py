"""Control cromático comunicado antes del estudio. Ninguna fotografía ni fase óptica."""
from argparse import ArgumentParser
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path

import numpy as np

from scripts.window_input import save
from vida_forge import small_channel as sc
from vida_forge.window_policy import constrain, pack, unpack
from vida_forge.windows import image, blocks

BLOCKS = 16384
MEAN = 120
AXES = np.array(((1,-1,0), (1,0,-1), (0,1,-1)), dtype=int)
DETAIL = np.outer(AXES[0], (81,-27,-27,-27))


def originals(axis):
    """Las seis elecciones distintas de dos esquinas positivas del cuadro."""
    result = []
    for ij in combinations(range(4),2):
        sign = np.full(4, -1)
        sign[list(ij)] = 1
        result.append(MEAN+80*np.outer(axis, sign))
    return np.asarray(result)


def encode(x):
    """En cada grupo de 16, codificar los 14 signos o abstenerse de todo el grupo."""
    groups = np.asarray(x, np.int64).reshape(-1,16,3,4)-MEAN
    dots = (groups[:,:14] * DETAIL).sum(axis=(-1,-2))
    decision = dots > 0
    benefit = 2*np.abs(dots).sum(1) - 14*np.square(DETAIL).sum()
    bits = (decision << np.arange(14)).sum(1)
    return np.where(benefit > 0, bits, 1 << 14)


def decode(received, sums):
    require = np.asarray(received)
    if (require.dtype.kind not in "iu" or require.ndim != 1 or (require < 0).any()
            or (require > 3*(1 << 14)+2).any()):
        raise ValueError("Mensaje no asignado")
    # Todo el ensayo se restringe a media 120 y tres errores de lectura posibles.
    y = np.asarray(sums)
    if (y.shape != (16*len(received),3) or y.dtype.kind not in "iu"
            or (y < 479).any() or (y > 481).any()):
        raise ValueError("Lectura fuera de la familia declarada")
    idx = require.astype(np.int64)//3
    signs = 2*((idx[:,None] >> np.arange(14)) & 1)-1
    gate = (idx < (1<<14))[:,None]
    output = np.repeat(np.rint(y.astype(float)/4)[...,None],4,axis=-1).astype(np.int64)
    output.reshape(-1,16,3,4)[:,:14] += (signs*gate)[:,:,None,None]*DETAIL
    return output


def exercise():
    codes = np.arange((1 << 14)+1)
    all_sums = np.full((16*len(codes),3),480,dtype=np.int16)
    # Comprobar cada palabra y cada error del campo de 16 bits.
    for e in (-1,0,1):
        field = 3*codes+1+e
        raw = pack(field,16)
        observed = unpack(raw,(len(codes),),16)
        chosen = decode(observed, all_sums).reshape(-1,16,3,4)
        if not np.all(chosen[:,-2:] == MEAN) or not np.all(chosen[-1] == MEAN):
            raise ArithmeticError("El relleno cambió un color")
        recovered = ((chosen[:-1,:14,0,0] > MEAN) << np.arange(14)).sum(1)
        if not np.array_equal(recovered, codes[:-1]):
            raise ArithmeticError("Signo alterado")
    records = {}
    patterns = [*AXES, np.zeros(3,int)]
    for name, axis in zip(("red_green","red_blue","green_blue","gray"),patterns,strict=True):
        family = originals(axis)
        sse = ((family-MEAN)**2).sum((-1,-2))
        if not np.all(family.sum(-1) == 480) or not np.all(sse == sse[0]):
            raise ArithmeticError("La familia no comparte la suma o el error")
        noise = list(product((-1,0,1), repeat=3))
        for triple in noise:
            y = 480 + np.tile(triple,(2,3,1))
            x = image(family.reshape(2,3,3,4).astype(np.uint8))
            proposal = constrain(sc.repeated(y),y)
            if not np.all(proposal == MEAN) or np.any(sc.choose(x, "multi", True)):
                raise ArithmeticError("El control de intensidad separó un patrón")
        all_blocks = family[np.arange(BLOCKS)%6]
        ids = encode(all_blocks)
        perturbed = 3*ids+1+np.arange(len(ids))%3-1
        raw = pack(perturbed,16)
        if len(raw) != 2048:
            raise ArithmeticError("Longitud de paquete no válida")
        sums = 480 + np.asarray([noise[i%len(noise)] for i in range(BLOCKS)])
        output = decode(unpack(raw,(1024,),16), sums)
        loss = np.square(all_blocks-output).sum(axis=(1,2))
        observed = Fraction(int(loss.sum()), BLOCKS*12)
        avg = Fraction(int(sse[0]),12)
        fixed = avg * Fraction(BLOCKS-1638,BLOCKS)
        active = int(np.count_nonzero(ids < 16384))
        records[name] = dict(orders=6 if name!="gray" else 1, sum_noise_triples=len(noise),
                            first_mse=float(avg), edge_mse=float(fixed), group_mse=float(avg),
                            packets=1024, active=active, abstained=1024-active,
                            proposed_mse=float(observed), mse_fraction=str(observed),
                            reduction_pct=float(100*(1-observed/fixed)) if fixed else None,
                            applied_sse=sorted(set(map(int,loss.reshape(-1,16)[:,:14].ravel()))))
    return dict(scope="known artificial control", data_words=16384, abstention_word=16384,
                data_cases=49152, abstention_cases=3, queried_blocks=14336,
                payload_bytes=2048, fixed_bytes=18633, cases=records)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True)
    save(cli.parse_args().out,exercise())
