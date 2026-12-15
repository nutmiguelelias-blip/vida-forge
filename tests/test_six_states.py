"""Verificación exacta sobre estados sintéticos."""
from fractions import Fraction as F
from itertools import product

from scripts.six_states import solve, STATES, move, PRIOR, loss


def replay(case):
    # Calculamos por separado la probabilidad conjunta del estado y la conversación.
    total = F(0)
    e = F(case["error"])
    for answers in product((0, 1), repeat=case["T"]):
        node = case["policy"]
        joint = [F(1, 6)] * 6
        for y in answers:
            j = node["pixel"]
            joint = [p * (1-e if x[j] == y else e) for p, x in zip(joint, STATES)]
            node = node.get("after", {}).get(str(y))
        for j in range(4):
            mean = sum(p*x[j] for p, x in zip(joint, STATES)) / sum(joint)
            total += sum(p*(mean-x[j])**2 for p, x in zip(joint, STATES)) / 4
    return total


def test_exact_static():
    for t in range(1, 5):
        case = solve(t, F(1, 6))
        r = {k: F(v["fraction"]) for k, v in case["risk"].items()}
        assert case["fixed_plans"] == 4**t
        assert replay(case) == r["adaptive"] == r["greedy"]
        assert r["adaptive"] <= r["fixed"] <= min(r["uniform_random"], r["repeat_first"])
        assert (r["adaptive"] == r["fixed"]) == (t < 4)
    assert r["fixed"] == F(6685, 56628)
    assert r["adaptive"] == F(4650245, 40375764)
    assert case["cost_per_path"]["total_bits_explicit"] == 12


def test_motion():
    assert loss(PRIOR) == F(1, 4)
    w = move((1, 0, 0, 0, 0, 0), F(0), F(1))
    assert STATES[w.index(max(w))] == (1, 0, 1, 0)
    turn = solve(4, F(1, 6), F(0), F(1))["risk"]
    assert turn["fixed"] == turn["repeat_first"]
    assert F(turn["adaptive"]["fraction"]) == F(4650245, 40375764)
    cut = solve(3, F(1, 6), F(1))["risk"]
    assert cut["adaptive"] == cut["fixed"] == cut["fixed_reset"]
    assert cut["adaptive"] == solve(1, F(1, 6))["risk"]["fixed"]
    assert cut["fixed_ignore_motion"]["value"] > 0.25


def test_noise_and_partial_change():
    assert solve(3, F(1, 2))["risk"]["adaptive"]["fraction"] == "1/4"
    assert solve(3, F(0))["risk"]["fixed"]["value"] == 0
    assert round(solve(4, F(1, 10))["relative_drop_percent"]["value"], 5) == 4.95933
    partial = solve(3, F(1, 6), F(1, 10))
    assert round(partial["relative_drop_percent"]["value"], 5) == 0.57647
    mixed = solve(4, F(1, 6), F(1, 10), F(1, 2))["risk"]
    assert mixed["adaptive"] == mixed["greedy"]
    assert mixed["adaptive"]["value"] < mixed["fixed"]["value"]
