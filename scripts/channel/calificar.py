"""Juez del ensayo. Los predictores reciben solo historial, demora y tabla de ajuste."""

from pathlib import Path
import hashlib, itertools, json
from functools import lru_cache
import numpy as np
import sys

if len(sys.argv) != 2:
    raise SystemExit("Indica el directorio externo creado por medir.py")
M = Path(sys.argv[1]).resolve()
if M.is_relative_to(Path(__file__).resolve().parents[2]):
    raise ValueError("Se requiere el directorio externo.")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


assert sha(M / "ajuste.json") == (M / "ajuste.json.sha256").read_text().split()[0]
cfg = json.loads((M / "ajuste.json").read_bytes())
for i in (0, 1):
    u = cfg[str(bool(i))]
    assert set(u["train"]).isdisjoint(u["test"]) and sorted(u["test"] + u["train"]) == list(
        range(16)
    )
    assert sha(M / ("params-%d.npz" % i)) == u["sha"]
with np.load(M / "banco.npz", allow_pickle=False) as f:
    G, Y, H = [f[k] for k in ("G", "Y", "H")]
assert Y.shape == (16, 3, 78, 6) and H.shape == (16, 78, 3)
all3 = (0, 1, 2)


# Carbon: minimizar discrepancias dentro de cada clase de residuo, forzando el extremo.
@lru_cache(None)
def candidates(w, d):
    n = len(w)
    found = set()
    for k in range(1, min(8, n // 2) + 1):
        j = (n - 1 + d) % k
        cost = sum(len(w[i::k]) - max(w[i::k].count(v) for v in all3) for i in range(k) if i != j)
        if cost <= 1:
            r = w[j::k]
            for v in all3:
                if cost + len(r) - r.count(v) <= 1:
                    found.add(v)
    return tuple(sorted(found))


def point(w, d):
    if len(w) < 2:
        return w[-1]
    n = len(w)
    m, k = min(
        (k + 2 * sum(a != b for a, b in zip(w[k:], w[:-k])), k)
        for k in range(1, min(8, n // 2) + 1)
    )
    return w[-1] if 2 * (m - k) > n - k else w[-k + (d - 1) % k]


def robust(cost, states):
    # Resuelve el juego finito para una acción pura.
    return min(all3, key=lambda a: (max(cost[a][s] for s in states), sum(cost[a]), a))


rules = ("keep", "point", "min", "all", "regret")


def policy(history, d, L, E, kind):
    w = tuple(history)
    if kind == "keep":
        return w[-1]
    if kind == "point":
        return point(w, d)
    if kind == "all":
        return robust(L, all3)
    possible = candidates(w[-16:], d) or all3
    return robust(E if kind == "regret" else L, possible)


def channel(trace, reverse, d, L, E, kind):
    # El canal revela la observación correspondiente a la transmisión ya elegida.
    sent = np.ones(len(trace) + d, int)
    obs = []
    dec = []
    for t in range(len(trace)):
        profile = sent[t]
        obs.append(int(trace[t, profile, 4]))
        req = policy(obs, d, L, E, kind)
        sent[t + d] = reverse[t, req]
        dec.append(req)
    assert (sent[:d] == 1).all() and (sent[d:] == reverse[np.arange(len(trace)), dec]).all()
    return sent[: len(trace)], obs, dec


def brute(w, d):
    n = len(w)
    f = set()
    for k in range(1, min(8, n // 2) + 1):
        for a in itertools.product(all3, repeat=k):
            if sum(z != a[i % k] for i, z in enumerate(w)) <= 1:
                f.add(a[(n - 1 + d) % k])
    return tuple(sorted(f))


def controls():
    total = 0
    for n in range(1, 9):
        for w in itertools.product(all3, repeat=n):
            for d in range(1, 5):
                assert brute(w, d) == candidates(w, d)
                total += 1
    rng = np.random.default_rng(716349)
    for _ in range(40):
        n = int(rng.integers(9, 17))
        w = tuple(rng.integers(0, 3, n))
        for d in range(1, 5):
            assert brute(w, d) == candidates(w, d)
            total += 1
    assert candidates((0, 1, 0, 0), 1) == (0,) and candidates((0, 1, 0, 0), 2) == (0, 1)
    L = np.array([[1, 4, 9], [3, 2, 6], [5, 3, 4]])
    assert robust(L, (0, 2)) == 2 and robust(L - L.min(0), (0, 2)) == 1
    count = 0
    for element in cfg.values():
        C = np.array(element["cost"])
        for J in [C, C - C.min(0)]:
            for m0 in range(1, 8):
                states = [i for i in all3 if m0 & (1 << i)]
                a = robust(J, states)
                assert J[a, states].max() == J[:, states].max(1).min()
                count += 1
    # Futuro adulterado y pérdidas de examen permutadas: no deben alterar el prefijo.
    comparisons = 0
    for d in range(1, 5):
        a = rng.integers(0, 3, (24, 3, 6))
        b = rng.integers(0, 3, (24, 3))
        for k in rules:
            s = channel(a, b, d, L, L - L.min(0), k)
            for cut in range(1, 24):
                u = a.copy()
                v = b.copy()
                u[cut:] = 2 - u[cut:]
                v[cut:] = 2 - v[cut:]
                u[:, :, :4] += 147
                t = channel(u, v, d, L, L - L.min(0), k)
                assert np.array_equal(s[0][: cut + d], t[0][: cut + d]) and s[2][:cut] == t[2][:cut]
                comparisons += 1
    for parity in (512, 1024, 2816):
        data = 16384 - 32 - parity
        assert data + parity + 16 + 16 == 16384 and data + 32 + parity == 16384
    return [total, count, comparisons]


def ci(z, unit):
    rg = np.random.default_rng(417)
    z = np.asarray(z)
    if unit == "photo":
        out = np.zeros((50000, z.shape[1]))
        for ix in [cfg["False"]["test"], [0, 1, 5, 7], [3, 4, 11, 14]]:
            n = len(ix)
            out += rg.multinomial(n, np.ones(n) / n, len(out)) @ z[ix]
    else:
        out = rg.multinomial(8, np.ones(8) / 8, 50000) @ z
    return out


def interval(values):
    return [*np.percentile(values, [1.25, 2.5, 97.5, 98.75]), float(values.std(ddof=1))]


def rate(table, g):
    return {k: 100 * (1 - v.sum() / g.sum()) for k, v in table.items()}


def constant():
    row = {
        k: np.zeros(16, np.int64)
        for k in ("min", "point", "keep", "all", "regret", "minNet", "keepNet", "free", "freeNet")
    }
    observed = 0
    changes = 0
    miss = 0
    headers = 0
    returns = 0
    for u in cfg.values():
        ids = u["test"]
        C = np.array(u["cost"])
        E = C - C.min(0)
        for j in range(24, 54):
            a = Y[ids, :, j, :]
            h = H[ids, j]
            for k in rules:
                tx, o, rep = channel(a, h, 1, C, E, k)
                values = a[np.arange(8), tx]
                row[k][ids] += values[:, 0]
                if k in ["min", "keep"]:
                    row[k + "Net"][ids] += values[:, 1]
                if k == "min":
                    observed += 8
                    changes += int((tx != 1).sum())
                    headers += int((tx != values[:, 5]).sum())
                    returns += int((h[np.arange(8), rep] != rep).sum())
                    miss += int(np.sum(np.array(o) != 1))
            row["free"][ids] += a[:, 1, 2]
            row["freeNet"][ids] += a[:, 1, 3]
    g = 30 * G
    Z = ci(np.stack([g, *row.values()], 1), "photo")
    T = dict(zip(row, Z[:, 1:].T))
    bands = {}
    for a, b in [
        ("minNet", "G"),
        ("min", "G"),
        ("minNet", "keepNet"),
        ("minNet", "min"),
        ("min", "keep"),
        ("minNet", "freeNet"),
        ("min", "free"),
    ]:
        bands[a + "-" + b] = interval(100 * ((Z[:, 0] if b == "G" else T[b]) - T[a]) / Z[:, 0])
    return dict(
        R=rate(row, g),
        ci=bands,
        budget=[observed, changes, miss, headers, returns],
        sse={k: m.tolist() for k, m in row.items()},
    )


def temporal(regime, d):
    sums = {k: np.zeros(8, np.int64) for k in rules + ("low", "mid", "high", "oracle")}
    ref = np.zeros(8, np.int64)
    risk = {k: np.zeros((8, 3), np.int64) for k in rules}
    perimg = {k: 0 for k in rules}
    peak = perimg.copy()
    reg = perimg.copy()
    n = 0
    used = 0
    count = np.zeros(4, int)
    excluded = 0
    pointOK = 0
    empty = 0
    actual = np.zeros((3, 3), int)
    riskcount = 0
    miss = 0
    headers = 0
    replies = 0
    for j in range(8):
        for fold, i in enumerate([True, False]):
            c = cfg[str(i)]
            ids = c["test"]
            L = np.array(c["cost"])
            E = L - L.min(0)
            rng = np.random.default_rng(917041 + 33 * j + 5 * fold)
            h = np.concatenate([rng.permutation(ids) for _ in range(3)])
            t0 = 3 * j + np.arange(24) // 8
            phase = int(rng.integers(8))
            s = ((np.arange(24) + phase) // 4) % 2
            if regime == "alterno":
                s = (np.arange(24) + phase) % 2
            if regime == "azar":
                s = rng.integers(0, 2, 24)
            if regime == "perturbado":
                s = s ^ (rng.random(24) < 0.1)
            for rev in (0, 1):
                state = 2 * (s ^ rev)
                index = t0 + np.where(state == 2, 54, 0)
                ii = np.arange(24)
                a = Y[h, :, index, :]
                b = H[h, index, :]
                ref[j] += G[h].sum()
                # Cada control sigue su propio historial sin ver otras ramas.
                for k in rules:
                    tx, obs, req = channel(a, b, d, L, E, k)
                    sums[k][j] += a[ii, tx, 0].sum()
                    if k == "point":
                        common = obs
                    if k == "min":
                        miss += int((state != obs).sum())
                        headers += int((a[ii, tx, 5] != tx).sum())
                        replies += int((b[ii, req] != req).sum())
                for i0, name in enumerate(("low", "mid", "high")):
                    sums[name][j] += a[:, i0, 2].sum()
                sums["oracle"][j] += a[ii, state, 0].sum()
                n += 24
                # Evaluación en sombra sobre las MISMAS observaciones. El futuro solo lo abre el juez.
                for t in range(24 - d):
                    prefix = tuple(common[: t + 1])
                    choices = {k: int(b[t, policy(prefix, d, L, E, k)]) for k in rules}
                    witness = candidates(prefix[-16:], d)
                    empty += int(not witness)
                    eligible = witness or all3
                    count[len(eligible)] += 1
                    u = t + d
                    truth = int(state[u])
                    used += 1
                    excluded += int(truth not in eligible)
                    pointOK += int(point(prefix, d) == truth)
                    np.add.at(actual, (truth, choices["min"]), 1)
                    # Mismo original, distinta probabilidad de inversión. Cada acción se simuló realmente.
                    P = Y[h[u], :, t0[u] + np.array([0, 24, 54]), 0]
                    assert P.shape == (3, 3) and np.array_equal(P[truth], a[u, :, 0])
                    riskcount += 1
                    for k, v in choices.items():
                        loss = P[:, v]
                        risk[k][j] += loss
                        perimg[k] += int(max(loss))
                        peak[k] = max(peak[k], int(max(loss)))
                        reg[k] += int(max(loss - P.min(1)))
    assert n == 768 and used == riskcount == 32 * (24 - d)
    out = {}
    for k in rules:
        col = risk[k].sum(0) / (used * 393216)
        out[k] = dict(
            states=col.tolist(),
            worst=max(col),
            meanWorst=perimg[k] / (used * 393216),
            largest=peak[k] / 393216,
            meanRegret=reg[k] / (used * 393216),
        )
    Z = ci(np.stack([ref, *sums.values()], 1), "series")
    T = dict(zip(sums, Z[:, 1:].T))
    z = ci(np.c_[risk["all"], risk["point"], risk["min"]], "series") / (used * 393216)
    best = min(["low", "mid", "high"], key=lambda k: sums[k].sum())

    def delta(a, b):
        return interval(100 * (T[b] - T[a]) / Z[:, 0])

    return dict(
        R=rate(sums, ref),
        n=n,
        decisions=used,
        coverage=1 - excluded / used,
        excluded=excluded,
        empty=empty,
        sizes=count.tolist(),
        pointOK=pointOK / used,
        confusion=actual.tolist(),
        risk=out,
        global_vs_point=interval(np.max(z[:, 3:6], 1) - np.max(z[:, :3], 1)),
        conditional_vs_point=interval(np.max(z[:, 3:6], 1) - np.max(z[:, 6:], 1)),
        minVsPoint=delta("min", "point"),
        minVsFixed=delta("min", best),
        bestFixed=best,
        failures=[miss, headers, replies],
        groupSSE={k: v.tolist() for k, v in sums.items()},
        groupG=ref.tolist(),
        groupRisk={k: v.tolist() for k, v in risk.items()},
    )


def run():
    proof = controls()
    stats = constant()
    d = {
        s + str(t): temporal(s, t)
        for s in ["ciclo", "alterno", "azar", "perturbado"]
        for t in range(1, 5)
    }
    obj = dict(
        checks=proof,
        constant=stats,
        time=d,
        G=G.tolist(),
        params=[cfg[str(b)]["parameters"] for b in (True, False)],
    )

    with (M / "futures.json").open("x", encoding="utf8", newline="\n") as f:
        json.dump(obj, f, indent=2, sort_keys=True)
        f.write("\n")
    print("Controles", proof)
    print("Reducción al 1 %", stats["R"])


if __name__ == "__main__":
    run()
