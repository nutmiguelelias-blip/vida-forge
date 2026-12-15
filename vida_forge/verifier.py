"""Verificador empírico con restricciones físicas y calibración separada."""
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.ndimage import uniform_filter

from .correct import select_candidates, correct_local
from .learn import CAL_COUNT, CAL_SEED, load_pair, proposals, synthetic_cases
from .restore import KINDS, forward


BINS = (0.002, 0.008, 0.02, 0.04, 0.08, 0.15, 0.30)
LEVELS = len(BINS)+1
PER_KIND = 2*LEVELS**2
LABELS = ("simple", "weak", "classic", "strong", "plain", "guard")
CHOICES = (2, 0, 1, 3)
PUBLIC = ("A", "B", "C", "D0", "D", "E")


def groups(xs, params):
    """Regiones según detalle visible, desacuerdo e información ausente o saturada."""
    y = xs[2].mean(-1)
    local = uniform_filter(np.abs(y-uniform_filter(y, 3)), 5)
    spread = uniform_filter(np.ptp(xs[:4], 0).mean(-1), 3)
    lost = np.zeros_like(y, dtype=int)
    kind = params["kind"]
    if kind == "missing":
        top, left, bottom, right = params["rect"]
        lost[top:bottom, left:right] = 1
    elif kind == "exposure":
        lost = (xs[0] >= 1).any(-1).astype(int)
    return (KINDS.index(kind)*PER_KIND + lost*LEVELS**2 +
            np.digitize(local, BINS)*LEVELS + np.digitize(spread, BINS))


def ambiguity_floor(observation, params):
    """Cota minimax por píxel para las pérdidas de información con inversa acotable.

    Devuelve None si no se implementó un certificado para este operador.
    El intervalo se obtiene sobre RGB continuo en [0,1], sin un prior natural.
    """
    kind = params["kind"]
    if kind == "down2":
        # Si la suma de cuatro números está fijada, los otros tres suman entre 0 y 3.
        width = np.minimum(1, 4*observation)-np.maximum(0, 4*observation-3)
        return (width.mean(-1)/2).repeat(2, 0).repeat(2, 1)
    if kind == "missing":
        radius = np.zeros(observation.shape[:2], np.float32)
        top, left, bottom, right = params["rect"]
        radius[top:bottom, left:right] = 0.5
        return radius
    if kind == "exposure":
        return (observation >= 1).mean(-1)*(1-1/params["gain"])/2
    return None


def fit_table(directory, *, count=CAL_COUNT, size=128):
    """Guarda medias por grupo, regularizadas con 64 pseudoobservaciones por operador."""
    start = perf_counter()
    models = load_pair(directory)
    m = len(KINDS)*PER_KIND
    totals = np.zeros((m, len(LABELS), 2), dtype=np.float64)
    population = np.zeros(m)
    for ref, obs, p in synthetic_cases(CAL_SEED, count, size):
        xs = proposals(obs, p, models)
        z = groups(xs, p).ravel()
        population += np.bincount(z, minlength=m)
        for j, image in enumerate(xs):
            err = np.abs(image.astype(np.float64)-ref).mean(-1).ravel()
            totals[:, j, 0] += np.bincount(z, weights=err, minlength=m)
            totals[:, j, 1] += np.bincount(z, weights=err > .1, minlength=m)
    operators = totals.reshape(len(KINDS), PER_KIND, len(LABELS), 2).sum(1)
    sizes = population.reshape(len(KINDS), PER_KIND).sum(1)
    prior = (operators/sizes[:, None, None]).repeat(PER_KIND, axis=0)
    table = (totals + 64*prior)/(population[:, None, None]+64)
    target = Path(directory)/"calibration.npz"
    with target.with_suffix(".tmp").open("wb") as handle:
        np.savez(handle, table=table.astype(np.float32), population=population)
    target.with_suffix(".tmp").replace(target)
    return dict(seconds=perf_counter()-start, scenes=count, seed=CAL_SEED, size=size,
                observed_groups=int((population > 0).sum()), all_groups=m)


@dataclass
class Prediction:
    image: np.ndarray
    uncertainty: np.ndarray


def _chosen(image, xs):
    """Reconoce qué experto aportó el píxel, dando preferencia al clásico en empates."""
    indices = np.full(image.shape[:2], -1, dtype=np.int16)
    for j in reversed(CHOICES):
        indices[np.all(image == xs[j], axis=2)] = j
    if indices.min() < 0:
        raise ValueError("Píxel ajeno al banco de propuestas")
    return indices


def _gather(values, indices):
    return np.take_along_axis(values, indices[None], axis=0)[0]


# Límite admisible para el error absoluto medio al repetir la medición.
CAP = dict(noise=.05, jpeg=.02, down2=.025, blur=.004, motion=.004,
           distort=.03, exposure=1.e-6, missing=1.e-6)


class Verifier:
    def __init__(self, directory):
        self.models = load_pair(directory)
        with np.load(Path(directory)/"calibration.npz", allow_pickle=False) as f:
            self.table = f["table"]
        if (self.table.shape != (PER_KIND*len(KINDS), len(LABELS), 2)
                or not np.isfinite(self.table).all() or self.table.min() < 0 or self.table.max() > 1):
            raise ValueError("Tabla de calibración incorrecta")

    def predict(self, obs, p):
        """Solo acepta la medición y los metadatos físicos. No recibe el original."""
        begin = perf_counter()
        xs = proposals(obs, p, self.models)
        bins = groups(xs, p)
        estimates = self.table[bins].transpose(2, 0, 1, 3)
        error, risk = estimates[..., 0], estimates[..., 1]
        shared = perf_counter()-begin
        cap = CAP[p["kind"]]

        def measure(candidate):
            j = _chosen(candidate, xs)
            mismatch = float(np.abs(forward(candidate, p)-obs).mean())
            return dict(expected_mae=float(_gather(error, j).mean()),
                        violation=max(0., mismatch-cap))

        def choose(active, step):
            # Si una zona no promete una mejora, se conserva.
            current = _gather(error, _chosen(active, xs))
            return (current - error[order[step-1]]) > .0005

        def propose(active, mask, step):
            return xs[order[step-1]]

        t0 = perf_counter()
        b = select_candidates(xs[2], [xs[j] for j in CHOICES[1:]], measure,
                              primary="expected_mae", budget=3, min_gain=1.e-6)
        tb = perf_counter()-t0
        t0 = perf_counter()
        # Las tres primeras oportunidades de corrección se ordenan por ganancia local estimada.
        order = sorted(CHOICES[1:], key=lambda j: -float(np.maximum(0., error[2]-error[j]).sum()))
        valid = [j for j in order if np.any(error[2]-error[j] > .0005)]
        order = valid
        c = correct_local(xs[2], choose, propose, measure, primary="expected_mae",
                          budget=len(order), patience=2, min_gain=1.e-6)
        tc = perf_counter()-t0
        results = {k: Prediction(xs[j], risk[j]) for k, j in
                   (("A", 0), ("E", 2), ("D0", 4), ("D", 5))}
        for label, result in [("B", b), ("C", c)]:
            results[label] = Prediction(result.image, _gather(risk, _chosen(result.image, xs)))
        info = dict(shared_seconds=shared, global_seconds=tb, local_seconds=tc,
                    global_index=CHOICES[b.best_index], order=order,
                    global_history=b.history, local_history=c.history, local_stop=c.reason)
        return results, info
