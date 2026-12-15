"""Prueba independiente por enumeración directa de las 5 observaciones."""
import random
from collections import defaultdict
from itertools import product

import pytest

from vida_forge.ticket import FiberCodec, bits


@pytest.mark.parametrize("m", (1, 2, 3, 7))
@pytest.mark.parametrize("channel", ("S", "R", "C", "D", "Q"))
def test_fibers_exhaustive(channel, m):
    codec = FiberCodec(channel, m)
    groups = defaultdict(list)
    for p in product(range(m + 1), repeat=4):
        a, b, c, d = p
        s = sum(p)
        y = {"S": (s,), "R": (s, a + b), "C": (s, a + b, a + c),
             "D": (s, a + b, a + c, a + d), "Q": (s // 4,)}[channel]
        groups[y].append(p)
    for y, blocks in groups.items():
        if channel == "Q":
            blocks.sort(key=lambda p: (sum(p), p))
        assert codec.count(y) == len(blocks)
        for i, block in enumerate(blocks):
            assert codec.rank(block) == (y, len(blocks), i)
            assert codec.unrank(y, i) == block
        for invalid in (-1, len(blocks), 1.5, True):
            with pytest.raises(ValueError):
                codec.unrank(y, invalid)
        for start in range(0, len(blocks), 64):
            batch = tuple(blocks[start:start+64])
            assert codec.unpack(*codec.pack(batch)) == batch


@pytest.mark.parametrize("k", "SRCDQ")
def test_random_bytes_and_extremes(k):
    codec = FiberCodec(k)
    rng = random.Random(67866)
    seq = [tuple(rng.randrange(256) for _ in range(4)) for _ in range(5000)]
    seq += list(product((0, 1, 254, 255), repeat=4))
    for j in range(0, len(seq), 64):
        group = tuple(seq[j:j + 64])
        ys, raw = codec.pack(group)
        assert codec.unpack(ys, raw) == group
        with pytest.raises(ValueError):
            codec.unpack(ys, raw + b"\0")
        if raw:
            with pytest.raises(ValueError):
                codec.unpack(ys, raw[:-1])


def test_cardinality_and_padding():
    codec = FiberCodec("S", 1)
    y = ((2,),) * 64
    assert 2**165 < 6**64 <= 2**166
    assert codec.lengths(y) == (192, 166)
    for i in (6**64, 1 << 166, 2**168 - 1):
        with pytest.raises(ValueError):
            codec.unpack(y, i.to_bytes(21, "big"))
    assert codec.unpack(y, (6**64 - 1).to_bytes(21, "big")) == ((1, 1, 0, 0),) * 64
    for k, y, n in (("S", (510,), 11184896), ("Q", (127,), 44738051),
                    ("R", (510, 255), 65536), ("C", (510, 255, 255), 256),
                    ("D", (510, 255, 255, 0), 1)):
        assert FiberCodec(k).count(y) == n
    assert bits(11184896**64) + 640 == bits(44738051**64) + 512 == 2139


def test_impossible_summary_and_empty_ticket():
    for k, invalid in (("S", (1021,)), ("Q", (-1,)), ("R", (1, 2)),
                       ("C", (0, 1, 0)), ("D", (3, 1, 1, 1 + 1)),
                       ("D", (0, 0, 0, 2)), ("C", (0, 0)), ("S", (False,))):
        with pytest.raises(ValueError):
            FiberCodec(k).count(invalid)
    for k, m in (("S", 0), ("Q", 256), ("AB", 5), ("R", True)):
        with pytest.raises(ValueError):
            FiberCodec(k, m)
    for k in "SRCDQ":
        codec = FiberCodec(k)
        assert codec.pack([]) == ((), b"")
        assert codec.unpack([], b"") == ()
        for block in [(256, 0, 0, 0), (-1, 0, 0, 0), (3, 4, 5)]:
            with pytest.raises(ValueError):
                codec.rank(block)
    assert FiberCodec("C").pack([(0, 0, 0, 0)])[1] == b""
    with pytest.raises(ValueError):
        bits(0)
