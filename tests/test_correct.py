import json

import numpy as np
import pytest

from vida_forge.correct import correct_local, preserve_patch, select_candidates
from vida_forge.restore import forward


def scene(value):
    return np.full((8, 8, 3), value, dtype=np.float32)


def verify(x):
    return {"dark": 1 - float(x[0, 0, 0]), "spill": float(x[7, 7, 0])}


def test_rank_budget_no_extra_generation():
    def candidates():
        yield scene(1)
        for level in (0.5, 0.75, 0.75):
            x = scene(level)
            x[-1, -1] = 0.125
            yield x
        pytest.fail("Budget exceeded")

    r = select_candidates(scene(0), candidates(), verify, primary="dark",
                          tolerances={"spill": 0.125}, min_gain=0.3)
    assert r.reason == "budget" and r.best_index == 3
    assert r.history[1]["violations"] == ["spill"]
    assert r.losses == {"dark": 0.25, "spill": 0.125}
    json.dumps(r.history, allow_nan=False)


def test_missing_observation():
    for judge in (None, lambda x: {}, lambda x: {"dark": np.nan}):
        r = correct_local(scene(0), None, None, judge, primary="dark")
        assert r.reason == "no_observation" and r.best_index == 0


def test_missing_secondary_cannot_win():
    r = select_candidates(scene(0), [scene(1)],
                          lambda x: {"dark": 0} if x.any() else verify(x), primary="dark")
    assert r.reason == "exhausted" and r.history[1]["reason"] == "no_observation"
    assert r.best_index == 0


def test_local_mask_mutation_and_stop():
    initial = scene(0)
    mask = np.eye(8, dtype=bool)
    mask[-1, -1] = False

    def propose(img, area, step):
        area[:] = True
        img[:] = 0.75 if step == 1 else 0.25
        return img

    def check(img):
        v = verify(img)
        img[:] = 1
        return v

    r = correct_local(initial, lambda img, step: mask, propose, check, primary="dark")
    assert r.best_index == 1 and r.reason == "stalled" and len(r.history) == 3
    assert not initial.any() and mask.sum() == 7
    assert np.all(r.image[mask] == 0.75)
    assert r.image[~mask].tobytes() == initial[~mask].tobytes()


def test_no_cumulative_regression():
    r = correct_local(scene(0), np.ones((8, 8), bool), lambda img, m, n: scene(n / 8),
                      verify, primary="dark", tolerances={"spill": 0.125}, patience=2)
    assert r.best_index == 1 and r.reason == "stalled"
    assert [s["reason"] for s in r.history[2:]] == ["regression"] * 2


def test_equal_observations_give_no_gain():
    params = dict(kind="down2", height=8, width=8)
    a = scene(0)
    a[::2] = 1
    b = 1 - a
    y = forward(a, params)
    np.testing.assert_array_equal(y, forward(b, params))

    def objective(x):
        return {"mae": np.abs(forward(x, params) - y).mean()}

    r = select_candidates(scene(0.5), [a, b], objective, primary="mae")
    assert r.best_index == 0
    assert all(s["reason"] == "no_gain" for s in r.history[1:])


def test_patch_exact_and_already_correct():
    x = scene(0.25)
    patch = np.random.default_rng(17).integers(2, size=(3, 4, 1)).repeat(3, 2).astype("f")
    r = preserve_patch(x, patch, 1, 4)
    expected = x.copy()
    expected[1:4, 4:8] = patch
    np.testing.assert_array_equal(r.image, expected)
    assert r.history[0]["losses"]["wrong_pixels"] == 12
    assert r.losses["wrong_pixels"] == 0
    assert preserve_patch(r.image, patch, 1, 4).best_index == 0
    with pytest.raises(ValueError):
        preserve_patch(x, patch, 1, 5)


def test_mask_and_parameter_guards():
    x = scene(0)
    r = correct_local(x, np.zeros((8, 8), bool), None, verify, primary="dark")
    assert r.reason == "empty_mask"
    for mask in (np.ones((8, 8)), np.ones((8, 9), bool)):
        with pytest.raises(ValueError):
            correct_local(x, mask, None, verify, primary="dark")
    for kwargs in (dict(budget=-1), dict(min_gain=-1), dict(tolerances={"typo": 0.1})):
        with pytest.raises(ValueError):
            select_candidates(x, [], verify, primary="dark", **kwargs)
