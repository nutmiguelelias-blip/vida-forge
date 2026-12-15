"""Pruebas sin PyTorch, pesos, GPU o conexión."""

import json
from types import SimpleNamespace

import pytest
from PIL import Image

from vida_forge import flux


@pytest.fixture
def stub(monkeypatch):
    calls = []
    monkeypatch.setattr(flux, "_generator", lambda seed: seed)

    def pipeline(**kwargs):
        calls.append(kwargs)
        if kwargs["image"] is not None:
            kwargs["image"].paste("blue", (0, 0, 64, 64))
        output = Image.new("RGB", (kwargs["width"], kwargs["height"]), "red")
        return SimpleNamespace(images=[output])

    return pipeline, calls


@pytest.mark.parametrize("variant,steps,guide", [("fast", 4, 1), ("base", 50, 4)])
def test_contract(stub, variant, steps, guide):
    pipe, calls = stub
    images, logs = flux.generate(pipe, "texto privado", seed=1, count=2,
                                 width=96, height=64, variant=variant)
    assert [im.size for im in images] == [(96, 64)] * 2
    assert [c["generator"] for c in calls] == [1, 2]
    assert [record["seed"] for record in logs] == [1, 2]
    assert all(c["num_inference_steps"] == steps and c["guidance_scale"] == guide for c in calls)
    assert calls[0]["image"] is None
    assert logs[0]["pipeline_source"] == "injected"
    assert "texto privado" not in json.dumps(logs)


def test_protected_pixels(stub):
    pipe, _ = stub
    image = Image.new("RGB", (64, 64), "green")
    mask = Image.new("L", image.size)
    mask.putpixel((3, 6), 255)
    expected = image.copy()
    expected.putpixel((3, 6), (255, 0, 0))
    outputs, records = flux.generate(pipe, "edit", seed=42, image=image, mask=mask)
    assert outputs[0].tobytes() == expected.tobytes()
    assert image.getpixel((0, 0)) == (0, 128, 0)
    assert records[0]["candidate_sha256"] != records[0]["output_sha256"]


@pytest.mark.parametrize("invalid", [
    dict(width=65), dict(height=32), dict(width=2048), dict(width=64, height=528),
    dict(count=0), dict(count=9), dict(variant="other"), dict(guidance=4),
    dict(steps=0), dict(mask=Image.new("L", (64, 64), 255)),
    dict(image=Image.new("RGB", (64, 64)), width=96),
    dict(image=Image.new("RGB", (64, 64)), mask=Image.new("L", (64, 64), 1)),
    dict(image=Image.new("RGB", (64, 64)), mask=Image.new("L", (96, 64), 255)),
])
def test_reject_before_call(stub, invalid):
    pipe, calls = stub
    with pytest.raises(ValueError):
        flux.generate(pipe, "test", seed=42, **invalid)
    assert calls == []


def test_wrong_output_size(stub):
    def broken(**kwargs):
        return SimpleNamespace(images=[Image.new("RGB", (64, 96))])

    with pytest.raises(ValueError, match="dimensiones"):
        flux.generate(broken, "test", seed=0, image=Image.new("RGB", (64, 64)))
