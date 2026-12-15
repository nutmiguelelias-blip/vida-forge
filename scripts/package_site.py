"""Paquete de archivos estáticos y comparador portátil, sin modelos ni fotos fuente."""
from pathlib import Path
from hashlib import sha256
from base64 import b64encode
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import argparse

BASE = "https://nutmiguelelias-blip.github.io/vida-forge/"
ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return (ROOT/name).read_text(encoding="utf-8")


def build(dest):
    if dest.resolve().is_relative_to(ROOT):
        raise ValueError("Elige una carpeta de salida fuera del repositorio")
    dest.mkdir(parents=True, exist_ok=True)
    page = read("comparar.html")
    for file in ("web/viewer.css","web/compare.css"):
        page = page.replace(f'<link rel="stylesheet" href="{file}">', "<style>"+read(file)+"</style>")
    script = read("web/compare.js")
    digest = b64encode(sha256(script.encode()).digest()).decode("ascii")
    page = page.replace("script-src 'self'", f"script-src 'sha256-{digest}'")
    page = page.replace('<script defer src="web/compare.js"></script>', "")
    page = page.replace("</body>", "<script>"+script+"</script></body>")
    for link in ("index.html","generacion.html"):
        page = page.replace(f'href="{link}"', f'href="{BASE}{link}"')
    single = dest/"vida-forge-comparar.html"
    single.write_text(page,encoding="utf8",newline="\n")
    paths = ["index.html","comparar.html","generacion.html","LICENSE","docs/figures/README.md",
             "web/viewer.css","web/viewer.js","web/gallery.css","web/gallery.js","web/gallery-data.js",
             "web/compare.js","web/compare.css","web/demo/data.js"]
    for pattern in ("web/demo/*.png","docs/figures/*.png"):
        paths.extend(sorted(p.relative_to(ROOT).as_posix() for p in ROOT.glob(pattern)))
    package = dest/"vida-forge-web.zip"
    with ZipFile(package,"w",compression=ZIP_DEFLATED,compresslevel=9) as archive:
        for name in paths:
            info=ZipInfo(name,date_time=(2026,12,15,0,0,0))
            info.compress_type=ZIP_DEFLATED
            archive.writestr(info,(ROOT/name).read_bytes())
    for p in (single,package):
        print(p.name, p.stat().st_size, sha256(p.read_bytes()).hexdigest())


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    build(p.parse_args().out)
