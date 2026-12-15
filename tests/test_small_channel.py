"""Validaciones independientes del canal suplementario. No usan el examen."""
from itertools import product

import numpy as np
import pytest

from vida_forge import small_channel as sc
from vida_forge.windows import blocks, image
from vida_forge.window_policy import constrain, pack

KINDS = ("axis", "multi")


def test_all_labels_and_errors():
    symbols = np.broadcast_to(np.arange(169), (3, 169))
    noise = np.broadcast_to(np.arange(-1, 2)[:, None], (3, 169))
    values = sc.received_indices(symbols, noise)
    assert np.array_equal(np.sort(values.ravel()), np.arange(507))
    data = sc.packet(symbols, noise)
    assert np.array_equal(sc.unpack_indices(data, (3, 169)), symbols)
    assert len(data) == (507 * 9 + 7) // 8
    for unused in range(507, 512):
        with pytest.raises(ValueError):
            sc.unpack_indices(pack(np.array([unused]), 9), (1, 1))


@pytest.mark.parametrize("kind", KINDS)
def test_code_and_optimum(kind):
    table = sc.words(kind)
    assert table.shape == (169, 4) and len(np.unique(table, axis=0)) == 169
    assert not table[0].any() and not table.sum(-1).any()
    x = np.random.default_rng(9314).integers(0, 256, (16, 20, 3), dtype=np.uint8)
    a = blocks(x).astype(float)
    r = a - a.mean(axis=-1, keepdims=True)
    costs = ((r[..., None, :, :] - table[:, None, :])**2).sum(axis=(-1, -2))
    assert np.array_equal(np.argmin(costs, axis=-1), sc.indices(x, kind))


@pytest.mark.parametrize("kind", KINDS)
def test_indistinguishable_colors(kind):
    # Las diagonales opuestas intercambian rojo y verde sin cambiar la media RGB.
    x = np.array([[[200, 40, 120], [40, 200, 120]],
                  [[40, 200, 120], [200, 40, 120]]], np.uint8)
    z = x[::-1].copy()
    assert not np.array_equal(z, x)
    assert np.array_equal(blocks(z).sum(-1), blocks(x).sum(-1))
    assert sc.choose(x, kind).item() == sc.choose(z, kind).item() == 0
    e = np.zeros((1, 1), dtype=int)
    assert sc.encode(z, e, kind) == sc.encode(x, e, kind)


@pytest.mark.parametrize("kind", KINDS)
def test_worst_case_matches_all_triples(kind):
    # 256 bloques de escala de grises binarios y multinivel, más 256 a color.
    gray = np.array(list(product((0, 1, 128, 255), repeat=4)), np.uint8)
    a = np.repeat(gray[:, None, :], 3, axis=1)
    b = np.random.default_rng(9315).integers(0, 256, (256, 3, 4), dtype=np.uint8)
    x = np.concatenate((a, b)).reshape(16, 32, 3, 4)
    original = image(x)
    first = x.sum(-1, dtype=np.int64)
    idx = sc.indices(original, kind)
    bound = sc.worst_increase(original, idx, kind)
    ok = sc.choose(original, kind)
    assert np.array_equal(ok, np.where(bound > 0, 0, idx))
    worst = []
    for t in product((-1, 0, 1), repeat=3):
        y = first + np.array(t)
        error = np.full(idx.shape, t[0])
        base = constrain(sc.repeated(y), y)
        raw = sc.decode(y, sc.packet(idx, error), kind)
        protected = sc.decode(y, sc.packet(ok, error), kind)

        def sse(arr):
            return ((blocks(arr).astype(np.int64) - x)**2).sum(axis=(-1, -2))

        worst.append(sse(raw) - sse(base))
        assert np.all(sse(protected) <= sse(base))
        assert np.all(np.abs(blocks(protected).sum(-1, dtype=np.int64) - y) <= 1)
    assert np.array_equal(bound, np.maximum.reduce(worst))


def test_uniform_noise_and_neutral_guidance():
    rng = np.random.default_rng(9316)
    x = rng.integers(0, 256, (256, 256, 3), dtype=np.uint8)
    y = blocks(x).sum(-1, dtype=np.int64)
    y += rng.integers(-1, 2, y.shape)
    noise = rng.integers(-1, 2, y.shape[:2])
    labels = sc.indices(x, "multi")
    data = sc.packet(labels, noise)
    assert len(data) == 18432
    guess = constrain(rng.integers(0, 256, x.shape, dtype=np.uint8), y)
    pred = sc.decode(y, data, prior=guess)
    assert np.all(np.abs(blocks(pred).sum(-1, dtype=np.int64) - y) <= 1)
    assert np.array_equal(pred, sc.decode(y, sc.packet(labels, -noise), prior=guess))
    with pytest.raises(ValueError):
        sc.decode(y, data, prior=np.zeros_like(x))


def test_reject_bad_channel():
    d = np.zeros((1, 2), dtype=int)
    for idx, err in ((d - 1, d), (d + 169, d), (d, d + 2), (d.astype(float), d)):
        with pytest.raises(ValueError):
            sc.packet(idx, err)
    with pytest.raises(ValueError):
        sc.words("wrong")
    with pytest.raises(ValueError):
        sc.unpack_indices(bytes(1), d.shape)
    with pytest.raises(ValueError):
        sc.repeated(np.array([[[0, 1, -2]]]))
    with pytest.raises(ValueError):
        sc.indices(np.zeros((2, 2, 3)), "multi")
