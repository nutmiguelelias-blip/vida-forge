"""Fichas locales, corrupción, archivos opacos y guardado sin reemplazo."""
from hashlib import sha256
from io import BytesIO
import random
import zlib

from PIL import Image, PngImagePlugin
import pytest

from scripts.ficha import main
from vida_forge import sidecar as s


def fixture(seed=61):
    image = Image.frombytes("RGB", (96, 64), random.Random(seed).randbytes(96 * 64 * 3))
    return image


def png(x, metadata=False):
    dst = BytesIO()
    info = PngImagePlugin.PngInfo()
    if metadata:
        info.add_text("source", "synthetic")
    x.save(dst, "PNG", pnginfo=info)
    return dst.getvalue()


@pytest.mark.parametrize("before,after", [
    (b"", b""), (b"original", b""), (b"", b"edited"),
    (b"II*\x00" + random.Random(8).randbytes(2048), b"\xff\xd8\xff\xd9"),
    (b"a" * 5000, b"b" * 4000), (b"abc" * 761, b"abc" * 180),
    (b"\x89PNG\r\n\x1a\nbroken", b"\x89PNG\r\n\x1a\nnonimage"),
])
def test_file_roundtrip(before, after):
    for enabled in (True, False):
        t = s.make_ticket(before, after, png=enabled)
        assert s.inspect_ticket(t)["original_sha256"] == sha256(before).hexdigest()
        assert len(t) <= len(before) + 112
        assert s.restore(after, t) == before
        for bad in (t[:5], t[1:], t + b"x", t[:-1]):
            with pytest.raises(ValueError):
                s.restore(after, bad)
        with pytest.raises(ValueError):
            s.restore(after + b"A", t)


def test_binary_damage_every_byte():
    before = random.Random(81).randbytes(128)
    after = bytes(reversed(before))
    t = s.make_ticket(before, after)
    for i in range(len(t)):
        changed = t[:i] + bytes([t[i] ^ 32]) + t[i+1:]
        with pytest.raises(ValueError):
            s.restore(after, changed)
    with pytest.raises(ValueError):
        s.restore(before, t)
    # Alterar un byte y volver a calcular solo la suma del contenedor tampoco sirve.
    changed = t[:20] + bytes([t[20] ^ 1]) + t[21:-32]
    with pytest.raises(ValueError, match="huella"):
        s.restore(after, changed + sha256(changed).digest())


def test_tight_limits_and_canonical():
    x, y = b"1234", b"5678"
    for mode, invalid in [(0, b"a"), (1, b"34"), (2, b"n"), (3, b""),
                          (4, b""), (6, b""), (7, b"")]:
        with pytest.raises(ValueError):
            s.restore(y, s._seal(mode, x, y, invalid))
    for data in (zlib.compress(b"U" * 3000000), zlib.compress(x) + b"s",
                 zlib.compress(x)[:-1], b""):
        with pytest.raises(ValueError):
            s._inflate(data, 4)
    with pytest.raises(ValueError):
        s.restore(y, s._seal(4, x*3, y, s.PAIR.pack(4, 3)))
    with pytest.raises(ValueError):
        s._check(b"abc", 2)
    with pytest.raises(ValueError):
        s._rgb(s.PNG + b"\0\0\0\rIHDR" + s.PAIR.pack(99999, 99999) + b"\x08\x02" + bytes(7))


def test_modes_and_metadata():
    image = fixture()
    before = png(image)
    image.paste((0, 0, 0), (9, 8, 11, 12))
    after = png(image)
    seen = set()
    for mode, payload in s._candidates(before, after, True):
        seen.add(mode)
        t = s._seal(mode, before, after, payload)
        if len(t) <= len(before) + s.EXTRA:
            assert s.restore(after, t) == before
    assert seen == {1, 2, 3, 4, 5, 6}
    compact = s.make_ticket(before, after, png=True)
    assert not s.inspect_ticket(compact)["portable"] and len(compact) < len(before)//4
    assert s.inspect_ticket(s.make_ticket(before, after))["portable"]
    for file in (png(fixture(), True), png(fixture().convert("RGBA")), png(fixture().crop((0, 0, 9, 9)))):
        t = s.make_ticket(file, after, png=True)
        assert s.inspect_ticket(t)["portable"] and s.restore(after, t) == file
    jpg = BytesIO()
    fixture().save(jpg, "JPEG")
    j = jpg.getvalue()
    assert s.restore(after, s.make_ticket(j, after, png=True)) == j


def test_splice_and_cli(tmp_path, capsys):
    a, b = random.Random(9).randbytes(78000), random.Random(10).randbytes(67000)
    original, edited = a + b"original chars" + b, a + b"replacement" + b
    assert s.inspect_ticket(s.make_ticket(original, edited))["method"] == "splice"
    p, q, t, out = (tmp_path / f for f in ("x.raw", "edit.bin", "t.vft", "orig.raw"))
    p.write_bytes(original)
    q.write_bytes(edited)
    main(["make", "--original", str(p), "--edited", str(q), "--out", str(t)])
    main(["inspect", "--ticket", str(t)])
    assert str(p) not in capsys.readouterr().out
    command = ["restore", "--ticket", str(t), "--edited", str(q), "--out", str(out)]
    q.write_bytes(b"wrong")
    with pytest.raises(SystemExit):
        main(command)
    assert not out.exists()
    q.write_bytes(edited)
    main(command)
    assert out.read_bytes() == original
    out.write_bytes(b"keep")
    with pytest.raises(SystemExit):
        main(command)
    assert out.read_bytes() == b"keep"
    assert not list(tmp_path.glob(".vft-*"))
