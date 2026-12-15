"""Empaquetar el lector de ejemplo. Solo admite la carta sintética ya publicada."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
from zipfile import ZipFile,ZIP_DEFLATED,ZipInfo

ROOT=Path(__file__).resolve().parents[1]
MODULES=(
    "review/digital_decode.py",
    "scripts/fetch_data.py",
    "scripts/photo_packet.py",
    "scripts/rate_run.py",
    "scripts/rate_score.py",
    "scripts/rate_summary.py",
    "scripts/rate_transfer.py",
    "scripts/seq_common.py",
    "scripts/seq_run.py",
    "scripts/small_channel.py",
    "scripts/small_report.py",
    "scripts/wave_run.py",
    "scripts/window_exam.py",
    "scripts/window_input.py",
    "vida_forge/__init__.py",
    "vida_forge/digital.py",
    "vida_forge/rate16.py",
    "vida_forge/rates.py",
    "vida_forge/sequence.py",
    "vida_forge/sequence_wire.py",
    "vida_forge/small_channel.py",
    "vida_forge/wave.py",
    "vida_forge/window_chart.py",
    "vida_forge/window_policy.py",
    "vida_forge/windows.py"
)
EXTRA=("LICENSE","data/manifest.json","data/window-reconstruction.json","results/digital/demo.json",
       "docs/figures/packet/original.png","docs/figures/packet/recibida.png","docs/figures/packet/bordes.png")
GUIDE="""V.I.D.A. Forge • Paquete fotográfico de ejemplo

Extrae la carpeta completa. Mira primero los tres PNG de docs/figures/packet/.
El patrón de 72 pares es artificial. El archivo ejemplo.vfg guarda una versión con pérdida
del recorte de 256 × 256, sin los PNG, las fotos de práctica ni los pesos de ningún modelo.
Una primera lectura ocupa 61 440 B y el mensaje de corrección otros 2 048 B.
Necesitas Python 3.11.9. Ejecuta estos comandos desde la carpeta extraída en PowerShell.
La instalación y la primera descarga requieren internet. Después puedes desconectarte.

Extract the complete archive. See the three PNGs in docs/figures/packet/.
The synthetic 72-pair chart is encoded as ejemplo.vfg, a lossy 256 × 256 image.
The first readings take 61,440 bytes and the supplementary message takes 2,048.
Use Python 3.11.9 in PowerShell, from the extracted folder. The first three steps
use the network to install the dependencies and fetch seven public training files.
All encoding and decoding is local.

python -m venv ../vida-entorno
$py = (Resolve-Path ../vida-entorno/Scripts/python.exe).Path
& $py -m pip install -r requirements.txt
& $py -B -m scripts.fetch_data --dest ../vida-datos --split dev

Para leer el paquete / To decode the test packet

& $py -B -m scripts.photo_packet decode --training ../vida-datos --packet ejemplo.vfg --out ../leida.png --sha256 __DIGEST__

Para repetir el ejemplo y comparar / To recreate the demo and compare

& $py -B -m scripts.photo_packet demo --training ../vida-datos --out ../demostracion

Para codificar una copia propia / To encode your own file

& $py -B -m scripts.photo_packet encode --training ../vida-datos --image ./prueba.jpg --out ../prueba.vfg

El programa se detiene si ya existe la salida. Usa ubicaciones nuevas. Guarda el original.
No compartas un paquete privado. La suma de comprobación interna no cifra la imagen.
Los nombres de archivo y la extensión son convenciones experimentales de esta herramienta.
Las licencias de las siete imágenes usadas localmente se indican en data/manifest.json.

The tool stops if the output already exists. Choose fresh paths. Keep the original.
Do not share a private packet. The internal checksum does not encrypt the image.
The file name and extension are conventions of this experimental tool.
The separate image licences are listed in data/manifest.json.

https://github.com/nutmiguelelias-blip/vida-forge/blob/main/docs/PACKET.md
https://github.com/nutmiguelelias-blip/vida-forge/blob/main/docs/DIGITAL-TEST.md

Miguel coordinó el proyecto. Modelos de IA ayudaron con el código, las pruebas y la documentación.
Miguel coordinated the project. AI models assisted with code, tests and documentation.
"""


def pack(packet,out):
    if out.resolve().is_relative_to(ROOT) or out.exists():
        raise ValueError("Elige un ZIP nuevo fuera del repositorio")
    digest=json.loads((ROOT/"results/digital/demo.json").read_text(encoding="utf8"))["packet_sha256"]
    body=packet.read_bytes()
    if len(body)!=63488 or sha256(body).hexdigest()!=digest:
        raise ValueError("Solo se distribuye el patrón sintético verificado")
    records={"ejemplo.vfg":body,"LEEME-README.txt":GUIDE.replace("__DIGEST__",digest).encode(),
             "requirements.txt":b"numpy==2.3.5\nPillow==12.1.1\nscipy==1.16.3\n"}
    for key in (*MODULES,*EXTRA):
        path=ROOT/key
        content=path.read_bytes()
        if path.suffix in (".py",".json"):
            content=content.replace(b"\r\n",b"\n")
        records[key]=content
    records["SHA256SUMS.txt"]="".join(sha256(v).hexdigest()+"  "+k+"\n" for k,v in sorted(records.items())).encode()
    out.parent.mkdir(exist_ok=True,parents=True)
    with ZipFile(out,"x") as z:
        for name,raw in sorted(records.items()):
            info=ZipInfo(name,(2026,12,15,0,0,0))
            info.compress_type=ZIP_DEFLATED
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,raw)
    with ZipFile(out) as z:
        if z.testzip() is not None or set(z.namelist())!=set(records):
            raise ValueError("Falló la verificación del paquete")
    print(len(records),"archivos",out.stat().st_size,sha256(out.read_bytes()).hexdigest())


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--packet",type=Path,required=True)
    cli.add_argument("--out",type=Path,required=True)
    a=cli.parse_args()
    pack(a.packet,a.out)
