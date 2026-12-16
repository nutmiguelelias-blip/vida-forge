"""Comparar el índice público con los textos fijados antes de cada análisis."""
import csv
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
COLUMNS = ("study", "id", "verdict", "forecast_file", "forecast_sha256",
           "prediction_es", "observation_es", "main_table")


def local_file(name):
    path = (ROOT / name).resolve()
    if not path.is_relative_to(ROOT / "results") or not path.is_file():
        raise ValueError(f"Falta el archivo público {name}")
    return path


def audit():
    # Cada fila debe remitir a la redacción original, incluso cuando se equivocó.
    with (ROOT / "results/forecasts.csv").open(encoding="utf8", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise ValueError("Columnas inesperadas")
        rows = list(reader)
    studies = {}
    files = {}
    seen = set()
    counts = Counter()
    for row in rows:
        group, key = row["study"], row["id"]
        where = f"{group}/{key}"
        f, digest = row["forecast_file"], row["forecast_sha256"]
        if studies.setdefault(group, (f, digest)) != (f, digest):
            raise ValueError(f"Dos textos en {where}")
        if f not in files:
            body = local_file(f).read_bytes()
            if sha256(body).hexdigest() != digest:
                raise ValueError(f"Cambió la huella de {f}")
            lines = re.findall(r"^\| (P\d+) \| (.+) \|$", body.decode("utf8"), re.M)
            table = dict(lines)
            if len(table) != len(lines) or not lines:
                raise ValueError(f"Identificadores inválidos en {f}")
            files[f] = table
        if (f, key) in seen or row["prediction_es"] != files[f].get(key):
            raise ValueError(f"Repetida o cambiada la predicción {where}")
        seen.add((f, key))
        local_file(row["main_table"])
        if row["verdict"] not in ("yes", "partial", "no") or not row["observation_es"].strip():
            raise ValueError(f"Falta el dictamen o la evidencia de {where}")
        counts[row["verdict"]] += 1
    expected = {(f, key) for f, table in files.items() for key in table}
    if seen != expected or len(files) != 13 or len(studies) != 13 or len(rows) != 86:
        raise ValueError("El índice no cubre las trece series publicadas")
    return dict(studies=len(studies), rows=len(rows), **counts)


if __name__ == "__main__":
    print(audit())
