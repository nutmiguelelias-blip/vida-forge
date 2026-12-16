"""Pruebas del paquete distribuible, sin navegador ni conexiones de red."""
import re
import posixpath
from urllib.parse import urlsplit
from base64 import b64encode
from hashlib import sha256
from zipfile import ZipFile

import pytest

from scripts import package_site as site


@pytest.fixture(scope="module")
def bundle(tmp_path_factory):
    folder = tmp_path_factory.mktemp("portable")
    site.build(folder)
    return folder


def test_reproducible_and_checksums(bundle, tmp_path):
    site.build(tmp_path)
    expected = {"vida-forge-web.zip", "vida-forge-comparar.html",
                "vida-forge-medir.html", "vida-forge-ficha.html"}
    manifest = "SHA256SUMS.txt"
    for folder in (bundle, tmp_path):
        assert {file.name for file in folder.iterdir()} == expected | {manifest}
    for name in expected | {manifest}:
        assert (bundle / name).read_bytes() == (tmp_path / name).read_bytes()
    checks = (bundle / manifest).read_text().splitlines()
    assert sorted(checks) == sorted(
        f"{sha256((bundle / name).read_bytes()).hexdigest()}  {name}" for name in expected
    )


@pytest.mark.parametrize("name", ["comparar.html", "medir.html", "ficha.html"])
def test_embedded_assets_and_policy(bundle, name):
    page = (bundle / f"vida-forge-{name}").read_text(encoding="utf8")
    assert (site.ROOT / "LICENSE").read_text(encoding="utf8") in page
    assert "unsafe-inline" not in page
    assert "connect-src 'none'" in page
    assert '<link rel="stylesheet"' not in page
    assert "<script defer" not in page
    assert f'href="{site.BASE}index.html"' in page
    for href in re.findall(r'<a [^>]*href="([^"]+)"', page):
        assert href.startswith(("https://", "#"))
    css, js = site.PORTABLE[name]
    for tag, paths in (("style", ("web/viewer.css", css)), ("script", js)):
        blocks = re.findall(f"<{tag}>(.*?)</{tag}>", page, re.S)
        assert blocks == [(site.ROOT / path).read_text(encoding="utf8") for path in paths]
        policy = re.search(rf"{tag}-src ([^;]+);", page).group(1)
        assert policy.split() == [
            "'sha256-" + b64encode(sha256(block.encode()).digest()).decode() + "'"
            for block in blocks
        ]


def test_local_links_and_allowlist(bundle):
    with ZipFile(bundle / "vida-forge-web.zip") as archive:
        names = archive.namelist()
        assert names == sorted(set(names))
        assert "LICENSE" in names and "docs/figures/README.md" in names
        assert b"Ko-fi" in archive.read("LEEME-README.txt")
        assert b"https://ko-fi.com/01393067" in archive.read("index.html")
        for name in names:
            if name == "LEEME-README.txt":
                continue
            assert archive.read(name) == (site.ROOT / name).read_bytes()
            if name.endswith(".html"):
                for link in re.findall(r'(?:href|src)="([^"]+)"', archive.read(name).decode()):
                    if not link.startswith(("https://", "data:", "#")):
                        # En web/ la página resuelve el enlace desde su propia carpeta.
                        path = posixpath.join(posixpath.dirname(name), urlsplit(link).path)
                        assert posixpath.normpath(path) in names, (name, link)
            elif name.endswith(".png"):
                assert name.startswith(("web/demo/", "docs/figures/"))
            else:
                assert name.endswith((".css", ".js")) or name in ("LICENSE", "docs/figures/README.md")
        assert len([n for n in names if n.startswith("web/demo/") and n.endswith(".png")]) == 20
        assert len([n for n in names if n.startswith("docs/figures/") and n.endswith(".png")]) == 35


def test_unlisted_files_are_excluded(tmp_path, monkeypatch):
    source = tmp_path / "source"
    for name in site.site_files():
        path = source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"" if name.endswith(".png") else (site.ROOT / name).read_bytes())
    extras = ["web/demo/extra.png", "docs/figures/extra.png", "web/model.safetensors"]
    for name in extras:
        (source / name).write_bytes(b"private-marker")
    monkeypatch.setattr(site, "ROOT", source)
    site.build(tmp_path / "out")
    with ZipFile(tmp_path / "out/vida-forge-web.zip") as archive:
        assert set(extras).isdisjoint(archive.namelist())


def test_reject_repo_destination():
    with pytest.raises(ValueError, match="fuera"):
        site.build(site.ROOT)
