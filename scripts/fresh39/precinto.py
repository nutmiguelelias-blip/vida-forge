"""Contrato de una caja de cálculo local del nuevo estudio."""
from hashlib import sha256
from pathlib import Path
import json
import time
import numpy as np

BASE=Path.cwd()
IN=BASE/"material"


def verify(ok, msg):
    if not ok: raise ValueError(msg)


def write(path, raw):
    with path.open("xb") as f:f.write(raw)


def jsonbytes(rec):
    return (json.dumps(rec,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def read(path):
    return json.loads(path.read_bytes())


def digest(raw):
    return sha256(raw).hexdigest()


def sha(path):
    h=sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(2**20),b""):h.update(b)
    return h.hexdigest()


def start(hypothesis, needed):
    verify(Path("PACTO.md").is_file() and Path("encargo.txt").is_file(), "Falta el contrato")
    verify(IN.is_dir() and all((IN/name).exists() for name in needed), "Falta un material")
    pledge=BASE/"HIPOTESIS-SELLADAS.md"
    write(pledge,(hypothesis.strip()+"\n").encode())
    write(BASE/(pledge.name+".sha256"),(sha(pledge)+"  "+pledge.name+"\n").encode())
    time.sleep(.08)
    result=BASE/"RESULTADO.md"
    write(result,("Material recibido. "+", ".join(needed)+".\n\nCálculo pendiente.\n").encode())
    # Un error de transporte invalida el trabajo antes de calcular una sola pérdida.
    lines=(BASE/"SELLO-entrada.sha256").read_text(encoding="utf8").splitlines()
    for row in lines:
        if not row or row.startswith("#"):continue
        code,name=row[:64],row[66:]
        f=BASE/name
        verify(f.resolve().is_relative_to(BASE.resolve()) and f.is_file() and sha(f)==code, "Sello de entrada")
    return time.monotonic()


def finish(rec, report):
    write(BASE/"resultado.json",jsonbytes(rec))
    path=BASE/"RESULTADO.md"
    received=path.read_text(encoding="utf8").splitlines()[0]
    path.write_text(received+"\n\n"+report.strip()+"\n",encoding="utf8",newline="\n")


def unpack_y(raw):
    # Un entero de 10 bits por canal, con desplazamiento de una unidad.
    verify(len(raw)==61440, "Tamaño de lectura")
    parts=np.unpackbits(np.frombuffer(raw,np.uint8),bitorder='big').reshape(-1,10)
    y=parts.astype(np.int64) @ (1<<np.arange(9,-1,-1))
    y=y.reshape(128,128,3)-1
    verify(y.min()>=-1 and y.max()<=1021, "Escala del sensor")
    return y
