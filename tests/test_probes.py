"""Comprobaciones cruzadas de separadores, máscaras de lectura y errores."""
from itertools import combinations, product
from math import gcd
import random

import pytest

from vida_forge import coded, probes


def direct_bad(mask, m, e):
    seen = set()
    for x in product(range(m+1), repeat=4):
        y = sum(a*b for a,b in zip(mask, x))
        for eta in range(-e, e+1):
            result = sum(x), y+eta
            if result in seen:
                return True
            seen.add(result)
    return False


def verify_pair(w, mask, m, e):
    a, b = w["x"], w["y"]
    assert a != b and sum(a) == sum(b)
    for x in (a, b):
        assert min(x) >= 0 and max(x) <= m
        center = sum(v*r for v, r in zip(mask, x))
        assert abs(center-w["shared_reading"]) <= e


def test_replay_fixed_and_adaptive():
    info = probes.subsets()
    assert info["sum_classes"] == [1,4,6,4,1]
    assert len(info["fixed"]) == info["worst"] == 3
    assert info["total"] == 28 and info["n"] == 16
    assert info["costs_by_sum"] == [0, 8, 12, 8, 0]
    for block in product(range(2), repeat=4):
        result, cost = probes.query(block, info["policy"])
        assert result == block and cost <= 3


def test_independent_search_small():
    for m in range(1, 5):
        for e in (0, 1):
            for p, q, w in combinations(range(1, 12), 3):
                mask = (0, p, q, w)
                expected = direct_bad(mask, m, e)
                assert coded.certificate(mask, m, e)["valid"] == (not expected)
                assert bool(probes.first_conflict(mask, m, e)) == expected
                if w < coded.lower_bound(m, e):
                    verify_pair(coded.capacity_witness(mask, m, e), mask, m, e)
    for m in range(1, 8):
        assert probes.minimum(m)["W"] == coded.exact_noiseless(m)


@pytest.mark.parametrize("e", [0,1,2,3])
def test_binary_bound(e):
    optimum = probes.minimum(1, e)
    assert optimum["W"] == 4*(2*e+1)


@pytest.mark.parametrize("m", range(1, 10))
def test_inverses(m):
    for e in (0, 1, 2):
        probe = coded.Probe(m, e)
        assert probe.mask[-1] == coded.exact_noiseless(m) * (2*e + 1)
        for block in product(range(m+1), repeat=4):
            s, y = probe.observe(block)
            _, y0 = probes.observe(block, m, e)
            for eta in range(-e, e+1):
                assert probe.recover(s, y+eta) == block
                assert probes.recover(s, y0+eta, m, e) == block


def test_diagonal_band_and_upper_bound():
    for m in range(1, 1001):
        n = m+1
        probe = coded.Probe(m)
        assert gcd(probe.p, n) == 1 and 2*probe.p <= n
        assert probe.q == coded.exact_noiseless(m)
        assert 2*(probe.q-probe.p) > n*m
        h = (m-1)//2
        cardinality = sum(min(m, h+n-b)-max(0, h-b)+1 for b in range(n))
        assert cardinality == coded.lower_bound(m)
        if m < 30:
            assert cardinality == len(set(coded.residue_set(m)))
        if m % 4 == 1 and m > 1:
            k = n//2
            assert n*(n+1) - k*k > coded.lower_bound(m)+1
            assert probe.q == 3*k*k+k+2


def test_collision_for_any_order_and_offset():
    rng = random.Random(65)
    for m, e in product(range(1, 13), range(4)):
        bound = coded.lower_bound(m, e)
        for _ in range(25):
            mask = tuple(rng.randrange(bound)+9 for _ in range(4))
            verify_pair(coded.capacity_witness(mask, m, e), mask, m, e)
            assert not coded.certificate(mask, m, e)["valid"]


def test_full_8_bit_difference_space():
    for e in (0,1):
        probe = coded.Probe(255, e)
        g = 2*e+1
        assert probe.mask == (0,127*g,256*g,49280*g)
        proof = coded.certificate(probe.mask, 255, e)
        assert proof == dict(valid=True, pairs=261121, blocks=4294967296)
        mask = (0,127*g,256*g,49280*g-1)
        verify_pair(coded.capacity_witness(mask, 255, e), mask, 255, e)
        assert not coded.certificate(mask, 255, e)["valid"]
    p = coded.Probe(255)
    s, v = p.observe((0, 1, 192, 0))
    assert (s, v) == (193, 49279)
    assert p.recover(s, v+1) == (192, 0, 0, 1)
    # Un error de solo una unidad en la suma puede cambiar el píxel sin peso.
    assert p.recover(s+1, v) == (1, 1, 192, 0)


def test_bad_range_refused():
    for m,e in ((0,0),(1,-1),(False,0),(2,0.25)):
        with pytest.raises(ValueError):
            coded.Probe(m,e)
    p = coded.Probe(255, 1)
    for x in ((-1,1,1,2),(1,256,5,1),(),(1,False,0,0)):
        with pytest.raises(ValueError):
            p.observe(x)
    for s,v in ((0,9),(1021,0),(-1,1),(4,1.5),(5,-100)):
        with pytest.raises(ValueError):
            p.recover(s,v)
