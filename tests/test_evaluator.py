import json

import numpy as np
import pytest
from scipy.ndimage import gaussian_filter

from vida_forge.evaluator import diagnose, evaluate


def step():
    x = np.full((64, 64, 3), 0.25, np.float32)
    x[:, 32:] = 0.75
    return x


def test_identity_and_json():
    x = np.random.default_rng(27).random((19, 27, 3), dtype=np.float32)
    m, maps = evaluate(x, x)
    assert m["exact"] and m["psnr"] is None and m["ssim"] == 1
    assert m["mae"] == m["rmse"] == m["error_rate"] == 0
    assert m["coverage"] is m["risk"] is m["brier"] is m["ece"] is None
    for v in maps.values():
        assert v.shape == x.shape[:2] and not v.any()
    json.dumps([m, diagnose(x)[0]], allow_nan=False)


def test_rgb_and_psnr():
    x = np.zeros((7, 7, 3), np.float32)
    m, _ = evaluate(x, x + 0.5)
    assert m["mae"] == m["rmse"] == 0.5
    assert m["psnr"] == pytest.approx(6.02059991)
    assert m["chroma_error"] < 1e-8 and m["edge_shift_px"] is None
    m, maps = evaluate(x, x + [1, 0, 0])
    assert m["chroma_error"] > 0 and np.allclose(maps["error"], 1/3)


def test_uncertainty_and_abstention():
    x = step()
    y = x.copy()
    y[:, :32] += 0.25
    p = np.zeros(x.shape[:2])
    p[:, :32] = 1
    m, _ = evaluate(x, y, uncertainty=p)
    assert m["coverage"] == m["error_rate"] == 0.5
    assert m["risk"] == m["brier"] == m["ece"] == 0
    m, _ = evaluate(x, y, uncertainty=1-p)
    assert m["risk"] == m["brier"] == m["ece"] == 1
    m, _ = evaluate(x, y, uncertainty=p*0 + 0.5)
    assert m["risk"] is None and m["coverage"] == m["ece"] == 0
    assert m["brier"] == 0.25
    p.fill(1)
    p[0, -1] = 0
    m, _ = evaluate(x, y, uncertainty=p)
    assert m["risk"] == 0 and m["coverage"] == 1/4096
    assert m["error_rate"] == 0.5
    assert evaluate(x, y, threshold=0.25)[0]["error_rate"] == 0


def test_geometry_blur_sharpen_and_contrast():
    x = step()
    shifted = x.copy()
    shifted[:, 32:36] = 0.25
    m, maps = evaluate(x, shifted)
    assert m["edge_shift_px"] == pytest.approx(3.5)
    assert np.all(maps["error"][:, 32:36] == 0.5)
    soft = gaussian_filter(x, (1, 1, 0))
    m, _ = evaluate(x, soft)
    assert min(m["contrast_loss"], m["scale_error"], m["edge_error"]) > 0
    assert diagnose(soft)[0]["blur_proxy"] > diagnose(x)[0]["blur_proxy"]
    sharp = x + 0.4 * (x - soft)
    m, _ = evaluate(x, sharp)
    assert m["halo_excess"] > 0 and m["hf_excess"] > 0
    assert diagnose(sharp)[0]["halo_proxy"] > 0
    # Aumentar el contraste burla una métrica aislada.
    m, _ = evaluate(x, 2*x - 0.5)
    assert m["contrast_loss"] == 0 and m["mae"] == 0.25


def test_periodic_noise_and_straight_edge():
    x = step()
    grid = (np.indices(x.shape[:2]).sum(axis=0) % 2)[..., None] * np.ones_like(x)
    a, _ = diagnose(grid)
    assert a["repeat_proxy"] > 0.95 and a["near_nyquist"] > 0.45
    assert diagnose(x)[0]["repeat_proxy"] < 0.1
    noisy = np.clip(x + np.random.default_rng(5).normal(0, 0.04, x.shape), 0, 1)
    assert diagnose(noisy)[0]["noise_proxy"] > 0.01
    assert evaluate(x, noisy)[0]["hf_excess"] > 0.01
    assert evaluate(x, grid)[0]["hf_excess"] > 0.4
    # Un patrón auténtico también puede estar en la banda alta.
    assert evaluate(grid, grid)[0]["hf_excess"] == 0


@pytest.mark.parametrize("bad", [np.nan, np.inf, -0.1, 1.01])
def test_invalid_range(bad):
    x = step()
    with pytest.raises(ValueError):
        evaluate(x, x, threshold=bad)
    with pytest.raises(ValueError):
        evaluate(x, x, uncertainty=np.full(x.shape[:2], bad))
    x[0, 0, 0] = bad
    with pytest.raises(ValueError):
        diagnose(x)


def test_shapes():
    x = step()
    with pytest.raises(ValueError):
        evaluate(x, x[:7])
    with pytest.raises(ValueError):
        evaluate(x, x, uncertainty=x)
    for value in (x[:6], x[..., 0], x[..., :2], [], ["1"]):
        with pytest.raises(ValueError):
            diagnose(value)
