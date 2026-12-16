"""Verificación finita de R37 por enumeración, sin usar la fórmula del máximo."""
from itertools import product
import json
import numpy as np

from vida_forge.safe_rounding import alternatives
from vida_forge.windows import WindowSensor


def finite(m):
    sensor = WindowSensor(m, 1, 1)
    cube = np.array(list(product(range(m + 1), repeat=4)), dtype=np.int32)
    loss = np.sum((cube[:, None, :] - cube[None, :, :])**2, -1, dtype=np.int32)
    result = dict(maximum=m, input_pairs=0, tested_triples=0, unique=0,
                  tied=0, common_miss=0, impossible_safe_match=0,
                  hybrid_miss=0, hybrid_avoidable_miss=0)
    for y in range(-1, 4*m + 2):
        allowed = np.abs(cube.sum(-1) - y) <= 1
        valid = loss[:, allowed]
        count = len(cube)
        worst = np.empty((count, count), dtype=np.int32)
        # Línea p, columna q. Dentro de cada ventana se evalúan todos los x.
        for j in range(0, count, 16):
            worst[j:j+16] = (valid[None, :, :] - valid[j:j+16, None, :]).max(-1)
        best = worst.min(1)
        ties = (worst == best[:, None]).sum(1)
        impossible = worst[:, allowed].min(1) > 0
        branch = alternatives(cube, np.full(len(cube), y), sensor=sensor)
        for name, decision in branch.items():
            index = np.ravel_multi_index(decision.values.astype(int).T, (m + 1,)*4)
            found = worst[np.arange(count), index]
            if not np.array_equal(found, decision.worst_change):
                raise ValueError(f"Límite de daño incorrecto en {name}, M={m}, y={y}")
            if not np.array_equal(allowed[index], decision.compatible):
                raise ValueError("Compatibilidad incorrecta")
            if name in ("common", "down") and not np.array_equal(best, found):
                raise ValueError(f"Existe una propuesta mejor que {name}")
            if name != "balanced" and np.any(found > 0):
                raise ValueError(f"Daño positivo en {name}")
        hybrid = ~branch["hybrid"].compatible
        result["input_pairs"] += count
        result["tested_triples"] += count**2 * int(allowed.sum())
        result["unique"] += int((ties == 1).sum())
        result["tied"] += int((ties > 1).sum())
        result["common_miss"] += int((~branch["common"].compatible).sum())
        result["impossible_safe_match"] += int(impossible.sum())
        result["hybrid_miss"] += int(hybrid.sum())
        result["hybrid_avoidable_miss"] += int((hybrid & ~impossible).sum())
    return result


def report():
    rows = [finite(m) for m in range(1, 4)]
    return dict(rows=rows, total={key: sum(row[key] for row in rows)
                                  for key in rows[0] if key != "maximum"})


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
