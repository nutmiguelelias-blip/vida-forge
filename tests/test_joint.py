"""Controles del empaquetado conjunto, independientes de la GPU."""
from itertools import product

import numpy as np
import pytest

from vida_forge.joint import JointReadings
from vida_forge.windows import WindowSensor


@pytest.mark.parametrize("m", [1, 2, 3, 7])
@pytest.mark.parametrize("r,e", [(0, 0), (1, 0), (0, 1), (1, 1), (2, 3)])
def test_every_pair_has_one_address(m, r, e):
    s = WindowSensor(m, r, e)
    codec = JointReadings(s)
    points = np.array(list(product(range(m+1), repeat=4)))
    written = []
    for ds in range(-r, r+1):
        for dy in range(-e, e+1):
            a, b = s.primary(points)+ds, s.auxiliary(points)+dy
            z = codec.pack(a, b)
            aa, bb = codec.unpack(z)
            np.testing.assert_array_equal(aa, a)
            np.testing.assert_array_equal(bb, b)
            np.testing.assert_array_equal(s.recover(aa, bb), points)
            written.append(z)
    np.testing.assert_array_equal(np.sort(np.concatenate(written)), np.arange(codec.alphabet))


def test_joint_field_widths_and_padding():
    c = JointReadings()
    assert c.alphabet == 9*2**32
    assert [c.bits(n) for n in (1, 2, 5, 100)] == [36, 71, 176, 3517]
    # Dos grupos independientes. El último dígito del alfabeto también es admisible.
    digits = np.array([0, c.alphabet-1, 3, 0, 31415926])
    assert len(c.to_bytes(digits)) == 22
    np.testing.assert_array_equal(c.from_bytes(c.to_bytes(digits), 5), digits)
    a, b = c.unpack(digits)
    np.testing.assert_array_equal(c.pack(a, b), digits)
    assert tuple(int(x) for x in c.unpack(0)) == (-1, -1)
    np.testing.assert_array_equal(c.sensor.recover(*c.unpack(c.alphabet-1)), [255]*4)


def test_large_error_bounds_and_shape():
    s = WindowSensor(255, 1020, 1020)
    c = JointReadings(s)
    z = np.array([[0, 1], [c.alphabet-2, c.alphabet-1]])
    np.testing.assert_array_equal(c.pack(*c.unpack(z)), z)
    assert c.bits() == 54


def test_reject_gaps_and_noncanonical_groups():
    c = JointReadings()
    for a, b in [(-2, 0), (-1, 3), (0, -2), (0, c.sensor.levels), (0, 1.), (0, [0])]:
        with pytest.raises(ValueError):
            c.pack(a, b)
    for code in (-1, c.alphabet, True, [2.], np.array([2**64-1], dtype=np.uint64)):
        with pytest.raises(ValueError):
            c.unpack(code)
    for raw in (b"", b"\xff"*5):
        with pytest.raises(ValueError):
            c.from_bytes(raw, 1)
    for digits in ([], [True], [-1], [c.alphabet]):
        with pytest.raises(ValueError):
            c.to_bytes(digits)
    with pytest.raises(ValueError):
        c.bits(0)
