"""Reconstruye en un directorio temporal las pruebas de esta colección con Lean 4."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parent


def main():
    lean = sys.argv[1] if len(sys.argv) > 1 else "lean"
    report = json.loads((ROOT / "verified.json").read_text(encoding="utf-8"))
    version = subprocess.check_output([lean, "--version"], text=True).strip()
    print(version)
    if "4.36.0" not in version:
        print("La versión utilizada para publicar fue Lean 4.36.0")
    with TemporaryDirectory() as directory:
        temp = Path(directory)
        env = {**os.environ, "LEAN_PATH": str(temp)}
        for module, expected in report["modules"].items():
            if not re.fullmatch("[A-Za-z][A-Za-z0-9_]*", module):
                raise ValueError("Nombre de módulo inválido")
            base = ROOT.parent if module == "MeasuredBlock" else ROOT
            data = (base / (module + ".lean")).read_bytes().replace(b"\r\n", b"\n")
            if sha256(data).hexdigest() != expected:
                raise ValueError("Ha cambiado la fuente de " + module)
            (temp / (module + ".lean")).write_bytes(data)
            subprocess.run([lean, "-j1", "-o", module + ".olean", module + ".lean"],
                           check=True, cwd=temp, env=env)
        (temp / "Audit.lean").write_bytes((ROOT / "Audit.lean").read_bytes())
        run = subprocess.run([lean, "-j1", "Audit.lean"], cwd=temp, env=env,
                             stdout=subprocess.PIPE, check=True)
        actual = run.stdout.decode("utf-8").replace("\r\n", "\n").strip()
        expected = (ROOT / "axioms.txt").read_text(encoding="utf-8").strip()
        if actual != expected or len(actual.splitlines()) != report["theorems"]:
            raise ValueError("Diferencias en la auditoría. Revisa la versión y los módulos")
        print("Comprobaciones de axiomas correctas", report["theorems"])


if __name__ == "__main__":
    main()
