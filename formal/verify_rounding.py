"""Comprobar R37 y R38 con Lean Core y, opcionalmente, seis lectores de pruebas."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import re
import shutil
import subprocess


ROOT = Path(__file__).resolve().parent
PARTS = {"SafeRound": 10, "SafeBand": 10, "RoundPlan": 20}
ALLOWED = ("propext", "Classical.choice", "Quot.sound")
# Formatos de los comprobadores que incluye la edición probada de Lean.
KERNELS = {
    "leanchecker": ["--silent", "--from-export"],
    "leanchecker-paranoid": ["--silent", "--from-export"],
    "lean4lean": ["--import"],
    "nanoda_bin": [],
    "con-leche": [],
    "con-ron": [],
}
BASE = """
Nat.add Nat.sub Nat.mul Nat.pow Nat.gcd Nat.div Nat.mod Nat.beq Nat.ble
Nat.land Nat.lor Nat.xor Nat.shiftLeft Nat.shiftRight String.ofList Char.ofNat
List eagerReduce Nat String String.mk Char optParam autoParam semiOutParam
outParam Quot Quot.mk Quot.lift Quot.ind
""".split()


def run(command, folder, env, *, stdout=subprocess.PIPE):
    p = subprocess.run([str(x) for x in command], cwd=folder, env=env, stdin=subprocess.DEVNULL,
                       stdout=stdout, stderr=subprocess.PIPE)
    log = ((p.stdout or b"") + p.stderr).decode("utf8", errors="replace")
    if p.returncode:
        raise RuntimeError(f"{Path(command[0]).name} devolvió {p.returncode}\n{log[-1600:]}")
    return log


def wrong_copy(original, destination, expected):
    names = {0: ""}
    proofs = set()
    earlier = None
    edits = 0
    with original.open("rb") as entries, destination.open("xb") as out:
        for raw in entries:
            if raw.startswith(b'{"in":'):
                row = json.loads(raw)
                if "str" in row:
                    data = row["str"]
                    names[row["in"]] = (names.get(data["pre"], "") + "." + data["str"]).strip(".")
            elif raw.startswith(b'{"thm":'):
                item = json.loads(raw)["thm"]
                name = names.get(item["name"])
                if name in expected:
                    proofs.add(name)
                if name == "Vida.SafeRound.case18":
                    earlier = item["value"]
                if name == "Vida.SafeRound.case14":
                    if earlier is None or earlier == item["value"]:
                        raise ValueError("Cambió el orden de exportación")
                    old = b'"value":' + str(item["value"]).encode()
                    new = b'"value":' + str(earlier).encode()
                    if raw.count(old) != 1:
                        raise ValueError("El control requiere una sola sustitución")
                    raw = raw.replace(old, new)
                    edits += 1
            out.write(raw)
    if edits != 1 or proofs != set(expected):
        raise ValueError("La copia no conserva los 40 enunciados")


def negative(prefix, kernels, config, original, names, env, suffix):
    root = original.parent
    dst = root / "incompatible.ndjson"
    wrong_copy(original, dst, names)
    cfg = root / "case14.json"
    cfg.write_text(json.dumps({**config, "export_file_path": str(dst)}), encoding="utf8")
    for name, flags in kernels.items():
        file = cfg if name == "nanoda_bin" else dst
        cmd = [prefix / (name + suffix), *(v for v in flags if v != '--silent'), file]
        result = subprocess.run(cmd, env=env, cwd=root, capture_output=True, stdin=subprocess.DEVNULL)
        message = (result.stdout + result.stderr).decode("utf8", errors="replace")
        if re.search(r"(?i)panic|assertion failed|fatal|unhandled|exception", message):
            outcome = "internal error on negative control"
        elif re.search(r"(?i)type mismatch|not definitionally equal|declaration type|type error|rejects|rejected|invalid:", message):
            outcome = "rejection on negative control"
        else:
            outcome = "nonzero status on negative control"
        print(name, result.returncode, outcome, flush=True)
        if result.returncode == 0:
            raise ValueError(name + " no rechazó la prueba cambiada")


def replay(prefix, folder, env, names, test_bad):
    suffix = ".exe" if os.name == "nt" else ""
    def binary(name):
        return prefix / (name + suffix)

    bundle = folder / "proof.ndjson"
    with bundle.open("xb") as out:
        run([binary("leanexport"), "RoundPlan", "--", *names, *ALLOWED, *BASE],
            folder, env, stdout=out)
    if bundle.stat().st_size == 0:
        raise ValueError("La exportación está vacía")
    print("Export", len(names), sha256(bundle.read_bytes()).hexdigest(), flush=True)
    options = dict(export_file_path=str(bundle), use_stdin=False, permitted_axioms=list(ALLOWED),
                   unpermitted_axiom_hard_error=True, num_threads=1,
                   nat_extension=True, string_extension=True)
    cfg = folder / "nanoda.json"
    cfg.write_text(json.dumps(options), encoding="utf8")
    for name, flags in KERNELS.items():
        source = cfg if name == "nanoda_bin" else bundle
        result = run([binary(name), *flags, source], folder, env)
        if re.search(r"(?i)\b(sorryAx|panic|rejected|error)\b", result):
            raise RuntimeError(name + " requiere revisión\n" + result[-800:])
        print(name, "OK", flush=True)
    if test_bad:
        negative(prefix, KERNELS, options, bundle, names, env, suffix)


def verify(lean, kernels=False, test_bad=False):
    exe = shutil.which(lean)
    if not exe:
        raise RuntimeError("No se encontró el ejecutable de Lean")
    exe = Path(exe).resolve()
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        env = {**os.environ, "LEAN_PATH": tmp, "LEAN_NUM_THREADS": "1"}
        version = run([exe, "--version"], folder, env).strip()
        if "4.36.0" not in version:
            raise ValueError("Se requiere Lean 4.36.0")
        print(version, flush=True)
        targets = []
        for module, count in PARTS.items():
            name = module + ".lean"
            raw = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
            code = raw.decode("utf8")
            if re.search(r"\b(sorry|admit|axiom|native_decide|implemented_by|unsafe)\b", code):
                raise ValueError("Revisar el código de " + module)
            declared = re.findall(r"(?m)^theorem (\w+)", code)
            if len(declared) != count:
                raise ValueError("Faltan declaraciones en " + name)
            (folder / name).write_bytes(raw)
            log = run([exe, "-j1", "-o", module + ".olean", name], folder, env)
            print(name, sha256(raw).hexdigest(), flush=True)
            print(log, end="", flush=True)
            if "warning:" in log or "sorryAx" in log:
                raise ValueError("Advertencia o demostración incompleta")
            found = re.findall(r"'Vida\.SafeRound\.(\w+)' (?:does not depend on any axioms|depends on axioms: \[([^\]]*)\])", log)
            if [n for n, _ in found] != declared:
                raise ValueError("Falta la revisión de algún teorema")
            if any(a and set(a.split(", ")) - set(ALLOWED) for _, a in found):
                raise ValueError("La prueba usa axiomas adicionales")
            targets += ["Vida.SafeRound." + n for n in declared]
        print(len(targets), "public theorems checked", flush=True)
        if kernels or test_bad:
            # Usar el directorio de instalación, también si se entró mediante elan.
            base = Path(run([exe, "--print-prefix"], folder, env).strip()) / "bin"
            replay(base, folder, env, targets, test_bad)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("lean", nargs="?", default="lean")
    p.add_argument("--kernels", action="store_true")
    p.add_argument("--negative", action="store_true",
                   help="Probar también una copia temporal con dos pruebas incompatibles")
    opts = p.parse_args()
    verify(opts.lean, opts.kernels, opts.negative)
