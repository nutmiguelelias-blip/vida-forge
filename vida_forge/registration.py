"""Alineación local por bits piloto. Las 144 celdas interiores quedan fuera del ajuste."""
from math import comb
import numpy as np
from scipy.ndimage import uniform_filter

from .restore import _rgb


def pilot_mask():
    mask = np.ones((16,16), dtype=bool)
    mask[2:-2,2:-2] = False
    return mask


def lattice(origin, pitch, length):
    trials = []
    for step in np.linspace(.75*pitch,1.25*pitch,13):
        for delta in range(-int(4*pitch),int(4*pitch)+1,2):
            centers = np.rint(origin+delta+(np.arange(16)+.5)*step-.5).astype(int)
            if 1 <= centers.min() and centers.max() < length-1:
                trials.append((abs(delta)+8*abs(step-pitch), origin+delta, float(step), centers))
    trials.sort(key=lambda row:row[0])
    if not trials:
        raise ValueError("No hay una cuadrícula válida dentro del fotograma")
    return trials


def register_pilots(photo, pilots, x0, y0, pitch):
    """El buscador solo admite los 112 bits públicos de las dos filas y columnas de borde."""
    _rgb(photo)
    pilots = np.asarray(pilots)
    mask = pilot_mask()
    if pilots.shape != (int(mask.sum()),) or not np.isin(pilots, [0,1]).all():
        raise ValueError("Se necesitan exactamente 112 bits piloto")
    if not (4 <= pitch <= 16):
        raise ValueError("Se esperan de 4 a 16 píxeles por celda")
    observed = uniform_filter(photo.mean(2),3) < .5
    yy, xx = np.nonzero(mask)
    xs = lattice(x0, pitch, observed.shape[1])
    ys = lattice(y0, pitch, observed.shape[0])
    cols = np.stack([r[3][xx] for r in xs])
    rows = np.stack([r[3][yy] for r in ys])
    xcost = np.asarray([r[0] for r in xs])
    ycost = np.asarray([r[0] for r in ys])
    best = None
    # Limitar memoria. Todas las opciones quedan fijadas por el tamaño nominal de la carta.
    for start in range(0,len(ys),24):
        sampled = observed[rows[start:start+24,None,:],cols[None,:,:]]
        errors = (sampled != pilots).sum(-1)
        minimum = errors.min()
        candidates = np.argwhere(errors == minimum)
        cost = xcost[candidates[:,1]]+ycost[start+candidates[:,0]]
        a,b = candidates[np.argmin(cost)].tolist()
        score = (int(minimum),float(cost.min()),start+a,b)
        if best is None or score < best:
            best = score
    e, _, j, i = best
    y, x = ys[j], xs[i]
    total = len(xs)*len(ys)
    bound = min(1.,total*sum(comb(len(pilots),k) for k in range(e+1))/2**len(pilots))
    record = dict(pilot_errors=e, pilots=len(pilots), searched=total,
                  null_union_bound=bound, accepted=bool(bound < .001),
                  x=x[1], y=y[1], pitch_x=x[2], pitch_y=y[2])
    return record, observed[np.ix_(y[3],x[3])]


def assess_lattice(photo, gold, x0, y0, pitch):
    """Puntúa solo las celdas sin usar al alinear. La cota supone pilotos iid bajo H0."""
    mask = pilot_mask()
    record, recovered = register_pilots(photo, np.asarray(gold)[mask], x0, y0, pitch)
    sampled = uniform_filter(photo.mean(2),3) < .5
    offsets = np.rint((np.arange(16)+.5)*pitch-.5).astype(int)
    raw = sampled[np.ix_(y0+offsets, x0+offsets)]
    record.update(held_out_cells=int((~mask).sum()),
                  initial_wrong=int((raw[~mask] != gold[~mask]).sum()),
                  aligned_wrong=int((recovered[~mask] != gold[~mask]).sum()) if record["accepted"] else None)
    return record
