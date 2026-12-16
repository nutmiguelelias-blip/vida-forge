"""Genera el sitio portátil sin modelos, fotos de referencia ni dependencias externas."""
import argparse
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo

BASE = "https://nutmiguelelias-blip.github.io/vida-forge/"
ROOT = Path(__file__).resolve().parents[1]

# Se conserva el orden de los scripts defer en cada página.
PORTABLE = {
    "comparar.html": ("web/compare.css", ("web/compare.js",)),
    "medir.html": ("web/medir.css", ("web/medir.js", "web/ask-core.js", "web/ask-example.js",
                                       "web/rates-core.js", "web/rates-panel.js", "web/ask.js")),
    "ficha.html": ("web/ficha.css", ("web/vft.js", "web/ficha-example.js", "web/ficha.js")),
}
PAGES = ("index.html", "generacion.html", *PORTABLE)

# Esta lista sirve a los dos empaquetadores. Incluye los guiones y los estilos
# de cada herramienta que enlaza la portada, sin recoger archivos del usuario.
EXPERIMENTS = (
    "web/decidir.html", "web/decidir.css", "web/decidir-core.js", "web/decidir.js",
    "web/peso.html", "web/lecturas.html", "web/lecturas.css", "web/lecturas-core.js",
    "web/lecturas.js", "web/nativas.html", "web/evidencia.html", "web/redondeo.html",
    "web/fotos39.html", "web/canal.html", "web/lectura7.html",
)

ASSETS = (
    "LICENSE", "docs/figures/README.md", "web/viewer.css", "web/viewer.js",
    "web/gallery.css", "web/gallery.js", "web/gallery-data.js", "web/demo/data.js",
    "web/demo/a.png", "web/demo/b.png", "web/demo/chart.png", "web/demo/observed.png",
    "docs/figures/base-frozen.png", "docs/figures/base-plain.png",
    "docs/figures/base-protected.png", "docs/figures/nature-12631.png",
    "docs/figures/reflection-reference.png", "docs/figures/water-12619.png",
    "docs/figures/poster-source.png", "docs/figures/shelf_edit-source.png",
)
# Solo se incluyen ejemplos públicos identificados, nunca todos los PNG de una carpeta.
GALLERY = {"books": 12595, "cafe": 12571, "clock": 12583, "poster": 12643, "shelf_edit": 12607}
HELP = """V.I.D.A. Forge
ES · Extrae todo el ZIP y abre index.html con JavaScript activo. Prueba «Dos originales».
Comparar, Medir y Ficha también se distribuyen como HTML individuales.
En Medir puedes decidir dónde volver a medir o probar las pistas de 9 a 1 bit. Los ejemplos funcionan sin conexión. En los archivos individuales, los enlaces a otras
páginas abren el sitio en línea. GitHub y Ko-fi requieren conexión. El apoyo es voluntario.
Consulta LICENSE para el código y docs/figures/README.md para las imágenes.

EN · Extract the whole ZIP and open index.html with JavaScript enabled. Try “Two originals”.
Compare, Measure and Ticket are also available as individual HTML downloads.
In Measure, try extra readings or clues from 9 bits down to 1. The examples work offline. In individual files, links to other pages open the online site.
GitHub and Ko-fi require a connection. Support is optional.
See LICENSE for code and docs/figures/README.md for image credits.
"""


def site_files():
    yield from PAGES
    yield from ASSETS
    yield from EXPERIMENTS
    for css, scripts in PORTABLE.values():
        yield css
        yield from scripts
    for case in ("blur", "down2", "missing", "noise"):
        for view in ("before", "after", "error", "spread"):
            yield f"web/demo/{case}-{view}.png"
    for scene, start in GALLERY.items():
        for seed in range(start, start + 3):
            yield f"docs/figures/{scene}-{seed}.png"
            if scene != "cafe":
                yield f"docs/figures/{scene}-{seed}-after.png"


def replace_once(page, old, new):
    if page.count(old) != 1:
        raise ValueError(f"Revisa la plantilla HTML. Se esperaba una aparición de {old}")
    return page.replace(old, new)


def csp_hash(content):
    digest = b64encode(sha256(content.encode()).digest()).decode("ascii")
    return f"'sha256-{digest}'"


def standalone(name, files):
    # El navegador normaliza CRLF antes de comprobar la firma de cada bloque.
    def read(path):
        return files[path].decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")

    page = read(name)
    css, scripts = PORTABLE[name]
    styles = []
    for path in ("web/viewer.css", css):
        content = read(path)
        styles.append(csp_hash(content))
        page = replace_once(page, f'<link rel="stylesheet" href="{path}">', f"<style>{content}</style>")
    blocks = []
    for path in scripts:
        page = replace_once(page, f'<script defer src="{path}"></script>', "")
        blocks.append(read(path))
    page = replace_once(page, "style-src 'self' 'unsafe-inline'", "style-src " + " ".join(styles))
    page = replace_once(page, "script-src 'self'", "script-src " + " ".join(map(csp_hash, blocks)))
    for link in PAGES:
        page = page.replace(f'href="{link}"', f'href="{BASE}{link}"')
    inline = "\n".join(f"<script>{block}</script>" for block in blocks)
    page = replace_once(page, "</body>", inline + "\n</body>")
    return (page + "\n<!--\n" + read("LICENSE") + "\n-->\n").encode()


def build(dest):
    dest = Path(dest).resolve()
    if dest.is_relative_to(ROOT):
        raise ValueError("Elige una carpeta de salida fuera del repositorio")
    dest.mkdir(parents=True, exist_ok=True)
    files = {name: (ROOT / name).read_bytes() for name in sorted(set(site_files()))}
    files["LEEME-README.txt"] = HELP.encode()
    outputs = []
    for name in PORTABLE:
        path = dest / f"vida-forge-{name}"
        path.write_bytes(standalone(name, files))
        outputs.append(path)

    package = dest / "vida-forge-web.zip"
    # Sin compresión adicional para evitar diferencias de zlib entre plataformas.
    with ZipFile(package, "w") as archive:
        for name, data in sorted(files.items()):
            info = ZipInfo(name, date_time=(2026, 12, 15, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    outputs.append(package)
    lines = []
    for path in outputs:
        digest = sha256(path.read_bytes()).hexdigest()
        lines.append(f"{digest}  {path.name}\n")
        print(path.name, path.stat().st_size, digest)
    (dest / "SHA256SUMS.txt").write_bytes("".join(lines).encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    build(parser.parse_args().out)
