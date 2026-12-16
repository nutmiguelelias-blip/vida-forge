"""Cotejo local de los pilotos G28. No lee imágenes ni requiere modelos.

Uso desde la raíz del repositorio
    python scripts/channel/comprobar.py
    python scripts/channel/comprobar.py --intervalos
"""

from argparse import ArgumentParser
from collections import Counter
import csv
from fractions import Fraction
from itertools import product
import json
from math import isclose
from pathlib import Path

BASE = Path(__file__).resolve().parents[2] / "results/channel"
ESTADOS = (0, 1, 2)


def compatibles(historia, demora):
    """Estados que admite algún patrón con dos ciclos visibles y hasta un error."""
    if demora not in (1, 2, 3, 4) or not historia or any(v not in ESTADOS for v in historia):
        raise ValueError("Usa estados 0, 1 o 2 y una demora de 1 a 4")
    w = historia[-16:]
    n = len(w)
    posibles = set()
    for periodo in range(1, n // 2 + 1):
        destino = (n - 1 + demora) % periodo
        # En las demás posiciones repetidas conviene dejar el símbolo más frecuente.
        grupos = [Counter(w[i::periodo]) for i in range(periodo)]
        libres = sum(
            sum(g.values()) - max(g.values()) for i, g in enumerate(grupos) if i != destino
        )
        for estado in ESTADOS:
            g = grupos[destino]
            if libres + sum(g.values()) - g[estado] <= 1:
                posibles.add(estado)
    return tuple(sorted(posibles))


def enumerar(w, d):
    posibles = set()
    w = w[-16:]
    for k in range(1, len(w) // 2 + 1):
        for patron in product(ESTADOS, repeat=k):
            if sum(v != patron[i % k] for i, v in enumerate(w)) <= 1:
                posibles.add(patron[(len(w) + d - 1) % k])
    return tuple(sorted(posibles))


def repeticiones(k):
    return 30 if k.endswith("30") else 20 if k.endswith("20") else 1


def tasa(a, g):
    """100 veces uno menos la razón entre las sumas emparejadas."""
    return 100 * (1 - Fraction(sum(a)) / sum(g))


def contrastes(rows, metodo, rival):
    a, b = [[Fraction(r[k], repeticiones(k)) for r in rows] for k in (metodo, rival)]
    ref = sum(r["G"] for r in rows)
    if not ref or not sum(b):
        raise ValueError("Denominador vacío")
    return dict(
        puntos=float(100 * (sum(b) - sum(a)) / ref),
        relativo=float(tasa(a, b)),
        gana=sum(x < y for x, y in zip(a, b)),
        empata=sum(x == y for x, y in zip(a, b)),
        pierde=sum(x > y for x, y in zip(a, b)),
    )


def leer(base=BASE):
    with (base / "pilots.csv").open(encoding="utf8", newline="") as f:
        rows = [
            {k: v if k in ("id", "group") else int(v) for k, v in r.items()}
            for r in csv.DictReader(f)
        ]
    datos = json.loads((base / "futures.json").read_bytes())
    return rows, datos


def exigir(hecho, mensaje):
    if not hecho:
        raise ValueError(mensaje)


def cotejar(rows, datos):
    exigir(len(rows) == len({r["id"] for r in rows}) == 16, "Se requieren 16 escenas distintas")
    exigir(
        Counter(r["group"] for r in rows) == {"gb82": 8, "bowl": 4, "seashell": 4},
        "Estratos incorrectos",
    )
    exigir(
        [r["G"] for r in rows] == datos["G"] and sum(datos["G"]) == 493129281,
        "Difieren los controles G",
    )
    exigir(
        all(v >= 0 for r in rows for k, v in r.items() if k not in ("id", "group")),
        "Error negativo",
    )
    informe = datos["constant"]
    for k, vec in informe["sse"].items():
        campo = "futures_" + k + "30"
        exigir([r[campo] for r in rows] == vec, "Fila incoherente para " + k)
        exacta = contrastes(rows, campo, "G")["puntos"]
        exigir(isclose(exacta, informe["R"][k], abs_tol=1.0e-9), k)
    exigir(len(datos["time"]) == 16, "Falta un régimen o una demora")
    for etiqueta, z in datos["time"].items():
        n = z["decisions"]
        exigir(n == 32 * (24 - int(etiqueta[-1])) and z["n"] == 768, etiqueta)
        exigir(isclose(1 - z["excluded"] / n, z["coverage"]), etiqueta)
        for k, errores in z["groupSSE"].items():
            exigir(
                isclose(float(tasa(errores, z["groupG"])), z["R"][k], abs_tol=1e-9), etiqueta + k
            )
        for k, matriz in z["groupRisk"].items():
            estados = [sum(v) / (n * 393216) for v in zip(*matriz)]
            exigir(len(estados) == 3 and len(matriz) == 8, etiqueta)
            exigir(isclose(max(estados), z["risk"][k]["worst"], abs_tol=1.0e-9), etiqueta + k)
    return {k: contrastes(rows, k, "G")["puntos"] for k in rows[0] if k not in ("id", "group")}


def intervalos(rows, datos):
    import numpy as np

    rng = np.random.default_rng(417)
    w = np.zeros((50000, len(rows)), dtype=np.int64)
    for grupo in ("gb82", "bowl", "seashell"):
        indices = [i for i, r in enumerate(rows) if r["group"] == grupo]
        n = len(indices)
        w[:, indices] = rng.multinomial(n, [1 / n] * n, size=len(w))
    cotas = datos["constant"]["ci"]
    for nombre, esperado in cotas.items():
        metodo, control = nombre.split("-")

        def total(k):
            etiqueta = "G" if k == "G" else "futures_" + k + "30"
            return w @ np.array([r[etiqueta] for r in rows], np.int64) * (30 if k == "G" else 1)

        puntos = 100 * (total(control) - total(metodo)) / total("G")
        calc = np.percentile(puntos, [1.25, 2.5, 97.5, 98.75])
        exigir(np.allclose([*calc, puntos.std(ddof=1)], esperado, atol=1.0e-8, rtol=0), nombre)
        print(nombre, "IC95", *calc[[1, 2]].round(6), "IC97.5", *calc[[0, 3]].round(6))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--intervalos", action="store_true")
    parser.add_argument("--todos", action="store_true")
    args = parser.parse_args()
    rows, datos = leer()
    r = cotejar(rows, datos)
    print(
        len(rows),
        "escenas",
        len(r),
        "series",
        len(datos["time"]),
        "combinaciones de régimen y demora",
    )
    principales = ["futures_min30", "futures_minNet30", "futures_keepNet30", "futures_freeNet30"]
    for k in r if args.todos else principales:
        print(k, "%.6f" % r[k])
    for k in (principales[0], *principales[2:]):
        print("minNet frente a", k, contrastes(rows, principales[1], k))
    for d in [1, 2]:
        print("0100", d, compatibles((0, 1, 0, 0), d))
    if args.intervalos:
        intervalos(rows, datos)
    print("OK")


if __name__ == "__main__":
    main()
