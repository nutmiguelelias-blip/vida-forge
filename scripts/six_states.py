"""Experimento G33 de seis estados. Solo usa la biblioteca estándar."""
import json
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
from pathlib import Path

PIXELS = range(4)
STATES = tuple(x for x in product((0, 1), repeat=4) if sum(x) == 2)
PRIOR = (1,) * 6
# En orden de lectura, el giro horario lleva (a,b,c,d) a (c,a,d,b).
ROT = tuple(STATES.index((c, a, d, b)) for a, b, c, d in STATES)


def move(w, cut, turn):
    """Pesos enteros proporcionales a la distribución antes de la próxima pregunta."""
    a, b = cut.as_integer_ratio()
    c, d = turn.as_integer_ratio()
    out = [a * d * sum(w)] * 6
    for i, weight in enumerate(w):
        out[i] += 6 * (b - a) * (d - c) * weight
        out[ROT[i]] += 6 * (b - a) * c * weight
    return tuple(out)


def marginals(w):
    return tuple(sum(v * x[j] for v, x in zip(w, STATES)) for j in PIXELS)


def loss(w, estimate=None):
    """Promedia la pérdida bajo w usando la media predicha por estimate."""
    estimate = w if estimate is None else estimate
    n, m = sum(w), sum(estimate)
    num = sum(t * (m - p)**2 + (n - t) * p**2
              for t, p in zip(marginals(w), marginals(estimate)))
    return F(num, 4 * n * m**2)


def record(x):
    return {"fraction": str(x), "value": float(x)}


def solve(t, error, cut=F(0), turn=F(0)):
    if t < 1 or not all(0 <= p <= 1 for p in (error, cut, turn)):
        raise ValueError("Revisa el horizonte y las probabilidades")
    a, b = error.as_integer_ratio()

    @lru_cache(None)
    def branches(w, j):
        # Cada respuesta pesa según su probabilidad, incluso cuando repetimos píxel.
        result = []
        for y in (0, 1):
            u = tuple(v * (b - a if x[j] == y else a) for x, v in zip(STATES, w))
            if sum(u):
                result.append((y, F(sum(u), b * sum(w)), u))
        return tuple(result)

    @lru_cache(None)
    def risk(w, plan):
        j = plan[0]
        return sum(p * (loss(u) if len(plan) == 1 else
                        risk(move(u, cut, turn), plan[1:]))
                   for _, p, u in branches(w, j))

    @lru_cache(None)
    def tree(w, left, greedy):
        def expected(j):
            return sum(p * (loss(u) if left == 1 else
                            tree(move(u, cut, turn), left - 1, greedy)[0])
                       for _, p, u in branches(w, j))

        if greedy and left > 1:
            j = min(PIXELS, key=lambda k: risk(w, (k,)))
            return expected(j), j
        return min((expected(j), j) for j in PIXELS)

    plans = {plan: risk(PRIOR, plan) for plan in product(PIXELS, repeat=t)}
    fixed = min(plans, key=plans.get)
    optimum, _ = tree(PRIOR, t, False)
    risks = {
        "fixed": plans[fixed],
        "adaptive": optimum,
        "greedy": tree(PRIOR, t, True)[0],
        "repeat_first": plans[(0,) * t],
        "uniform_random": sum(plans.values()) / len(plans),
    }

    # Dos controles sobre idénticas preguntas fijas. Solo cambia la reconstrucción.
    if cut or turn:
        def wrong(w, belief, plan, reset):
            assumed = {y: v for y, _, v in branches(belief, plan[0])}
            total = F(0)
            for y, p, u in branches(w, plan[0]):
                v = assumed[y]
                total += p * (loss(u, v) if len(plan) == 1 else
                              wrong(move(u, cut, turn), PRIOR if reset else v,
                                    plan[1:], reset))
            return total

        if 0 < error < 1:
            risks["fixed_ignore_motion"] = wrong(PRIOR, PRIOR, fixed, False)
            risks["fixed_reset"] = wrong(PRIOR, PRIOR, fixed, True)

    def strategy(w, left):
        j = tree(w, left, False)[1]
        node = {"pixel": j}
        if left > 1:
            node["after"] = {str(y): strategy(move(u, cut, turn), left - 1)
                             for y, _, u in branches(w, j)}
        return node

    best = plans[fixed]
    return {
        "T": t, "error": str(error), "cut": str(cut), "turn_if_no_cut": str(turn),
        "fixed_plans": len(plans), "best_fixed": fixed,
        "tied_best_fixed": sum(v == best for v in plans.values()),
        "policy": strategy(PRIOR, t),
        "risk": {k: record(v) for k, v in risks.items()},
        "absolute_drop": record(best - optimum),
        "relative_drop_percent": record(100 * (best - optimum) / best) if best else None,
        "cost_per_path": {"measurements": t, "latency_steps": t,
                          "answer_bits": t, "address_bits_shared": 0,
                          "address_bits_explicit": 2*t, "total_bits_explicit": 3*t}
    }


def main():
    cases = [solve(t, F(1, 6)) for t in range(1, 5)]
    cases.extend([solve(4, F(1, 10)), solve(3, F(1, 6), F(1, 10)),
                  solve(3, F(1, 6), F(1)), solve(4, F(1, 6), F(0), F(1)),
                  solve(4, F(1, 6), F(1, 10), F(1, 2))])
    data = {"states": STATES, "cases": cases,
            "method": "Exact finite-horizon Bellman / Bellman exacto de horizonte finito",
            "limits": "Synthetic terminal MSE only / Solo ECM final sintético. "
                      "No photons or video / Sin fotones ni vídeo."}
    path = Path(__file__).resolve().parents[1] / "results/sequence/six.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode())
    for case in cases:
        print(case["T"], case["error"], case["cut"], case["turn_if_no_cut"],
              {k: round(v["value"], 8) for k, v in case["risk"].items()},
              case["relative_drop_percent"])


if __name__ == "__main__":
    main()
