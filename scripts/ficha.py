"""CLI local. Ninguna operación transmite datos ni reemplaza un archivo existente."""
import argparse
import json
from pathlib import Path

from vida_forge.sidecar import inspect_ticket, make_ticket, read_limited, restore, save_new


def main(argv=None):
    p = argparse.ArgumentParser(description="VFT1 · Conserva la ficha en privado")
    sub = p.add_subparsers(dest="command", required=True)
    make = sub.add_parser("make", help="Crea la ficha y comprueba el viaje de regreso")
    make.add_argument("--original", type=Path, required=True)
    make.add_argument("--png-exact", action="store_true",
                      help="Prueba también PNG RGB dependiente de la versión del codificador")
    undo = sub.add_parser("restore", help="Recupera el original tras verificar sus bytes")
    info = sub.add_parser("inspect", help="Lee tamaños y huellas de la ficha")
    for cmd in (make, undo):
        cmd.add_argument("--edited", type=Path, required=True)
        cmd.add_argument("--out", type=Path, required=True)
    for cmd in (undo, info):
        cmd.add_argument("--ticket", type=Path, required=True)
    args = p.parse_args(argv)
    try:
        if args.command == "make":
            t = make_ticket(read_limited(args.original), read_limited(args.edited),
                            png=args.png_exact)
            save_new(args.out, t)
        else:
            t = read_limited(args.ticket, ticket=True)
            if args.command == "restore":
                save_new(args.out, restore(read_limited(args.edited), t))
        result = inspect_ticket(t)
        result["verified_round_trip"] = args.command != "inspect"
        if not result["portable"]:
            result["warning"] = "Guarda el entorno de Pillow y su compresor. Verifica antes de archivar."
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (OSError, ValueError, ArithmeticError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
