"""Generar un laboratorio portátil a partir de los resultados publicados."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from scripts import decidir, dual_card, evidence, round_demo
from scripts.package_site import PORTABLE, ROOT, site_files, standalone

PAPERS = [f"docs/{topic}.{lang}.pdf" for topic in ("ARTICLE","VENTANAS","PISTAS","PESO-DOBLE","REPARACION")
          for lang in ("es","en")]
GUIDE = """V.I.D.A. Forge 0.4 • Laboratorio para abrir sin conexión

Extrae el ZIP y abre index.html en un navegador actual con JavaScript activo.
Para empezar, elige «Dos originales» y mueve el separador. Después abre los ejemplos
de abajo. Prueba la lectura 14 en web/redondeo.html. Las mediciones y comparaciones locales se hacen en tu navegador.

Para ver los resultados por foto abre web/evidencia.html. Pulsa English para cambiar
el idioma en las páginas que lo permiten. Los documentos están en docs. En español
terminan en .es.pdf y en inglés en .en.pdf. Los enlaces a GitHub, Ko-fi y a recursos
externos necesitan Internet. El código experimental en Python y los datos numéricos
están en el repositorio. No se incluyen pesos ni fotos aportadas por usuarios.

Extract the ZIP and open index.html in a modern browser with JavaScript enabled.
Try “Two originals” and drag the divider. Use the lower links for six experiments.
Try reading 14 in web/redondeo.html.
Open web/evidencia.html for paired results. English PDF files end in .en.pdf.
The lab works locally. External references, GitHub and optional support need a network.
No private user images or model weights are included.

https://github.com/nutmiguelelias-blip/vida-forge
LICENSE • docs/figures/README.md • SHA256SUMS.txt
"""


def checked_site():
    # Generar de nuevo el visor y cotejarlo con las tablas existentes.
    with TemporaryDirectory() as d:
        fresh = Path(d)/"fresh.html"
        evidence.render(evidence.collect(),fresh)
        if fresh.read_bytes()!=(ROOT/"web/evidencia.html").read_bytes().replace(b"\r\n",b"\n"):
            raise ValueError("El visor no reproduce los datos públicos.")
    if dual_card.render()!=(ROOT/"web/peso.html").read_text(encoding="utf8"):
        raise ValueError("Los empates han cambiado.")
    if round_demo.render()!=(ROOT/"web/redondeo.html").read_text(encoding="utf8"):
        raise ValueError("La demostración cambió respecto de su código.")
    included = sorted(set(site_files()) | set(PAPERS))
    files = {k:(ROOT/k).read_bytes() for k in included}
    for name in included:
        if name.endswith((".html",".css",".js",".md",".txt")):
            files[name] = files[name].replace(b"\r\n",b"\n")
    if b"CONTROL SINT" in files["web/evidencia.html"]:
        raise ValueError("Se detectó una prueba de desarrollo.")
    files["LEEME-README.txt"] = GUIDE.encode()
    files["SHA256SUMS.txt"] = "".join(f"{sha256(data).hexdigest()}  {path}\n"
                                       for path,data in sorted(files.items())).encode()
    return files


def build(dest):
    if dest.resolve().is_relative_to(ROOT):
        raise ValueError("Se requiere una carpeta de salida fuera del repositorio.")
    files = checked_site()
    dest.mkdir(parents=True,exist_ok=False)
    pack = dest/"vida-forge-web.zip"
    with ZipFile(pack,"x") as z:
        for name,body in sorted(files.items()):
            info = ZipInfo(name,(2026,12,16,0,0,0))
            info.compress_type = ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644<<16
            z.writestr(info,body)
    with ZipFile(pack) as z:
        if z.testzip() or set(z.namelist())!=set(files):
            raise ValueError("Paquete incompleto.")
    outputs = [pack]
    for name in PORTABLE:
        target = dest/("vida-forge-"+name)
        target.write_bytes(standalone(name,files))
        outputs.append(target)
    for name in ("nativas","evidencia","decidir","lecturas","peso","redondeo"):
        target = dest/("vida-forge-"+name+".html")
        body = (decidir.bundle(name).encode() if name in ("decidir","lecturas")
                else files["web/"+name+".html"])
        if files["LICENSE"].strip() not in body:
            body += b"\n<!--\n"+files["LICENSE"]+b"\n-->\n"
        target.write_bytes(body)
        outputs.append(target)
    checksums = []
    for path in outputs:
        h = sha256(path.read_bytes()).hexdigest()
        print(path.name,path.stat().st_size,h)
        checksums.append(h+"  "+path.name+"\n")
    (dest/"SHA256SUMS.txt").write_bytes("".join(checksums).encode())


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True)
    build(cli.parse_args().out)
