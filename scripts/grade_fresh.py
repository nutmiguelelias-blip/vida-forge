"""Califica desde cero aunque exista una caché de una ejecución anterior."""
import argparse
from pathlib import Path
import secrets

from scripts.exam import check_lock, score


def grade_fresh(run, data):
    # Si hubo una interrupción, conserva la caché aparte sin reutilizarla.
    check_lock(run)
    previous = run/"scored"
    if previous.is_dir():
        previous.rename(run/("scored-backup-"+secrets.token_hex(8)))
    return score(run, data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True)
    args = parser.parse_args()
    report = grade_fresh(args.run, args.data)
    print("Filas", len(report["rows"]), "gemelos", len(report["twins"]))
