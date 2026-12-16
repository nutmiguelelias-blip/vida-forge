"""Canal temporal de Forge. Ejecutar desde la carpeta externa del histórico abierto G28.

Los pesos y las prioridades se obtienen a partir de la colección de entrenamiento.
Los pasos del sensor, canal y receptor reutilizan los cálculos de los pilotos publicados.
Solo se accede a la verdad para el ajuste, la simulación del sensor y la evaluación.
"""

from pathlib import Path
import json, hashlib
import numpy as np

lib = Path(__file__).resolve().parents[2] / "results"


def J(p):
    return json.loads(p.read_bytes())


def H(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


G = J(lib / "windows/outputs.json")["outputs"]
C = J(lib / "rounding-band/lock.json")["outputs"]
index = J(lib / "windows/tables/evaluation.json")["scene_map"]
ids = sorted([k for k, v in index.items() if v["group"] != "synthetic"])
labels = [index[i]["name"] for i in ids]
groups = np.array([index[i]["group"] for i in ids])
sens = Path("windows-G28/inbox")
assert H(sens / "index.json") == J(lib / "windows/commitment.json")["inbox"]
I = J(sens / "index.json")
seeds = (708093, 527681)
N = 128 * 128


def blocks(a):
    return a.reshape(128, 2, 128, 2, 3).transpose(0, 2, 1, 3, 4).reshape(N, 4, 3).astype(np.int32)


def get_data(i):
    f = sens / (i + ".sum")
    assert H(f) == I[i]
    y = (
        np.unpackbits(np.frombuffer(f.read_bytes(), np.uint8)).reshape(-1, 10)
        @ (1 << np.arange(9, -1, -1))
    ).reshape(128, 128, 3) - 1

    def load_np(stage, seed):
        f = f"{i}/{seed}/protected-{stage}.npy"
        path = Path("window-recon") / f
        assert H(path) == G[f]
        return blocks(np.load(path, allow_pickle=False))

    def load_38(method, seed):
        f = f"{i}-{seed}-{method}"
        with np.load(Path("r38-decisions") / (f + ".npz"), allow_pickle=False) as z:
            im = z["prudent"]
        assert hashlib.sha256(im.tobytes()).hexdigest() == C[f]["prudent"]
        return blocks(im)

    a = np.stack([load_np("certified", s) for s in seeds])
    b = np.stack([load_38("protected", s) for s in seeds])
    c = np.stack([load_38("classic", s) for s in seeds])
    assert np.array_equal(c[0], c[1])
    return y, a, b, c


def hidden(i):
    path = Path("windows-G28/vault") / (i + ".npy")
    assert H(path) == index[i]["reference"]
    return blocks(np.load(path, allow_pickle=False))


def loss(p, x):
    return ((p - x) ** 2).sum((0, 2, 3), dtype=np.int64)


def context(y):
    a = y.mean(-1) / 4
    z = np.pad(a, 1, mode="reflect")
    l, r, u, d = z[1:-1, :-2], z[1:-1, 2:], z[:-2, 1:-1], z[2:, 1:-1]
    dx, dy = abs(a - l) + abs(r - a), abs(a - u) + abs(d - a)
    energy = (dx + dy) / 4
    mag = np.digitize(energy, [1, 2, 4, 8, 16, 32, 64])
    shape = (dx > 1.5 * dy).astype(int) + 2 * (dy > 1.5 * dx).astype(int)
    sign = (
        (l >= r).astype(int)
        + 2 * (u >= d).astype(int)
        + 4 * (z[:-2, :-2] + z[2:, 2:] >= z[:-2, 2:] + z[2:, :-2]).astype(int)
    )
    return ((mag * 3 + shape) * 8 + sign).ravel()


BINS = 8 * 3 * 8
axes = np.array([[1, -1, 1, -1], [1, 1, -1, -1], [1, -1, -1, 1]], np.int32)
steps = np.array([0, 1, 2, 4, 8, 16, 32, 64], dtype=np.int32)


def codebook(p):
    low = p.min((0, 3))
    high = 255 - p.max((0, 3))
    cap_plus = np.stack(
        [np.minimum(high[:, col > 0].min(1), low[:, col < 0].min(1)) for col in axes], 1
    )
    cap_minus = np.stack(
        [np.minimum(low[:, col > 0].min(1), high[:, col < 0].min(1)) for col in axes], 1
    )
    return cap_plus, cap_minus


def examples(y, p, x):
    ix = context(y)
    plus, minus = codebook(p)
    residual = (2 * x - p[0] - p[1]).sum(2) @ axes.T
    cnt = np.bincount(ix, minlength=BINS)
    vals = []
    for ax in range(3):
        for k in steps:
            for kind in range(3):
                if kind == 0:
                    v = np.minimum(k, np.minimum(plus[:, ax], minus[:, ax]))
                    gain = 2 * v * abs(residual[:, ax]) - 24 * v * v
                else:
                    v = np.minimum(k, plus[:, ax]) if kind == 1 else -np.minimum(k, minus[:, ax])
                    gain = np.maximum(0, 2 * v * residual[:, ax] - 24 * v * v)
                vals.append(np.bincount(ix, weights=gain, minlength=BINS))
    gains = np.array(vals, dtype=np.int64).T.reshape(BINS, 3, len(steps), 3)
    return cnt, gains


def learn(tables, train):
    counts = sum(tables[j][0] for j in train)
    gain = sum(tables[j][1] for j in train)
    assert counts.sum() == N * len(train)
    avg = gain.sum(0).astype(float) / counts.sum()
    pooled = gain.reshape(-1, 8, 3, len(steps), 3).sum(1)
    mass = counts.reshape(-1, 8).sum(1)
    parent = (pooled + 32 * avg) / (mass[:, None, None, None] + 32)
    local = (gain + 64 * np.repeat(parent, 8, axis=0)) / (counts[:, None, None, None] + 64)
    return avg, local, counts


assert labels == [
    "si-bowl-08",
    "si-bowl-14",
    "gb-guitar",
    "si-seashell-00",
    "si-seashell-01",
    "si-bowl-19",
    "gb-haze",
    "si-bowl-00",
    "gb-prudential",
    "gb-night",
    "gb-nyc",
    "si-seashell-04",
    "gb-reflect",
    "gb-rain",
    "si-seashell-08",
    "gb-city",
]


def splitsets(f):
    tr = [k for k in range(16) if (groups[k] == "gb82") == f]
    te = [k for k in range(16) if (groups[k] == "gb82") != f]
    assert len(tr) == len(te) == 8 and set(tr).isdisjoint(te)
    return tr, te


def err(p, x):
    return 2 * ((p.astype(np.int64) - x) ** 2).sum((1, 2))


rich = False


def features(y):
    a = y.astype(float) / 4
    z = np.pad(a, ((2, 2), (2, 2), (0, 0)), mode="reflect")

    def off(i, j):
        return z[2 + i : 130 + i, 2 + j : 130 + j] - a

    n, s, w, e, nw, ne, sw, se = [
        off(i, j) for i, j in [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]
    ]
    D = np.stack([n, s, w, e])
    edge = abs(D.mean(-1)).sum(0)
    lum = a.mean(-1)
    g = [
        edge,
        abs(D).mean((0, 3)),
        abs(D).max((0, 3)),
        abs(D).min((0, 3)),
        np.abs(D.mean(-1)).min(0),
    ]
    for f in [
        n,
        s,
        w,
        e,
        n + s,
        w + e,
        n - s,
        w - e,
        n + s + w + e,
        nw + se - ne - sw,
        nw - sw,
        ne - se,
        nw - ne,
        sw - se,
        nw - se,
        ne - sw,
        off(-2, 0) - n,
        off(2, 0) - s,
        off(0, 2) - e,
        off(0, -2) - w,
        nw + ne - 2 * n,
        sw + se - 2 * s,
        nw + sw - 2 * w,
        ne + se - 2 * e,
    ]:
        g.append(abs(f.mean(-1)))
    g.extend([lum, 255 - lum, a.min(-1), 255 - a.max(-1), a.max(-1) - a.min(-1)])
    if rich:
        A = [x.mean(-1) for x in (n, s, w, e, nw, ne, sw, se)]
        for a1, b1, c1, d1, e1, f1, g1, h1, far1, far2 in (
            (*A, off(-2, 0).mean(-1), off(2, 0).mean(-1)),
            (
                A[2],
                A[3],
                A[0],
                A[1],
                A[4],
                A[6],
                A[5],
                A[7],
                off(0, -2).mean(-1),
                off(0, 2).mean(-1),
            ),
        ):
            big = np.maximum(abs(a1), abs(b1))
            small = np.minimum(abs(a1), abs(b1))
            aa = abs(far1 - a1)
            bb = abs(far2 - b1)
            g.extend(
                [
                    big,
                    small,
                    abs(a1) + abs(b1),
                    np.minimum(aa, bb),
                    np.maximum(aa, bb),
                    abs(a1 + b1) / (1 + small),
                    abs(a1 - b1) / (1 + small),
                    np.minimum(abs(a1 + b1), abs(a1 - b1)),
                    abs(a1 - b1 + (far2 - far1) * 0.5),
                    abs(far1 + far2 - 4 * (a1 + b1)),
                    abs(2 * a1 - far1) + abs(2 * b1 - far2),
                    abs((e1 + f1 - g1 - h1) / 2 - (a1 - b1)),
                    abs(a1 + b1) / (1 + abs(c1) + abs(d1)),
                    abs((a1 - b1) / (1 + aa + bb)),
                    (abs(e1 - c1) + abs(f1 - d1) + abs(g1 - c1) + abs(h1 - d1)) / 4,
                ]
            )
        g.extend(
            [
                np.std(np.stack(A), axis=0),
                np.median(np.abs(np.stack(A)), axis=0),
                np.min(np.abs(np.stack(A)), axis=0),
                abs(nw + se - ne - sw).mean(-1),
                abs(n + s).mean(-1),
                abs(w + e).mean(-1),
            ]
        )
    u = np.log1p(np.abs(np.stack(g, axis=2))).reshape(N, -1)
    return np.c_[np.ones(N), u, u * u / 5], edge.ravel()


def residual(x, p):
    return (x - p).sum(2) @ axes.T / 12


def inputs(tr):
    parts = []
    sets = {}
    tab = {}
    for h in tr:
        y, g, t, c = get_data(ids[h])
        p = c[0]
        x = hidden(ids[h])
        tab[h] = examples(y, c, x)
        sets[h] = (y, p, x)
        u, edge = features(y)
        z = residual(x, p)
        target = np.log1p(np.c_[np.abs(z), np.linalg.norm(z, axis=1)])
        parts.append((u, target))
    m = learn(tab, tr)
    U = np.concatenate([a for a, b in parts])
    V = np.concatenate([b for a, b in parts])
    W = np.linalg.solve(U.T @ U + 1.0 * np.eye(U.shape[1]), U.T @ V)
    return m, W, sets


import heapq


def tree_fit(W, sets, nb=64, depth=5):
    pred = []
    resid = []
    for y, p, x in sets.values():
        U, _ = features(y)
        pred.append((U @ W[:, :3]).ravel())
        resid.append(np.abs((x - p).sum(2) @ axes.T).ravel())
    preds = np.concatenate(pred)
    res = np.concatenate(resid)
    bound = np.quantile(
        preds, (1 - (1 - np.arange(1, nb) / nb) ** 1.7) if nb == 96 else np.arange(1, nb) / nb
    )
    tag = np.searchsorted(bound, preds)
    stats = np.zeros((nb, 2**depth, 2))
    mass = np.zeros((nb, 2**depth))
    v = np.r_[np.arange(1, 129), -np.arange(1, 129), 0].astype(np.int64)
    for j in range(nb):
        z = res[tag == j]
        z = np.sort(np.r_[z, -z]).astype(np.int64)
        cum = np.r_[0, z.cumsum()]

        def fit(l, r, c, a):
            if a >= 2**depth or r - l < 32:
                return
            thr = 6 * (v + c)
            left = np.clip(np.searchsorted(z, thr, side="left"), l, r)
            right = np.clip(np.searchsorted(z, thr, side="right"), l, r)
            pos = v > c
            n = np.where(pos, r - right, left - l)
            zsum = np.where(pos, cum[r] - cum[right], cum[left] - cum[l])
            g = 2 * (v - c) * zsum - 12 * (v * v - c * c) * n
            u = int(g.argmax())
            if g[u] <= 0:
                return
            mass[j, a] = (r - l) / len(z)
            best = int(v[u])
            stats[j, a] = [g[u] / (r - l), best]
            if best > c:
                edge = int(right[u])
                fit(l, edge, c, 2 * a)
                fit(edge, r, best, 2 * a + 1)
            else:
                edge = int(left[u])
                fit(edge, r, c, 2 * a)
                fit(l, edge, best, 2 * a + 1)

        fit(0, len(z), 0, 1)
    return bound, stats, mass


def prepare_tree(y, m, W, bank):
    U, edge = features(y)
    tag = np.searchsorted(bank[0], U @ W[:, :3]).ravel()
    s = m[1][:, :, :, 1:3].max(2)
    sign = np.where(s[:, :, 0] >= s[:, :, 1], 1, -1)[context(y)].ravel()
    return tag, sign


def demand(bank, tags):
    _, A, mass = bank
    g = A[:, :, 0].copy()
    for j in range(2, g.shape[1]):
        g[:, j] = np.minimum(g[:, j], g[:, j // 2])
    counts = np.bincount(tags, minlength=len(g))
    vals, iv = np.unique(-g.ravel(), return_inverse=True)
    qty = np.bincount(iv, weights=(mass * counts[:, None]).ravel(), minlength=len(vals))
    cum = qty.cumsum()
    part = np.clip((N - np.r_[0, cum[:-1]]) / np.maximum(qty, 1e-12), 0, 1)
    target = (mass * part[iv].reshape(g.shape)).sum(1)[tags].reshape(N, 3).sum(1)
    return target * N / max(target.sum(), 1e-9)


def ration(weights, cap=64, minimum=0):
    w = np.maximum(1, np.rint(np.asarray(weights) * 1000000).astype(np.int64))
    L = 0.0
    H = float(cap)
    for _ in range(64):
        mid = (L + H) / 2
        if np.clip(mid * w, minimum, cap).sum() < N:
            L = mid
        else:
            H = mid
    val = (L + H) * 0.5 * w
    free = (val > minimum) & (val < cap)
    q = np.where(val <= minimum, minimum, np.where(free, 0, cap))
    if np.any(free):
        den = int(w[free].sum())
        left = N - int(q.sum())
        num = left * w[free]
        q[free] = num // den
        rem = np.full(len(w), -1, dtype=np.int64)
        rem[free] = num % den
        q[np.argsort(-rem, kind="stable")[: N - q.sum()]] += 1
    assert q.sum() == N and q.max() <= cap and q.min() >= minimum
    return q


class Channel:
    def __init__(self, p, pl, bank):
        tags, sign = pl
        self.score = bank[1][tags, 1, 0].tolist()
        self.val = bank[1].tolist()
        self.tag = tags.tolist()
        self.sg = sign.tolist()
        self.rank = np.argsort(np.random.default_rng(734003).permutation(3 * N)).tolist()
        self.lo = p.min(2).tolist()
        self.hi = (255 - p.max(2)).tolist()
        self.shape = axes.tolist()

    def process(self, groups, caps, truth=None, packet=None, subset=None, previous=None):
        send = truth is not None
        assert send != (packet is not None)
        if send:
            assert subset is None
            bits = [0] * N
        else:
            assert len(packet) == 2048
            bits = np.unpackbits(np.frombuffer(packet, np.uint8)).tolist()
        wl = self.score
        vals = self.val
        tag = self.tag
        sg = self.sg
        rank = self.rank
        D = self.shape
        lo = self.lo.copy()
        hi = self.hi.copy()
        C = [0] * (N * 3)
        hist = [0] * N
        starts = np.cumsum([0] + caps).tolist()
        assert starts[-1] <= N
        for g in range(len(groups)) if subset is None else subset:
            q = groups[g]
            at = starts[g]
            end = starts[g + 1]
            if end == at:
                continue
            for i in q:
                lo[i] = lo[i].copy()
                hi[i] = hi[i].copy()
            h = [(-wl[j], rank[j], j, 1) for i in q for j in range(3 * i, 3 * i + 3) if wl[j] > 0]
            heapq.heapify(h)
            while at < end and h:
                _, tie, t, node = heapq.heappop(h)
                i, o = divmod(t, 3)
                a = vals[tag[t]]
                c = C[t]
                d = D[o]
                step = int(a[node][1]) * sg[t] - c
                up = hi[i]
                dn = lo[i]
                if step > 0:
                    if o == 0:
                        v = min(step, up[0], dn[1], up[2], dn[3])
                    elif o == 1:
                        v = min(step, up[0], up[1], dn[2], dn[3])
                    else:
                        v = min(step, up[0], dn[1], dn[2], up[3])
                else:
                    if o == 0:
                        v = -min(-step, dn[0], up[1], dn[2], up[3])
                    elif o == 1:
                        v = -min(-step, dn[0], dn[1], up[2], up[3])
                    else:
                        v = -min(-step, dn[0], up[1], up[2], dn[3])
                if v == 0:
                    continue
                if send:
                    bits[at] = int(v * (truth[t] - 6 * (2 * c + v)) > 0)
                yes = bits[at]
                at += 1
                hist[i] += 1
                if yes:
                    C[t] += v
                    for j in range(4):
                        x = v * d[j]
                        dn[j] += x
                        up[j] -= x
                child = 2 * node + yes
                if v == step and child < len(a) and a[child][0] > 0:
                    heapq.heappush(h, (-a[child][0], tie, t, child))
        co = np.asarray(C, dtype=np.int32).reshape(N, 3)
        if send:
            return np.packbits(np.array(bits, "u1")).tobytes(), co, np.array(hist)
        if subset is not None:
            change = [k for g in subset for k in groups[g]]
            original = previous.copy()
            original[change] = co[change]
            return original
        return co


def forward(bank):
    cuts, a, mass = bank
    gain = a[:, :, 0]
    out = a.copy()

    def value(t, price):
        z = mass[:, t] * (gain[:, t] - price)
        if 2 * t < gain.shape[1]:
            z += np.maximum(0, value(t * 2, price)) + np.maximum(0, value(t * 2 + 1, price))
        return z

    for node in range(1, gain.shape[1] // 2):
        lo = gain[:, node].copy()
        up = gain.max(1)
        for _ in range(16):
            mid = (lo + up) * 0.5
            ok = value(node, mid) > 0
            lo = np.where(ok, mid, lo)
            up = np.where(ok, up, mid)
        out[:, node, 0] = lo
    return cuts, out, mass


import numpy as np

N = 16384


def places(n):
    i = np.arange(n)
    return i[(i & (i - 1)) != 0] if n > 1 else i


def checkgrid(n):
    i = np.arange(n)
    return (i[None, :] & (1 << np.arange(n.bit_length() - 1))[:, None]) > 0


def encode_axis(a):
    n = a.shape[-1]
    if n == 1:
        return
    H = checkgrid(n)
    for k, mask in enumerate(H):
        a[..., 1 << k] = np.bitwise_xor.reduce(a[..., mask], -1)
    a[..., 0] = np.bitwise_xor.reduce(a[..., 1:], -1)


def encode(bits, rc):
    r, c = rc
    shape = bits.shape[:-1] + (bits.shape[-1] // (len(places(r)) * len(places(c))), r, c)
    grid = np.zeros(shape, dtype="u1")
    dr, dc = places(r), places(c)
    grid[..., dr[:, None], dc] = bits.reshape(shape[:-2] + (len(dr), len(dc)))
    encode_axis(grid)
    encode_axis(grid.swapaxes(-2, -1))
    return grid.reshape(bits.shape[:-1] + (-1,))


def parity(a):
    n = a.shape[-1]
    odd = np.bitwise_xor.reduce(a, -1)
    sy = np.bitwise_xor.reduce(a * np.arange(n, dtype="u1"), -1)
    return odd, sy


def correct(a, lock=False):
    if a.shape[-1] == 1:
        return 0
    p, q = parity(a)
    if lock:
        u, v = parity(a.swapaxes(-1, -2))
        flagged = (u != 0) | (v != 0)
        p = p & np.take_along_axis(flagged, q, axis=-1)
    idx = np.nonzero(p)
    a[idx + (q[idx],)] ^= 1
    return len(idx[0])


def decode(word, rc, lock=False):
    r, c = rc
    if r == c == 1:
        return word.copy()
    a = word.reshape(-1, r, c).copy()
    for j in range(7 if r > 1 else 1):
        n = correct(a, lock and r > 1)
        if r > 1:
            n += correct(a.swapaxes(-2, -1), lock)
        if n == 0:
            break
    return a[:, places(r)[:, None], places(c)].reshape(word.shape[:-1] + (-1,))


WALSH = np.array(
    [[1 - 2 * ((i & j).bit_count() % 2) for j in range(32)] for i in range(32)], np.int16
)
codes = [
    (0, 0, 0),
    (0, 0, 256),
    (0, 0, 512),
    (0, 0, 1024),
    (1, 64, 256),
    (1, 32, 512),
    (128, 128, 1),
    (64, 128, 2),
    (64, 64, 4),
    (32, 64, 8),
    (32, 32, 16),
    (64, 128, 1),
    (64, 64, 1),
    (64, 64, 2),
    (64, 64, 3),
    (32, 64, 4),
]
from functools import lru_cache


@lru_cache(None)
def spec(mode, header=32):
    if mode == -1:
        return N, 0, 0, None
    r, c, n = codes[mode]
    if r == 0:
        return N - header - 2 * n, n, 0, None
    dr, dc = places(r), places(c)
    ndata = len(dr) * len(dc) * n
    end = n * r * c
    keep = np.ones(end, bool)
    skip = (np.arange(n)[:, None] * r * c + (dr[:, None] * c + dc).ravel()).ravel()[:header]
    keep[skip] = False
    assert keep.sum() == end - header
    return ndata - header + N - end, ndata - header, end, keep


def transmit(q, mode, header=32):
    if mode == -1:
        return q.copy()
    k, key, end, keep = spec(mode, header)
    r, c, n = codes[mode]
    assert q.shape[-1] == k
    hdr = np.broadcast_to((WALSH[mode, :header] < 0).astype("u1"), q.shape[:-1] + (header,))
    if r == 0:
        out = np.concatenate((hdr, q, q[..., :key], q[..., :key]), axis=-1)
    else:
        zero = np.zeros_like(hdr)
        v = encode(np.concatenate((zero, q[..., :key]), axis=-1), (r, c))
        assert not v[..., ~keep].any()
        out = np.concatenate((hdr, v[..., keep], q[..., key:]), axis=-1)
    assert out.shape[-1] == N
    return out


def identify(data):
    return ((1 - 2 * data[..., :32].astype(np.int16)) @ WALSH.T).argmax(axis=-1)


def receive_only(data, mode, header=32):
    if mode == -1:
        return data.copy()
    k, key, end, keep = spec(mode, header)
    r, c, n = codes[mode]
    if r == 0:
        a = data[..., header : header + k].copy()
        if key:
            a[..., :key] = (
                a[..., :key]
                + data[..., header + k : header + k + key]
                + data[..., header + k + key :]
            ) >= 2
        return a
    grid = np.zeros(data.shape[:-1] + (end,), np.uint8)
    grid[..., keep] = data[..., header:end]
    payload = decode(grid, (r, c))[..., header:]
    return np.concatenate((payload, data[..., end:]), axis=-1)


def layout(y, m, W, bank):
    tags, sign = prepare_tree(y, m, W, bank)
    scores = bank[1][tags, 1, 0].reshape(N, 3).sum(1)
    groups = np.argsort(-scores, kind="stable").reshape(8, -1).T.copy()
    d = demand(bank, tags)[groups].sum(1)
    caps = ration(d, 16, 4)
    g = np.repeat(np.arange(2048), caps)
    pos = np.arange(N) - np.repeat(caps.cumsum() - caps, caps)
    order = np.argsort(-(np.rint(d[g] * 1e6) + 1) / (pos + 0.5), kind="stable")
    segment = np.argsort(-scores[groups].sum(1), kind="stable").argsort() // 256
    bucket = (segment[g] * 16 + pos).astype(int)
    return (tags, sign), groups, caps, g, pos, order, bucket


rates = np.array([0, 0.0025, 0.005, 0.01, 0.02, 0.03])


def public_order(L, k):
    _, groups, caps, g, pos, order, bucket = L
    retained = np.sort(order[:k])
    lim = np.bincount(g[retained], minlength=2048)
    assert np.all(pos[retained] < lim[g[retained]]) and lim.sum() == k
    return retained, lim


def assign(L, mode, V, header=32, shuffle=False):
    k, key, _, _ = spec(mode, header)
    ix, lim = public_order(L, k)
    if 0 < key < k:
        risk = V[L[-1][ix]]
        loc = (
            np.argsort(-risk, kind="stable")
            if not shuffle
            else np.random.default_rng(9967).permutation(k)
        )
        hi = np.sort(loc[:key])
        lo = np.sort(loc[key:])
        ix = ix[np.r_[hi, lo]]
    return ix, lim


def batch(p, bank, plan, limits, received, unsafe):
    (tags, sg), groups, c0, g, pos, order, bucket = plan
    caps = limits
    ng = len(caps)
    nf = received.shape[0]
    grp = np.repeat(np.arange(ng), caps)
    offset = np.arange(len(grp)) - np.repeat(caps.cumsum() - caps, caps)
    w = np.zeros((nf, ng), np.int32)
    np.add.at(w, (np.arange(nf)[:, None], grp), received.astype(np.int32) << offset)
    risk = np.zeros((ng, 16), np.uint8)
    risk[grp, offset] = unsafe
    risk = np.maximum.accumulate(risk, axis=1)
    records, inv = np.unique(w + (np.arange(ng) << 16), return_inverse=True)
    req = records >> 16
    words = records & 65535
    direction = axes
    table = bank[1]
    idx = (3 * groups[:, :, None] + np.arange(3)).reshape(2048, 24)
    rank = np.argsort(np.random.default_rng(734003).permutation(3 * N))
    idx = np.take_along_axis(idx, np.argsort(rank[idx], axis=1), axis=1)[req]
    local = idx // 3
    ix = np.empty(N, dtype=int)
    ix[groups] = np.arange(8)
    local = ix[local]
    nodes = np.ones(idx.shape, np.int32)
    gain = table[tags[idx], 1, 0]
    coef = np.zeros_like(nodes)
    terminal = np.zeros_like(nodes)
    lower = p.min(2)[groups[req]].copy()
    upper = 255 - p.max(2)[groups[req]]
    start = lower.copy()
    for j in range(16):
        r = np.flatnonzero(caps[req] > j)
        if not len(r):
            break
        while len(r):
            a = gain[r].argmax(1)
            t = idx[r, a]
            i = local[r, a]
            D = direction[t % 3]
            node = nodes[r, a]
            c = coef[r, a]
            k = table[tags[t], node, 1].astype(int) * sg[t] - c
            hi = upper[r, i]
            lo = lower[r, i]
            v = np.clip(k, -np.where(D > 0, lo, hi).min(1), np.where(D > 0, hi, lo).min(1))
            gain[r, a] = 0
            good = v != 0
            if not good.all() and not (gain[r[~good]].max(1) > 0).all():
                raise ValueError("pregunta vacia")
            left = r[~good]
            r, a, t, i, D, node, c, k, v = [u[good] for u in (r, a, t, i, D, node, c, k, v)]
            on = ((words[r] >> j) & 1).astype(int)
            delta = on * v
            lower[r, i] += D * delta[:, None]
            upper[r, i] -= D * delta[:, None]
            coef[r, a] += delta
            ch = 2 * node + on
            terminal[r, a] = np.where(v == k, ch + 64 * risk[req[r], j], 0)
            alive = (ch < 32) & (v == k)
            nodes[r[alive], a[alive]] = ch[alive]
            gain[r[alive], a[alive]] = table[tags[t[alive]], ch[alive], 0]
            r = left
    return req, lower - start, inv.reshape(nf, ng), idx, terminal, coef


def send_query(p, bank, L, V, mode, x, header=32, shuffle=False):
    ix, lim = assign(L, mode, V, header, shuffle)
    ch = Channel(p, L[0], bank)
    truth = ((x - p).sum(2) @ axes.T).ravel().tolist()
    buf, co, hist = ch.process(L[1].tolist(), lim.tolist(), truth=truth)
    assert hist.sum() == len(ix) == lim.sum()
    b = np.unpackbits(np.frombuffer(buf, np.uint8))[: len(ix)]
    q = b[np.argsort(np.argsort(ix))]
    frame = transmit(q, mode, header)
    assert len(np.packbits(frame)) == 2048
    return frame, q, co


rich = True


def masks(h, rate, first, count):
    return np.array(
        [np.zeros(N, dtype="u1")]
        + [
            (np.random.default_rng(3769 + h + 10000 * j).random(N) < rate).astype("u1")
            for j in range(first, first + count)
        ]
    )


levels = np.array([0, 0.003, 0.007, 0.013, 0.019, 0.027, 0.04])


def prepare(y, p, m, W, bank, V):
    L = layout(y, m, W, bank)
    ix, lim = assign(L, 11, V, 0)
    return L, ix, lim


def read_received(pre, p, bank, frames):
    L, ix, lim = pre
    natural = np.argsort(ix)
    bits = receive_only(frames, 11, 0)[:, natural]
    req, sh, inv, idx, state, coef = batch(p, bank, L, lim, bits, natural >= 6840)
    tag, sign = L[0]
    rows = L[1][req]
    cell = tag[idx] * 128 + state
    return rows, inv, sh, idx, cell, coef, sign[idx]


def learn_shrink(sets, m, W, bank, V):
    sums = np.zeros((len(levels), 64 * 128))
    mass = np.zeros_like(sums)
    rng = np.random.default_rng(717211)
    rep = 5
    for y, p, x in sets.values():
        pre = prepare(y, p, m, W, bank, V)
        wire, q, _ = send_query(p, bank, pre[0], V, 11, x, 0)
        sim = (rng.random((len(levels) * rep, N)) < np.repeat(levels, rep)[:, None]).astype(
            "u1"
        ) ^ wire
        rows, inv, sh, idx, cell, coef, sg = read_received(pre, p, bank, sim)
        target = (residual(x, p).ravel()[idx] - coef) * sg
        for j in range(len(levels)):
            weight = np.bincount(inv[j * rep : (j + 1) * rep].ravel(), minlength=len(idx)) / rep
            sums[j] += np.bincount(
                cell.ravel(), weights=(target * weight[:, None]).ravel(), minlength=8192
            )
            mass[j] += np.bincount(cell.ravel(), weights=np.repeat(weight, 24), minlength=8192)
    S = sums.reshape(-1, 64, 128)
    M = mass.reshape(-1, 64, 128)
    parent = S.reshape(-1, 8, 8, 128).sum(2) / (M.reshape(-1, 8, 8, 128).sum(2) + 20)
    value = (S + 20 * np.repeat(parent, 8, axis=1)) / (M + 32)
    value[:, :, 0] = 0
    return value.reshape(-1, 8192)


def weights_at(rate, tables):
    j = np.clip(np.searchsorted(levels, rate), 1, len(levels) - 1)
    mix = np.clip((rate - levels[j - 1]) / (levels[j] - levels[j - 1]), 0, 1)
    return (1 - mix) * tables[j - 1] + mix * tables[j]


def apply_mean(p, rows, sh, idx, cell, sg, table):
    extra = table[cell] * sg
    uv = np.empty_like(extra)
    slot = np.empty(N, dtype="i4")
    slot[rows] = np.arange(8)
    address = 3 * slot[idx // 3] + idx % 3
    assert np.array_equal(np.take_along_axis(rows, address // 3, axis=1), idx // 3)
    np.put_along_axis(uv, address, extra, axis=1)
    delta = uv.reshape(-1, 8, 3) @ axes
    hi = 255 - p.max(2)[rows] - sh
    lo = p.min(2)[rows] + sh
    lim = np.where(delta > 0, hi, lo)
    s = np.minimum(
        1,
        np.where(abs(delta) > 1e-12, lim / np.maximum(abs(delta), 1e-12), 1.0).min(
            2, keepdims=True
        ),
    )
    a = delta * s
    q = np.floor(a).astype(np.int32)
    missing = -q.sum(2)
    assert missing.min() >= 0 and missing.max() <= 4
    order = np.argsort(-(a - q), axis=2, kind="stable")
    np.put_along_axis(
        q, order, np.take_along_axis(q, order, 2) + (np.arange(4) < missing[:, :, None]), axis=2
    )
    z = sh + q
    assert (z.sum(2) == 0).all() and np.all(q <= hi) and np.all(q >= -lo)
    return z


def one_loss(p, x, rows, shift):
    e = (p - x).astype(np.int64)
    s = e.sum(2)[rows]
    return err(p, x)[rows].sum(1) + 2 * (shift * (2 * s + 3 * shift)).sum((1, 2))


import numpy as np
from functools import lru_cache


@lru_cache(None)
def graph(m, k, d=3):
    # Acumulador con paridades consecutivas y tres copias intercaladas de cada dato.
    gen = np.random.default_rng(482713 + m * 31 + k)
    cols = []
    used = {0, 1, m - 1}
    while len(cols) < k * d:
        a = gen.choice(m, d, replace=False)
        diff = {(int(i) - int(j)) % m for i in a for j in a if i != j}
        if len(diff) < d * (d - 1) or diff & used:
            continue
        used |= diff
        v = gen.permutation(m) + len(cols) // d * m
        cols.extend([np.roll(v, j) for j in a])
    return np.column_stack(
        cols + [np.arange(m) + m * k, np.r_[m * (k + 1), np.arange(m - 1) + m * k]]
    )


def enc(q, m, k):
    a = graph(m, k)[:, :-2]
    synd = np.bitwise_xor.reduce(q[..., a], -1)
    return np.concatenate([q, np.bitwise_xor.accumulate(synd, axis=-1)], -1)


def isp(rx, m, k):
    h = graph(m, k)
    return np.bitwise_xor.reduce(np.pad(rx, ((0, 0), (0, 1)))[:, h], -1).mean(1)


def bp(rx, m, k, prob=0.01, steps=28, prior=None):
    # Probabilidad nominal asociada al perfil. No se le pasa el ruido real.
    h = graph(m, k)
    width = m * (k + 1)
    b = len(rx)
    keep = np.arange(b)
    ans = rx.copy()
    hard = np.pad(
        (1 - 2 * rx.astype(np.float32)) * np.log((1 - prob) / prob),
        ((0, 0), (0, 1)),
        constant_values=20,
    ).astype(np.float32)
    if prior is not None:
        hard[:, : m * k] += prior
    msgs = hard[:, h]
    for t in range(steps):
        neg = msgs < 0
        sign = neg ^ np.logical_xor.reduce(neg, axis=2)[:, :, None]
        phi = -np.log(np.maximum(1e-7, np.tanh(np.abs(msgs) * 0.5)))
        off = np.maximum(1e-7, phi.sum(2)[:, :, None] - phi)
        ext = -np.log(np.tanh(off * 0.5))
        ext *= np.where(sign, np.float32(-1.0), np.float32(1.0))
        hfull = h.ravel()[None, :] + np.arange(len(keep))[:, None] * (width + 1)
        total = (
            np.bincount(hfull.ravel(), weights=ext.ravel(), minlength=(width + 1) * len(keep))
            .reshape(len(keep), width + 1)
            .astype("f")
            + hard
        )
        total[:, -1] = 20.0
        sol = total < 0
        good = ~np.bitwise_xor.reduce(sol[:, h], -1).any(1)
        ans[keep] = sol[:, :width]
        if good.all():
            break
        if good.any():
            keep = keep[~good]
            hard = hard[~good]
            ext = ext[~good]
            total = total[~good]
        msgs = total[:, h] - ext
        msgs[:, 0, -1] = 20.0
    return ans


def estimate_bsc(received, mode):
    m, k = mode
    s = isp(received[:, : m * (k + 1)], m, k)
    return np.clip((1 - np.maximum(1 - 2 * s, 0) ** (1 / (3 * k + 2))) / 2, 0, 0.05)


def restore_code(rx, mode, prior):
    m, k = mode
    key = m * k
    end = key + m
    est = estimate_bsc(rx, mode)
    data = bp(rx[:, :end], m, k, np.clip(est, 0.0007, 0.044)[:, None], prior=prior)
    return np.c_[data[:, :key], rx[:, end:]], est


MODES = [(512, 9), (1024, 6), (2816, 3)]
CONTROL = (WALSH[:3, :16] < 0).astype("u1")


def detect(rx):
    # Mas cercano, en empates se da prioridad al perfil medio
    dif = np.count_nonzero(rx[..., None, :] ^ CONTROL, axis=-1)
    k = dif.argmin(-1)
    return np.where(dif[..., 1] == dif.min(-1), 1, k)


def ask(prob):
    return np.where(prob < 0.005, 0, np.where(prob > 0.018, 2, 1))


def fit_ones(sets, m, W, bank):
    gain = np.zeros(128)
    count = np.zeros_like(gain)
    for y, p, x in sets.values():
        L = layout(y, m, W, bank)
        wire, _, _ = Channel(p, L[0], bank).process(
            L[1].tolist(), L[2].tolist(), truth=((x - p).sum(2) @ axes.T).ravel().tolist()
        )
        gain += np.bincount(L[-1], weights=np.unpackbits(np.frombuffer(wire, "u1")), minlength=128)
        count += np.bincount(L[-1], minlength=128)
    p = np.clip((gain + 12) / (count + 48), 0.05, 0.95)
    return np.log((1 - p) / p)


def trainfb(f):
    tr, te = splitsets(f)
    m, W, sets = inputs(tr)
    bank = forward(tree_fit(W, sets))
    V = recalibrar(tr, m, W, bank)
    return m, W, bank, V, learn_shrink(sets, m, W, bank, V), fit_ones(sets, m, W, bank)


def choose(L, V, code, overhead):
    M, K = MODES[code]
    use, limit = public_order(L, N - overhead - M)
    pos = np.argsort(-V[L[-1][use]], kind="stable")
    head = np.sort(pos[: M * K])
    tail = np.sort(pos[M * K :])
    return use[np.r_[head, tail]], limit


def senderfb(y, p, obj, x, code, overhead=32):
    m, W, bank, V, T, prior = obj
    L = layout(y, m, W, bank)
    ix, lim = choose(L, V, code, overhead)
    M, K = MODES[code]
    n = M * K
    data, _, hist = Channel(p, L[0], bank).process(
        L[1].tolist(), lim.tolist(), truth=((x - p).sum(2) @ axes.T).ravel().tolist()
    )
    assert hist.sum() == len(ix)
    q = np.unpackbits(np.frombuffer(data, np.uint8))[np.argsort(np.argsort(ix))]
    z = np.r_[enc(q[:n], M, K), q[n:]]
    if overhead:
        z = np.r_[CONTROL[code], z]
    assert len(z) == N - (16 if overhead else 0)
    return z


def reconstruct(y, p, obj, body, code, overhead=32):
    m, W, bank, V, T, prior = obj
    L = layout(y, m, W, bank)
    ix, lim = choose(L, V, code, overhead)
    M, K = MODES[code]
    n = M * K
    q, est = restore_code(body, (M, K), prior[L[-1][ix[:n]]])
    order = np.argsort(ix)
    req, sh, inv, idx, node, coef = batch(p, bank, L, lim, q[:, order], order >= n)
    sign = L[0][1][idx]
    cell = L[0][0][idx] * 128 + node
    rows = L[1][req]
    v = np.clip(np.round(est, 3), 0, 0.04)
    return rows, sh, inv, idx, cell, sign, v, est


def waves(h, rate, n, j):
    return masks(h, rate, j, n)[1:]


# Calibración de sensibilidad en la otra colección.
def events(frame, req, words):
    p, x, bank, plan, bits = frame
    (tags, sg), groups, caps, g, pos, order, bucket = plan
    direction = axes
    ref = ((x - p).sum(2) @ axes.T).ravel()
    table = bank[1]
    idx = (3 * groups[:, :, None] + np.arange(3)).reshape(2048, 24)
    rank = np.argsort(np.random.default_rng(734003).permutation(3 * N))
    idx = np.take_along_axis(idx, np.argsort(rank[idx], axis=1), axis=1)[req]
    local = idx // 3
    ix = np.empty(N, dtype=int)
    ix[groups] = np.arange(8)
    local = ix[local]
    nodes = np.ones(idx.shape, np.int32)
    gain = table[tags[idx], 1, 0]
    coef = np.zeros_like(nodes)
    lower = p.min(2)[groups[req]].copy()
    upper = 255 - p.max(2)[groups[req]]
    loss0 = err(p, x)[groups].sum(1)
    M = len(req)
    out = np.zeros((M, 17), np.int64)
    out[:, 0] = loss0[req]
    for j in range(16):
        r = np.flatnonzero(caps[req] > j)
        if not len(r):
            break
        while len(r):
            a = gain[r].argmax(1)
            t = idx[r, a]
            i = local[r, a]
            D = direction[t % 3]
            node = nodes[r, a]
            c = coef[r, a]
            k = table[tags[t], node, 1].astype(int) * sg[t] - c
            hi = upper[r, i]
            lo = lower[r, i]
            v = np.clip(k, -np.where(D > 0, lo, hi).min(1), np.where(D > 0, hi, lo).min(1))
            gain[r, a] = 0
            good = v != 0
            if not good.all() and not (gain[r[~good]].max(1) > 0).all():
                raise ValueError("pregunta vacia")
            left = r[~good]
            r, a, t, i, D, node, c, k, v = [u[good] for u in (r, a, t, i, D, node, c, k, v)]
            on = ((words[r] >> j) & 1).astype(int)
            delta = on * v
            out[r, j + 1] = out[r, j] - 4 * delta * (ref[t] - 6 * (2 * c + v))
            lower[r, i] += D * delta[:, None]
            upper[r, i] -= D * delta[:, None]
            coef[r, a] += delta
            ch = 2 * node + on
            alive = (ch < 32) & (v == k)
            nodes[r[alive], a[alive]] = ch[alive]
            gain[r[alive], a[alive]] = table[tags[t[alive]], ch[alive], 0]
            r = left
    return out


def frame_from(h, m, W, bank, full=True):
    y, g, t, c = get_data(ids[h])
    p = c[0]
    L = layout(y, m, W, bank)
    pl, groups, caps, gidx, pos, order, bucket = L
    engine = Channel(p, pl, bank)
    x = hidden(ids[h])
    truth = ((x - p).sum(2) @ axes.T).ravel().tolist()
    data, co, hist = engine.process(groups.tolist(), caps.tolist(), truth=truth)
    assert len(data) == 2048 and hist.sum() == N
    bits = np.unpackbits(np.frombuffer(data, np.uint8))
    words = np.bincount(gidx, weights=bits.astype(int) << pos, minlength=2048).astype(int)
    frame = (p, x, bank, L, bits)
    good = events(frame, np.arange(2048), words)
    cost = good[np.arange(2048), caps]
    z = p + (co @ axes)[:, :, None]
    assert np.array_equal(cost, err(z, x)[groups].sum(1))
    flipped = events(frame, gidx, words[gidx] ^ (1 << pos)) if full else None
    return frame, good, flipped, words


def recalibrar(tr, m, W, bank):
    """Calcula en entrenamiento el daño de invertir un bit. No incluye valores ajustados."""
    sums = np.zeros(128)
    cnt = np.zeros(128)
    for h in tr:
        frame, S, F, _ = frame_from(h, m, W, bank)
        L = frame[3]
        pl, groups, caps, g, pos, order, bucket = L
        damage = F[np.arange(N), caps[g]] - S[g, caps[g]]
        sums += np.bincount(bucket, weights=damage, minlength=128)
        cnt += np.bincount(bucket, minlength=128)

    pri = sums.reshape(8, 16).sum(0) / np.maximum(1, cnt.reshape(8, 16).sum(0))
    V = np.rint((sums + 48 * np.tile(pri, 8)) / (cnt + 48)).astype(int)

    return V
