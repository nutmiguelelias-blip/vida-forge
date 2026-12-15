"""Entrena el restaurador local sin descargar imágenes ni conservar datos de examen."""
import argparse
from pathlib import Path
import psutil
from vida_forge.learn import STEPS, train, _save_json
from vida_forge.verifier import fit_table


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", required=True, type=Path)
    parser.add_argument("--steps", type=int, default=STEPS)
    args = parser.parse_args()
    if hasattr(psutil, "BELOW_NORMAL_PRIORITY_CLASS"):
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    train(args.models, steps=args.steps)
    result = fit_table(args.models)
    _save_json(args.models/"calibration.json", result)
    print(result)
