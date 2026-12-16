"""Examinar también el ZIP ampliado y las ocho herramientas individuales."""
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import PurePosixPath
import posixpath
from urllib.parse import urlsplit
from zipfile import ZipFile

from scripts import lab_release as release, package_site as site


class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.local = []

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name not in ("href", "src") or not value:
                continue
            target = urlsplit(value)
            if not target.scheme and target.path:
                self.local.append(target.path)


def test_current_release(tmp_path):
    target = tmp_path / "out"
    release.build(target)
    names = {"comparar", "medir", "ficha", "decidir", "lecturas", "nativas", "peso", "evidencia", "redondeo"}
    keep = {f"vida-forge-{name}.html" for name in names} | {"vida-forge-web.zip"}
    check = (target / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines()
    assert sorted(check) == sorted(f"{sha256((target/n).read_bytes()).hexdigest()}  {n}" for n in keep)
    for name in names:
        reader = Assets()
        reader.feed((target / f"vida-forge-{name}.html").read_text(encoding="utf8"))
        assert reader.local == [], name

    with ZipFile(target / "vida-forge-web.zip") as z:
        files = set(z.namelist())
        assert files == set(site.site_files()) | set(release.PAPERS) | {"SHA256SUMS.txt", "LEEME-README.txt"}
        assert len(release.PAPERS) == 10
        for name in release.PAPERS:
            assert z.read(name).startswith(b"%PDF-")
        for name in sorted(files):
            if name.endswith(".html"):
                reader = Assets()
                reader.feed(z.read(name).decode("utf8"))
                for link in reader.local:
                    relative = PurePosixPath(name).parent / link
                    assert posixpath.normpath(relative) in files, (name, link)
        check = z.read("SHA256SUMS.txt").decode("ascii").splitlines()
        assert sorted(check) == sorted(
            f"{sha256(z.read(n)).hexdigest()}  {n}" for n in files - {"SHA256SUMS.txt"}
        )
