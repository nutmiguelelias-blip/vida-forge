import base64
import csv
import io
import re

import pytest
from PIL import Image, PngImagePlugin

from scripts.blind_review import build


def test_blind_pairs(tmp_path):
    roots = [tmp_path / name for name in ("MethodOne", "MethodTwo")]
    metadata = PngImagePlugin.PngInfo()
    metadata.add_text("Author", "PrivateNote")
    for method, root in enumerate(roots, 1):
        root.mkdir()
        for scene in range(1, 9):
            Image.new("RGB", (5, 7), (method, scene, 0)).save(
                root / f"Secret{scene}.PNG", pnginfo=metadata)
    out = tmp_path / "review"
    build(*roots, out, 12)
    build(*roots, tmp_path / "repeat", 12)
    assert {p.name for p in out.iterdir()} == {"review.html", "key.csv"}
    for path in out.iterdir():
        assert path.read_bytes() == (tmp_path / "repeat" / path.name).read_bytes()
        for secret in ("MethodOne", "MethodTwo", "PrivateNote", "Secret", str(tmp_path)):
            assert secret not in path.read_text(encoding="utf-8")
    page = (out / "review.html").read_text(encoding="utf-8")
    with (out / "key.csv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert sorted(int(row["scene"]) for row in rows) == list(range(1, 9))
    assert {row["A"] for row in rows} == {"1", "2"}
    assert "default-src 'none'" in page and "https:" not in page
    assert "batch,pair,choice" in page and "BATCH_ID" not in page
    for option in ("A", "B", "tie", "unsure"):
        assert page.count(f'value="{option}"') == len(rows)
    images = re.findall('src="data:image/png;base64,([^"]+)"', page)
    assert len(images) == 2 * len(rows)
    for pair, row in enumerate(rows, 1):
        assert row["batch"] in page and row["pair"] == str(pair)
        assert {row["A"], row["B"]} == {"1", "2"}
        for i, side in enumerate("AB"):
            raw = base64.b64decode(images[2 * (pair - 1) + i])
            with Image.open(io.BytesIO(raw)) as image:
                assert not image.info
                assert image.getpixel((0, 0)) == (int(row[side]), int(row["scene"]), 0)
    with pytest.raises(FileExistsError):
        build(*roots, out, 13)


def test_invalid_inputs(tmp_path):
    first, second, out = [tmp_path / x for x in ("first", "second", "out")]
    first.mkdir()
    second.mkdir()
    with pytest.raises(ValueError):
        build(first, second, out, 1)
    Image.new("RGB", (5, 5)).save(first / "x.png")
    with pytest.raises(ValueError):
        build(first, second, out, 1)
    for mode, size in [("RGBA", (5, 5)), ("RGB", (3, 3))]:
        Image.new(mode, size).save(second / "x.png")
        with pytest.raises(ValueError):
            build(first, second, out, 1)
    assert not out.exists()
    Image.new("RGB", (5, 5)).save(second / "x.png")
    with pytest.raises(ValueError):
        build(first, second, first / "out", 1)
