"""Crear el paquete verificable de la máscara lineal y el archivo conjunto."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from scripts.decidir import bundle
from scripts.dual_card import render

ROOT = Path(__file__).resolve().parents[1]
FILES = """
LICENSE
docs/CENSO.md docs/PESO-DOBLE.md docs/RUIDO.md docs/MEDICIONES.md
docs/PESO-DOBLE.es.pdf docs/PESO-DOBLE.en.pdf
notebooks/05_lecturas.ipynb
results/dual.json results/census/linear.json results/census/joint.json results/census/weights.json
scripts/census_check.py scripts/dual_cuda.py scripts/joint_cuda.py scripts/dual_card.py
scripts/decidir.py scripts/census_release.py scripts/dual_study.py
vida_forge/__init__.py vida_forge/windows.py vida_forge/joint.py vida_forge/dual_reading.py
vida_forge/probes.py vida_forge/coded.py vida_forge/ticket.py
review/dual_audit.py review/dual_check.js review/dual_regions.py review/dual_sieve.py
review/dual_span.js review/dual_span.py
tests/peso.test.js tests/lecturas.test.js tests/test_census_check.py tests/test_joint.py
tests/test_double_bound.py tests/test_windows.py tests/test_dual.py
web/lecturas.html web/lecturas-core.js web/lecturas.css web/lecturas.js
web/peso.html web/peso-core.js web/peso.css web/peso.js web/peso.template.html
formal/MeasuredBlock.lean formal/JointArchive.lean formal/DualBand.lean
formal/verify_archive.py formal/archive-axioms.txt formal/band-axioms.txt
formal/BandTools.lean formal/BandRegions.lean formal/BandMaximum.lean formal/BandSum.lean
formal/BandCertificate.lean formal/verify_boxes.py formal/boxes-axioms.txt
formal/MaskWitness.lean formal/mask-axioms.txt
formal/conexiones/verified.json formal/conexiones/verify.py formal/conexiones/Audit.lean
formal/conexiones/axioms.txt
""".split()

GUIDE = """V.I.D.A. Forge • Peso y archivo / Weights and storage

Extrae el ZIP completo. Abre 01-peso.html para ver cómo una unidad separa dos dibujos.
Abre 02-lecturas.html para guardar y recuperar las dos mediciones. Las dos páginas
funcionan sin conexión. Los enlaces a la web requieren red. Lee docs/PESO-DOBLE.es.pdf.
Los documentos Markdown son una selección del repositorio. Algunos enlaces a estudios
anteriores solo están disponibles en la versión completa de GitHub.

La lectura común del ejemplo es (192, 444091). El rango lineal y los 36 bits de
archivo corresponden al modelo entero descrito en las notas. Las condiciones de los
exámenes de fotografía son distintas. Los resultados incluyen verificación por
ordenador fuera de Lean. Los dos censos completos se hicieron en una Tesla T4.
Repetirlos es opcional. El cuaderno 05 arranca en modo CPU y no necesita Drive.
Comprueba tu cuota antes de usar GPU y libera tu entorno al terminar.

Extract the complete ZIP. Open 01-peso.html and 02-lecturas.html in a browser.
Use the English button. Read docs/PESO-DOBLE.en.pdf for the four-page note.
Both pages work offline. The web links and some references to previous studies need
network access. Lean proves the core lemmas. The full finite search also uses Python
and JavaScript. This mathematical experiment does not measure photo quality.
The optional GPU checks require CUDA and CuPy. Check usage limits before starting
a new runtime and release it when done. Notebook 05 starts in CPU mode.

Repetición / Replay
Python 3.11.9, NumPy 2.3.5, pytest 9.0.2, Node 22+, Lean 4.36.0

python -m scripts.census_check
python -m review.dual_audit --full --node
python -m pytest -q tests
node --test tests/lecturas.test.js tests/peso.test.js
python formal/verify_archive.py lean
python formal/verify_archive.py lean --band
python formal/verify_boxes.py lean
python formal/verify_boxes.py lean --checker

El archivo SHA256SUMS.txt enumera las huellas de la entrega.
SHA256SUMS.txt lists all payload digests.
https://github.com/nutmiguelelias-blip/vida-forge

Miguel coordinó la exploración. Los modelos de IA ayudaron a escribir y comprobar el
código y la documentación. Consulta LICENSE para la autoría y el permiso MIT.
Miguel coordinated the exploration. AI models helped develop and verify the code and
documentation. See LICENSE for authorship and the MIT licence.
"""


def contents():
    manifest = json.loads((ROOT/"formal/conexiones/verified.json").read_text(encoding="utf8"))
    files = FILES + ["formal/conexiones/"+k+".lean" for k in manifest["modules"]
                     if k!="MeasuredBlock"]
    data = {p:(ROOT/p).read_bytes() for p in files}
    for k,raw in data.items():
        if not k.endswith(".pdf"):
            data[k] = raw.replace(b"\r\n",b"\n")
    if render().encode() != data["web/peso.html"]:
        raise ValueError("El visor no corresponde a los testigos del certificado.")
    data["01-peso.html"] = data["web/peso.html"]
    data["02-lecturas.html"] = bundle("lecturas").encode()
    data["LEEME-README.txt"] = GUIDE.encode()
    data["SHA256SUMS.txt"] = "".join(sha256(v).hexdigest()+"  "+k+"\n"
                                    for k,v in sorted(data.items())).encode()
    return data


def build(path):
    if path.resolve().is_relative_to(ROOT):
        raise ValueError("Elige un archivo de salida fuera del repositorio.")
    data = contents()
    path.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(path,"x") as z:
        for key,raw in sorted(data.items()):
            info = ZipInfo(key,(2026,12,16,0,0,0))
            info.compress_type = ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644<<16
            z.writestr(info,raw)
    with ZipFile(path) as z:
        if z.testzip() or set(z.namelist())!=set(data):
            raise ValueError("Integridad de archivo")
    print(len(data),"files",path.stat().st_size,sha256(path.read_bytes()).hexdigest())


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,required=True)
    build(cli.parse_args().out)
