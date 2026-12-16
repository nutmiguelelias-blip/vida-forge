"""Genera una demostración autónoma de R37 y R38. No consulta la red."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


def render():
    def read(name):
        return (WEB / name).read_text(encoding="utf8").strip()
    code = read("round-core.js") + "\n" + read("round.js")
    signature = b64encode(sha256(code.encode()).digest()).decode()
    page = read("round.template.html")
    assets = {"HASH": signature, "APP": code, "CSS": read("round.css"),
              "LICENCE": (ROOT / "LICENSE").read_text(encoding="utf8").strip()}
    for key, value in assets.items():
        tag = "##" + key + "##"
        if page.count(tag) != 1:
            raise ValueError("Falta un campo de la plantilla")
        page = page.replace(tag, value)
    return page + "\n"


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    target = WEB / "redondeo.html"
    if args.check:
        if target.read_text(encoding="utf8") != render():
            raise ValueError("La demostración no coincide con sus fuentes")
    else:
        target.write_text(render(), encoding="utf8", newline="\n")
