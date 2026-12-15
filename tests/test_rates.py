"""Controles de G32 en material sintético ajeno al examen."""
import numpy as np
import pytest

from scripts.rate_calibrate import controls
from vida_forge import rate16
from vida_forge import rates as r
from vida_forge import small_channel as sc
from vida_forge.window_policy import named_seed, constrain, pack
from vida_forge.windows import blocks


def test_masks_against_all_binary_words():
    record = controls()
    assert record["masks"] == 65536
    assert record["errors_checked"] == 196608
    assert record["exact"] == 21845 and record["dropped"] == 43691
    assert record["false_activations"] == 0
    assert record["largest_reading"] == 65534
    masks, positions = rate16.catalog()
    for i, mask in enumerate(masks):
        # Índice definido también en Vida.Mask16.palabra, comprobado en Lean.
        assert mask == (64*(i//21)+rate16.SUFFIXES[i%21] if i < 21504
                        else 64*(i-21504)+47)
        assert positions[mask] == i


def test_packet_and_rotation():
    masks = np.arange(65536)
    requested = (masks[:, None] & (1 << np.arange(16))) != 0
    pos = rate16.grouped_indices(requested.size)
    on = np.empty(requested.size, bool)
    on[pos] = requested
    value = np.arange(requested.size) % 600
    for noise in (-1, 0, 1):
        raw = rate16.encode_packet(on, value, np.full(len(masks), noise))
        assert len(raw)*8 == on.size
        received = rate16.decode_packet(raw, on.shape)
        assert not np.any(received & ~on)
        count = np.count_nonzero((received != on)[pos], axis=-1)
        assert np.bincount(count).tolist() == [21845, 43691]
    with pytest.raises(ValueError):
        rate16.decode_packet(bytes((255,255)), (16,))


def test_physical_cost_and_morton():
    assert [r.capacity(b) for b in range(9, 0, -1)] == [170,85,42,21,10,5,2,1,0]
    assert r.capacity(16) == 21845
    assert np.array_equal(np.sort(r.sequence()), np.arange(r.N))
    assert r.group_count(1) == 1820
    for b in range(1, 10):
        groups = list(r.group_parts(b))
        assert np.array_equal(np.concatenate([x.ravel() for _,x,_ in groups]), r.sequence())
        assert sum(len(x) for _,x,_ in groups) == r.group_count(b)
        for _, x, size in groups:
            assert x.shape[1]*(size-1)+1 <= 169
    assert r.budget("packet", 1)["fields"] == 1024
    assert r.budget("group", 1)["unused_bits"] == 4
    assert r.budget("sparse", 1)["alignment_bits"] == 4
    assert r.budget("matched", 1)["bytes_extra"] == 0
    assert r.budget("fixed", 10)["bytes_extra"] == 18633
    assert r.budget("none", 0)["wire_bytes"] == 61440
    for f, b in r.ALL:
        item = r.budget(f,b)
        assert item["total_bits"] <= item["total_reserved"]
        assert (item["wire_bytes"] * 8 == item["total_bits"]
                + item["alignment_bits"] + item["transmitted_reserve"])
    with pytest.raises(ValueError):
        r.budget("field", 1)


def test_identity_at_nine_and_abstentions():
    rng = np.random.default_rng(419122)
    order = [0, *rng.permutation(np.arange(1, 169))]
    x = rng.integers(0, 256, (256, 256, 3), dtype=np.uint8)
    y = blocks(x).sum(-1, dtype=np.int64) + rng.integers(-1, 2, (128, 128, 3))
    source = r.Sender(x, order)
    rid = "artificial"
    base = constrain(sc.repeated(y), y)
    prior = constrain(rng.integers(0, 256, x.shape, dtype=np.uint8), y)
    noise = np.random.default_rng(named_seed("g31", rid)).integers(-1, 2, (128, 128))
    original = sc.encode(x, noise)
    record = {}
    for family, b in r.CANDIDATES:
        msg = source.encode(family, b, rid)
        assert len(msg) == r.budget(family,b)["bytes_extra"]
        predicted = r.receive(y, msg, family, b, order)
        guided = r.receive(y, msg, family, b, order, prior)
        labels, active = r.read_indices(msg, family, b, order)
        assert not np.any(labels[~active])
        assert np.array_equal(blocks(guided)[~active], blocks(prior)[~active])
        for a in (predicted, guided):
            assert np.max(np.abs(blocks(a).sum(-1, dtype=np.int64) - y)) <= 1
        def loss(arr):
            return ((blocks(arr).astype(np.int64)-blocks(x))**2).sum(axis=(-2,-1))
        assert not np.any(loss(predicted) > loss(base))
        if b == 9:
            assert msg == original + bytes(201)
            assert np.array_equal(sc.decode(y, original), predicted)
            assert np.array_equal(sc.decode(y, original, prior=prior), guided)
        if family in ("ideal", "packet") or (family == "field" and b in (2,3)):
            record[family,b] = (labels, active, predicted)
    assert np.array_equal(record["field",2][2], base)
    assert np.array_equal(record["field",3][2], record["ideal",1][2])
    assert not (record["packet",1][1] & ~record["ideal",1][1]).any()
    assert np.all(loss(record["packet",1][2]) >= loss(record["ideal",1][2]))


def test_reject_out_of_alphabet():
    order = list(range(169))
    for width in range(2, 10):
        data = pack(np.full(16384, (1 << width)-1), width)
        if width == 9:
            data += bytes(201)
        with pytest.raises(ValueError):
            r.read_indices(data, "field", width, order)
    with pytest.raises(ValueError):
        r.read_indices(bytes(18632)+b"x", "sparse", 9, order)
    with pytest.raises(ValueError):
        r.alphabet([0]*169, 10)
    with pytest.raises(ValueError):
        r.read_indices(bytes(2048), "field", 1, order)


def test_neutral_calibration_orders_ties_by_id():
    x = np.full((256, 256, 3), 135, np.uint8)
    order, marginal = r.calibrate([x])
    assert order == list(range(169))
    assert marginal == [0]*169
