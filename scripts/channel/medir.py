"""Preparación local de resultados potenciales. Solo G28 abierto. Un hilo, sin GPU."""

from pathlib import Path
import sys, hashlib, json

R = Path(__file__).resolve().parent
if len(sys.argv) != 2:
    raise SystemExit("Indica como argumento un directorio de trabajo nuevo fuera del repositorio.")
M = Path(sys.argv[1]).resolve()
if M.is_relative_to(R.parents[1]):
    raise ValueError("Usa un directorio externo al repositorio.")
M.mkdir(parents=True, exist_ok=False)

sys.path.insert(0, str(R))
from motor import (
    get_data,
    hidden,
    splitsets,
    trainfb,
    senderfb,
    detect,
    reconstruct,
    weights_at,
    apply_mean,
    ask,
    waves,
    ids,
    loss,
    N,
    CONTROL,
)
import numpy as np
import torch
from torch import nn

torch.set_num_threads(1)
torch.set_num_interop_threads(1)


def inputs_nn(p, z):
    # Forma de entrada B, alto/2, ancho/2, 2, 2, 3
    mu = p.mean((3, 4))
    u = mu / 128 - 1
    d = (p - mu[:, :, :, None, None, :]).flatten(3) / 12.0
    update = (z - p)[..., 0].flatten(3) / 12.0
    padded = nn.functional.pad(mu.permute(0, 3, 1, 2), (1, 1, 1, 1), mode="reflect").permute(
        0, 2, 3, 1
    )
    h, w = mu.shape[1:3]
    ne = [
        (padded[:, i : i + h, j : j + w] - mu) / 24.0 for i, j in [(0, 1), (2, 1), (1, 0), (1, 2)]
    ]
    return torch.cat([u, d, update, *ne], dim=-1).permute(0, 3, 1, 2).contiguous()


def predict(net, p, z):
    q = net(inputs_nn(p, z)).permute(0, 2, 3, 1)
    delta = q.reshape(p.shape)
    return delta - delta.mean((3, 4), keepdim=True)


def train_net(data, seed):
    """Red residual por pliegue. El eje de suma se conserva en cada bloque y canal."""
    torch.random.default_generator.manual_seed(seed)
    net = nn.Sequential(
        nn.Conv2d(31, 32, 3, padding=1),
        nn.SiLU(),
        nn.Conv2d(32, 32, 3, padding=1),
        nn.SiLU(),
        nn.Conv2d(32, 32, 3, padding=1),
        nn.SiLU(),
        nn.Conv2d(32, 12, 3, padding=1),
    )
    nn.init.zeros_(net[-1].weight)
    nn.init.zeros_(net[-1].bias)
    pars = list(net.parameters())
    a = [torch.zeros_like(w) for w in pars]
    b = [torch.zeros_like(w) for w in pars]
    rng = np.random.default_rng(seed)
    for step in range(1, 321):
        xs = []
        for _ in range(8):
            idx = rng.integers(len(data))
            i, j = rng.integers(109, size=2)
            item = data[idx][:, i : i + 20, j : j + 20]
            rot = int(rng.integers(4))
            item = np.rot90(np.rot90(item, rot, axes=(1, 2)), rot, axes=(3, 4))
            if rng.integers(2):
                item = item[:, ::-1, :, ::-1]
            xs.append(item)
        p, z, t = torch.from_numpy(np.stack(xs, axis=1).copy()).float()
        net.zero_grad(set_to_none=True)
        y = predict(net, p, z)
        loss = ((y - (t - z) / 12.0) ** 2).mean()
        assert torch.isfinite(loss)
        loss.backward()
        rate = 0.0015 if step <= 240 else 0.0005
        with torch.no_grad():
            for u, v, w in zip(a, b, pars):
                grad = w.grad
                u.mul_(0.9).add_(grad, alpha=0.1)
                v.mul_(0.999).addcmul_(grad, grad, value=0.001)
                w.addcdiv_(
                    u, v.sqrt().add_(1e-8), value=-rate * (1 - 0.999**step) ** 0.5 / (1 - 0.9**step)
                )
    return net.eval()


def refine(net, p, z):
    pp = torch.from_numpy(np.repeat(p[None], len(z), axis=0)).float().reshape(-1, 128, 128, 2, 2, 3)
    zz = torch.from_numpy(z).float().reshape_as(pp)
    with torch.no_grad():
        delta = (12 * predict(net, pp, zz)).reshape(-1, N, 4, 3).double().numpy()
    delta -= delta.mean(2, keepdims=True)
    room = np.where(delta > 0, 255 - z, z)
    scale = np.where(np.abs(delta) > 1e-9, room / np.maximum(1e-9, abs(delta)), 1).min(
        2, keepdims=True
    )
    v = delta * np.minimum(1, scale)
    q = np.floor(v).astype("i4")
    left = -q.sum(2)
    order = np.argsort(q - v, axis=2, kind="stable")
    assert left.min() >= 0 and left.max() <= 4
    np.put_along_axis(
        q,
        order,
        np.take_along_axis(q, order, 2) + (np.arange(4)[None, None, :, None] < left[:, :, None, :]),
        axis=2,
    )
    out = z + q
    assert out.max() <= 255 and out.min() >= 0 and np.array_equal(out.sum(2), z.sum(2))
    return out


def sensor(h, obj, mode, noise, over):
    y, g, t, c = get_data(ids[h])
    x = hidden(ids[h])
    p = c[0]
    tx = senderfb(y, p, obj, x, mode, over)
    assert len(tx) + (16 if over else 0) == N
    wire = tx ^ noise[:, : len(tx)]
    rx = detect(wire[:, :16]) if over else np.full(len(wire), mode)
    body = wire[:, 16:] if over else wire
    return x, p, y, rx, body


def decoded(p, y, obj, body, rx, over):
    # El receptor solo recibe informacion permitida. Los libros de codigos son comunes.
    z = np.empty((len(body), N, 4, 3), np.int32)
    est = np.zeros(len(body))
    for r in np.unique(rx):
        chosen = np.flatnonzero(rx == r)
        rows, sh, inv, idx, cell, sg, v, e = reconstruct(y, p, obj, body[chosen], r, over)
        est[chosen] = e
        for val in np.unique(v):
            sel = v == val
            keep, inverse = np.unique(inv[sel], return_inverse=True)
            a = apply_mean(
                p, rows[keep], sh[keep], idx[keep], cell[keep], sg[keep], weights_at(val, obj[4])
            )
            for dst, loc in zip(chosen[sel], inverse.reshape(-1, 2048)):
                ind = rows[keep[loc]]
                z[dst, ind] = p[ind] + a[loc][:, :, :, None]
    assert z.min() >= 0 and z.max() <= 255 and np.all(z.sum(2) == p.sum(1)[None])
    return z, ask(est)


def run(h, obj, k, noise, over, net=None):
    x, p, y, rx, body = sensor(h, obj, k, noise, over)
    train = []
    results = []
    for i in range(0, len(rx), 10):
        part = rx[i : i + 10]
        z, s = decoded(p, y, obj, body[i : i + 10], part, over)
        if net is None:
            train += [np.stack([p, b, x]).reshape(3, 128, 128, 2, 2, 3).astype("u1") for b in z]
            other = z
        else:
            other = refine(net, p, z)
        # El juez calcula la perdida solo al final del paso de reconstruccion.
        scores = lambda w: 2 * ((w.astype("i8") - x) ** 2).sum((1, 2, 3))
        results.append(np.stack([scores(z), scores(other), s, part], 1))
    return np.vstack(results), train


def fit():
    frozen = {}
    objects = []
    for f in (True, False):
        tr, te = splitsets(f)
        obj = trainfb(f)
        data = []
        C = np.zeros((3, 3), np.int64)
        for h in tr:
            noise = np.vstack([waves(h, r, 4, 801) for r in [0.002, 0.01, 0.03]])
            for mode in range(3):
                result, items = run(h, obj, mode, noise, 32)
                C[mode] += result[:, 0].reshape(3, 4).sum(1)
                if mode == 1:
                    data.extend(items[4:8])
        net = train_net(data, 99173 + int(f))
        model_path = M / ("params-%d.npz" % f)
        with model_path.open("xb") as fobj:
            np.savez_compressed(
                fobj, **{k: v.detach().numpy() for k, v in net.state_dict().items()}
            )
        frozen[str(f)] = {
            "train": tr,
            "test": te,
            "cost": C.tolist(),
            "sha": hashlib.sha256(model_path.read_bytes()).hexdigest(),
            "parameters": sum(u.numel() for u in net.parameters()),
        }
        objects.append((f, obj, net))
        print("AJUSTE", int(f), flush=True)
    raw = (json.dumps(frozen, sort_keys=True, indent=2) + "\n").encode()
    with (M / "ajuste.json").open("xb") as s:
        s.write(raw)
    with (M / "ajuste.json.sha256").open("xb") as s:
        s.write((hashlib.sha256(raw).hexdigest() + "  ajuste.json\n").encode())
    return objects


def main():
    objects = fit()
    G = np.zeros(16, np.int64)
    Y = np.full((16, 3, 78, 6), -1, np.int64)
    H = np.zeros((16, 78, 3), np.int64)
    for f, obj, net in objects:
        _, te = splitsets(f)
        for h in te:
            y, g, _, _ = get_data(ids[h])
            G[h] = loss(g, hidden(ids[h])).sum()
            noise = np.vstack(
                [waves(h, p, n, 901) for p, n in [(0.002, 24), (0.01, 30), (0.03, 24)]]
            )
            for k in range(3):
                # El dato verdadero del futuro no se envia. Los tres mensajes de retorno posibles
                # se calculan por separado para poder puntuar trayectorias sin revelar las alternativas.
                H[h, :, k] = detect(noise[:, -16:] ^ CONTROL[k])
                charged, _ = run(h, obj, k, noise, 32, net)
                free, _ = run(h, obj, k, noise, 0, net)
                Y[h, k] = np.column_stack([charged[:, :2], free[:, :2], charged[:, 2:]])
            print("ESCENA", h, flush=True)
    assert G.sum() == 493129281 and Y.min() >= 0
    with (M / "banco.npz").open("xb") as s:
        np.savez_compressed(s, G=G, Y=Y, H=H)
    print("FIN BANCO", flush=True)


if __name__ == "__main__":
    main()
