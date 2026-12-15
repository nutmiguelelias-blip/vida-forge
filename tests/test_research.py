import numpy as np
import pytest
from PIL import Image

from scripts.clock_control import independent_read, render
from scripts.controls import controls
from scripts.registration_check import bits
from scripts.reflections import render as render_mirror
from vida_forge.clockface import read_clock, correct_time, angles, distance
from vida_forge.scenes import poster, bookshelf, SCENE_SEED
from vida_forge.registration import pilot_mask, register_pilots, assess_lattice
from vida_forge.typography import find_labels, correct_labels


def test_clock_correction_has_a_second_reader_and_a_guard():
    before, geometry = render(1234, 10, 10)
    assert angles(10,37) == (318.5,222.)
    a = read_clock(before)
    after, proof = correct_time(before)
    assert proof["accepted"] and proof["digit_fragments_unchanged"]
    y,x = np.indices((before.height,before.width))
    annulus = np.hypot(x-a.x, y-a.y) > .62*a.radius
    assert np.array_equal(np.asarray(before)[annulus],np.asarray(after)[annulus])
    check = independent_read(after, geometry)
    assert max(distance(a,b) for a,b in zip(angles(10,37),check)) < 3


def test_clock_invalid_and_blank_inputs():
    for h,m in [(0,60),(-1,0),(24,1)]:
        with pytest.raises(ValueError):
            angles(h,m)
    x = Image.new("RGB",(256,256),"white")
    y, info = correct_time(x)
    assert not info["accepted"] and x.tobytes() == y.tobytes()


def test_registration_never_receives_a_full_key_and_handles_negative():
    image, _ = poster()
    photo = np.asarray(image,np.float32)/255
    gold = bits(SCENE_SEED)
    with pytest.raises(ValueError):
        register_pilots(photo, gold,96,96,6)
    candidate = gold.copy()
    candidate[~pilot_mask()] ^= 1
    a = assess_lattice(photo,gold,96,96,6)
    b = assess_lattice(photo,candidate,96,96,6)
    assert a["accepted"] and a["aligned_wrong"] == 0 and b["aligned_wrong"] == 144
    for k in ("x","y","pitch_x","pitch_y","null_union_bound"):
        assert a[k] == b[k]
    assert not assess_lattice(photo,bits(555),96,96,6)["accepted"]


def test_book_refusal_and_procedural_reference():
    photo,boxes = bookshelf()
    assert len(boxes) == 10 and not find_labels(photo)
    im, result = correct_labels(photo, None)
    assert not result["accepted"] and im.tobytes()==photo.tobytes()
    _, stats = render_mirror(128)
    assert stats["red_occluded_by_blue"] > 0
    assert min(stats["ray_counts"][k] for k in ("water_red","water_blue","mirror_red","mirror_blue")) > 0


def test_abstention_and_sharpness_controls():
    r = controls()
    assert r["abstention"]["reject_all"]["bit_risk"] is None
    assert r["abstention"]["keep_one"]["bit_coverage"] == 1/256
    assert r["nullspace"]["midpoint_mse_over_pair"] == 1/64
    assert r["nullspace"]["guess_mse_over_pair"] == 1/32
    assert r["attacks"]["noise"]["fools_sharpness"]
