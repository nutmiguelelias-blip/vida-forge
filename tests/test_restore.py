import json

import numpy as np
import pytest
from scipy import ndimage

from vida_forge.restore import KINDS, METHODS, baseline, degrade, forward


def scene(h=48, w=64):
    y, x = np.indices((h, w))
    return np.stack((0.45 + 0.33 * np.cos(x/3 + y/4), x/w, np.sin(y/5)**2),
                    axis=-1).astype(np.float32)


@pytest.mark.parametrize("kind", KINDS)
def test_observation_contract(kind):
    ref = scene()
    src = ref.copy()
    obs, params = degrade(src, kind, 14)
    assert params == degrade(1 - src, kind, 99)[1]
    assert params == json.loads(json.dumps(params, allow_nan=False))
    assert set(params) == {"height", "width", "kind"} | {
        "blur": {"sigma"}, "noise": {"sigma"}, "motion": {"length"},
        "exposure": {"gain"}, "missing": {"rect"}, "distort": {"k"},
        "jpeg": {"quality"}, "down2": set(),
    }[kind]
    assert obs.shape == ((24, 32, 3) if kind == "down2" else ref.shape)
    assert not np.shares_memory(obs, src)
    assert obs.dtype == np.float32 and 0 <= obs.min() <= obs.max() <= 1
    np.testing.assert_array_equal(obs, degrade(src, kind, 14)[0])
    if kind == "noise":
        np.testing.assert_array_equal(forward(src, params), src)
        assert not np.array_equal(obs, degrade(src, kind, 15)[0])
    else:
        np.testing.assert_array_equal(forward(src, params), obs)
    before = obs.copy()
    for method in METHODS:
        result = baseline(obs, params, method)
        assert result.shape == src.shape and result.dtype == np.float32
        assert 0 <= result.min() <= result.max() <= 1
        assert not np.shares_memory(result, obs)
        np.testing.assert_array_equal(obs, before)
        np.testing.assert_array_equal(src, ref)


@pytest.mark.parametrize("kind", ("down2", "exposure", "missing"))
def test_unidentifiable_pair(kind):
    a = scene()
    b = a.copy()
    if kind == "down2":
        a[:, ::2], a[:, 1::2] = 0, 1
        b = 1 - a
    elif kind == "exposure":
        a[0], b[0] = 0.7, 0.9
    else:
        a[24, 32], b[24, 32] = 0, 1
    assert not np.array_equal(a, b)
    oa, pa = degrade(a, kind, 5)
    ob, pb = degrade(b, kind, 7)
    assert pa == pb
    np.testing.assert_array_equal(oa, ob)
    if kind == "down2":
        np.testing.assert_array_equal(oa, 0.5)
    for method in METHODS:
        ra, rb = baseline(oa, pa, method), baseline(ob, pb, method)
        np.testing.assert_array_equal(ra, rb)
        if kind == "missing" or (kind == "exposure" and method != "simple"):
            np.testing.assert_allclose(forward(ra, pa), oa, atol=2e-7)


def test_exact_block_average():
    ref = scene()
    obs, p = degrade(ref, "down2", 0)
    expected = (ref[::2, ::2] + ref[::2, 1::2] + ref[1::2, ::2] + ref[1::2, 1::2]) / 4
    np.testing.assert_allclose(obs, expected, atol=1e-7)
    np.testing.assert_array_equal(forward(baseline(obs, p), p), obs)


def test_motion_is_horizontal_box_filter():
    x = scene()
    obs, p = degrade(x, "motion", 1)
    expected = ndimage.uniform_filter1d(x, p["length"], axis=1, mode="reflect")
    np.testing.assert_allclose(obs, expected, atol=5e-7)


@pytest.mark.parametrize("kind", ("noise", "blur", "distort", "motion", "down2"))
def test_classic_smooth_scene(kind):
    ref = scene()
    obs, p = degrade(ref, kind, 12)
    classic = baseline(obs, p, "classic")
    assert np.mean((classic - ref)**2) < np.mean((baseline(obs, p) - ref)**2)


def test_errors():
    with pytest.raises(ValueError):
        degrade(scene(7, 8), "down2", 0)
    with pytest.raises(ValueError):
        degrade(scene(2, 8), "missing", 0)
    with pytest.raises(ValueError):
        degrade(scene(), "unknown", 0)
    with pytest.raises(ValueError):
        degrade(scene().astype(float), "noise", 0)
    obs, params = degrade(scene(), "noise", 0)
    with pytest.raises(ValueError):
        baseline(obs, params, "unknown")
    with pytest.raises(ValueError):
        baseline(obs[1:], params)
