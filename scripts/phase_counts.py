"""G33. Conteos ideales por bloque sin datos externos."""
import json
from fractions import Fraction
from itertools import combinations
from math import comb, cos, exp, fsum, pi
from pathlib import Path

BLOCKS = 16384
PACKETS = BLOCKS // 16
ASKED = 14 * PACKETS
CUTOFF = 128


def squared_errors():
    # Se enumeran los seis órdenes de dos A y dos B.
    errors = set()
    for a in combinations(range(4), 2):
        signs = [1 if i in a else -1 for i in range(4)]
        errors.add(tuple(
            2 * sum((80 * s - decision * signs[0] * d) ** 2
                    for s, d in zip(signs, (81, -27, -27, -27)))
            for decision in (0, 1, -1)
        ))
    assert len(errors) == 1
    return errors.pop()


BASE, GOOD, BAD = squared_errors()
CONTROL = (BLOCKS - 1638) * BASE
ZERO_ERROR = (BLOCKS - ASKED) * BASE + ASKED * GOOD
SLOPE = ASKED * (BAD - GOOD)
LIMIT = (Fraction(4, 5) * CONTROL - ZERO_ERROR) / SLOPE


def poisson(mu):
    mass = exp(-mu)
    yield mass
    for i in range(1, CUTOFF + 1):
        mass *= mu / i
        yield mass


def conditional(total, p):
    # Dado el total, el contador correcto recibe una binomial.
    wrong, ties = [], []
    for n, mass in enumerate(poisson(total)):
        for k in range(n // 2 + 1):
            prob = mass * comb(n, k) * p ** k * (1 - p) ** (n - k)
            (ties if 2 * k == n else wrong).append(prob)
    tie = fsum(ties)
    return fsum(wrong) + tie / 2, tie


def independent(plus, minus):
    # Suma de los productos con el contador incorrecto mayor.
    a = list(poisson(plus))
    b = list(poisson(minus))
    tie = fsum(x * y for x, y in zip(a, b))
    return fsum(y * fsum(a[:i]) for i, y in enumerate(b)) + tie / 2, tie


def measure(incident, visibility, delta=0, efficiency=1, background=0):
    if not (0 <= visibility <= 1 and 0 <= efficiency <= 1
            and incident >= 0 and background >= 0):
        raise ValueError("Parámetros físicos inválidos")
    signal = incident * efficiency
    total = signal + background
    if total > 40:
        raise ValueError("La cota exige una media total de hasta 40")
    diff = signal * visibility * cos(delta)
    q, tie = independent((total + diff) / 2, (total - diff) / 2)
    q2, tie2 = conditional(total, (1 + diff / total) / 2 if total else 0.5)
    gap = max(abs(q - q2), abs(tie - tie2))
    if gap > 1e-12:
        raise ArithmeticError(gap)
    sse = ZERO_ERROR + q * SLOPE
    return dict(incident=incident, visibility=visibility, delta_rad=delta,
                efficiency=efficiency, background_total=background,
                incident_all=incident * ASKED, signal_all=signal * ASKED,
                counts_all=total * ASKED, tie=tie, ties_expected=tie * ASKED,
                q=q, mse=sse / (12 * BLOCKS), gain_percent=100 * (1 - sse / CONTROL),
                gap=gap)


def sweep(v, **kwargs):
    rows = []
    for lam in range(41):
        row = measure(lam, v, **kwargs)
        rows.append(row)
        if row["q"] <= LIMIT:
            return dict(first=lam, sweep=rows)
    raise ArithmeticError("No se cruzó el umbral")


def report():
    controls = dict(dark=measure(0, 1), no_contrast=measure(11, 0),
                    quadrature=measure(11, 1, pi / 2),
                    reversed=measure(11, 1, pi),
                    aligned=measure(11, 1), classical=measure(11, 2 / 3),
                    loss=measure(11, .8, efficiency=.5),
                    offset=measure(11, .8, pi / 3),
                    noisy=measure(11, .8, background=2))
    # La fase oculta es 0 o pi con igual probabilidad por consulta.
    unknown = {k: (controls["aligned"][k] + controls["reversed"][k]) / 2
               for k in ("q", "tie", "gain_percent", "mse")}
    scans = dict(ideal=sweep(1), v80=sweep(.8), v50=sweep(.5),
                 classical=sweep(2 / 3), loss=sweep(.8, efficiency=.5),
                 offset=sweep(.8, delta=pi / 3), noisy=sweep(.8, background=2))
    return dict(blocks=BLOCKS, asked=ASKED, packets=PACKETS,
                raw_bits=16 * PACKETS, sign_bits=ASKED,
                errors=[BASE, GOOD, BAD], control_mse=CONTROL / (BLOCKS * 12),
                q_limit=str(LIMIT), cutoff=CUTOFF, controls_at_11_except_dark=controls,
                unknown_phase_at_11=unknown, scans=scans)


if __name__ == "__main__":
    path = Path(__file__).resolve().parents[1] / "results/sequence/phase.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    data = report()
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf8", newline="\n")
    for label, scan in data["scans"].items():
        last = scan["sweep"][-1]
        print(label, scan["first"], last["q"], last["tie"], last["gain_percent"])
