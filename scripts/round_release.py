"""Paquete de R37 y R38 para contrastar las tablas, los programas y la prueba."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
FILES = """
LICENSE
formal/RoundPlan.lean formal/SafeBand.lean formal/SafeRound.lean
formal/rounding-axioms.txt formal/verify_rounding.py
docs/REPARACION.md docs/REPARACION.en.md docs/REPARACION.es.pdf docs/REPARACION.en.pdf
docs/REPARACION-REPLAY.md
data/window-reconstruction.json
results/windows/commitment.json results/windows/outputs.json
results/windows/tables/evaluation.json results/windows/tables/rows-gb82.csv
results/windows/tables/rows-bowl.csv results/windows/tables/rows-seashell.csv
results/windows/tables/rows-synthetic.csv
review/safe_finite.py review/band_finite.py review/safe_scores.py review/band_scores.py
review/round_recheck.py
scripts/round_release.py scripts/round_demo.py scripts/round_figures.py
scripts/rounding_decisions.py scripts/band_decisions.py scripts/window_input.py
vida_forge/__init__.py vida_forge/windows.py vida_forge/window_robust.py
vida_forge/window_policy.py vida_forge/safe_rounding.py vida_forge/safe_band.py
tests/test_safe_rounding.py tests/test_round_demo.py tests/round.test.js
web/redondeo.html web/round.template.html web/round.js web/round.css web/round-core.js
""".split()
GUIDE = """V.I.D.A. Forge · Estudio IV / Study IV

Abre web/redondeo.html. La página funciona sin conexión, sin instalar nada.
Comienza por los casos 14 y 18. Para imprimir abre docs/REPARACION.es.pdf.
Las 16 fotos del análisis ya se habían utilizado. El teorema aparece en
formal/RoundPlan.lean y sus condiciones se explican en el PDF.

Open web/redondeo.html offline and try the readings 14 and 18. For the illustrated
paper see docs/REPARACION.en.pdf. The mathematical guarantee is about the total
squared loss of four integers. Individual pixels can get worse. The experiment
with 16 previously studied photographs is a retrospective analysis.

Desde la carpeta extraída, con Python 3.11 / From this folder with Python 3.11

python -m pip install -r requirements.txt
python -m review.round_recheck
python -m pytest -q tests
python -m scripts.round_demo --check

Node.js opcional / Optional Node.js

node --test tests/round.test.js

Lean 4.36.0 opcional / Optional Lean 4.36.0

python formal/verify_rounding.py
python formal/verify_rounding.py --kernels --negative

La primera instalación de dependencias puede necesitar una red. Después se pueden
comprobar tablas, gráficos y ejemplos sin imágenes privadas. Para el ensayo de
las matrices RGB originales se necesitan los archivos de entrada ya conservados.
La última orden comprueba además una copia temporal deliberadamente incorrecta.
No se modifica el código original. Las cifras y los límites están en la guía
docs/REPARACION-REPLAY.md. Los enlaces web y algunos documentos anteriores se
consultan en el repositorio completo.

The initial dependency installation may need a network. Recomputing the numbers
from the tables works offline. The original full image experiment requires the
saved inputs. The last command also checks a deliberately mismatched temporary
proof. The original code stays intact. Some document links refer to other studies
that are available in the full repository. See docs/REPARACION-REPLAY.md.

https://github.com/nutmiguelelias-blip/vida-forge
"""


def contents():
    names = FILES.copy()
    for study in ("rounding-safe", "rounding-band"):
        for f in ("cases.csv", "finite.json", "lock.json", "prediction.md", "summary.json", "times.json"):
            names.append(f"results/{study}/{f}")
    for fig in ("each", "risk", "sum14", "sum18"):
        for lang in ("es", "en"):
            names.append(f"docs/figures/round/{fig}-{lang}.svg")
    if len(names) != len(set(names)):
        raise ValueError("Hay un archivo repetido")
    files = {key: (ROOT / key).read_bytes() for key in names}
    files["requirements.txt"] = b"numpy==2.3.5\nPillow==12.1.1\npytest>=8,<10\n"
    files["LEEME-README.txt"] = GUIDE.encode("utf8")
    files["SHA256SUMS.txt"] = "".join(f"{sha256(data).hexdigest()}  {path}\n"
                                      for path, data in sorted(files.items())).encode()
    return files


def build(path):
    if path.resolve().is_relative_to(ROOT):
        raise ValueError("Elige una salida fuera del repositorio")
    files = contents()
    path.parent.mkdir(exist_ok=True, parents=True)
    with ZipFile(path, "x") as z:
        for name, data in sorted(files.items()):
            info = ZipInfo(name, (2026, 12, 16, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data)
    with ZipFile(path) as z:
        if z.testzip() or set(z.namelist()) != set(files):
            raise ValueError("No se recuperó todo el contenido")
        for f in files:
            if z.read(f) != files[f]:
                raise ValueError(f)
    print(len(files), path.stat().st_size, sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True)
    build(cli.parse_args().out)
