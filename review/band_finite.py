"""R38. Control por fuerza bruta de todas las salidas y originales compatibles."""
from itertools import product, combinations_with_replacement
import json
import numpy as np

from vida_forge.safe_band import inside_band
from vida_forge.safe_rounding import alternatives
from vida_forge.windows import WindowSensor


def exhaustive(m):
    levels = range(m + 1)
    sensor = WindowSensor(m, 1, 1)
    # La pérdida es invariante frente a una permutación simultánea. Solo se
    # ordena la propuesta. En el original y la corrección se conservan todos los órdenes.
    p = np.array(list(combinations_with_replacement(levels, 4)), dtype=np.int32)
    cube = np.array(list(product(levels, repeat=4)), dtype=np.int32)
    result = dict(maximum=m, inputs=0, triples=0, impossible=0,
                  feasible=0, missed_by_hybrid=0, wrong_optimum=0, wrong_decision=0)
    for y in range(-1, 4*m + 2):
        rows = np.full(len(p), y, dtype=np.int64)
        available = np.abs(cube.sum(-1) - y) <= 1
        x = cube[available]
        score = lambda t: ((t[:, None, :]-x[None, :, :])**2).sum(-1, dtype=np.int32)
        baseline = score(p)
        cost = score(x)
        actual = inside_band(p, rows, sensor=sensor)
        hybrid = alternatives(p, rows, sensor=sensor)["hybrid"]
        best = np.zeros(len(p), dtype=np.int32)
        for j in range(0, len(p), 8):
            # Ejes de la diferencia de errores: p, nueva salida, verdad.
            regret = cost[None, :, :] - baseline[j:j+8, None, :]
            best[j:j+8] = regret.max(-1).min(-1)
        forced = actual.forced
        prud = actual.prudent
        forced_worst = (score(forced.values.astype(np.int32)) - baseline).max(-1)
        safe_worst = (score(prud.values.astype(np.int32)) - baseline).max(-1)
        match = lambda q: np.abs(q.astype(int).sum(-1)-y) <= 1
        if not match(forced.values).all() or int(forced.values.max()) > m:
            raise ValueError("La salida no era compatible")
        failures = (forced_worst != best) | (best != forced.worst_change)
        errors = ((safe_worst != prud.worst_change) | (safe_worst > 0) |
                  (match(prud.values) != (best <= 0)) | (actual.feasible != (best <= 0)))
        result["inputs"] += len(p)
        result["triples"] += len(p) * len(x)**2
        result["wrong_optimum"] += int(failures.sum())
        result["wrong_decision"] += int(errors.sum())
        result["impossible"] += int((best > 0).sum())
        result["feasible"] += int((best <= 0).sum())
        result["missed_by_hybrid"] += int((~match(hybrid.values) & (best <= 0)).sum())
    return result


def report():
    rows = [exhaustive(m) for m in range(1, 7)]
    return dict(rows=rows, total={key: sum(row[key] for row in rows)
                                  for key in rows[0] if key != "maximum"})


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
