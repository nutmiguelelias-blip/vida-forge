"""Validación previa de G33 en cuatro ejemplos conocidos de GB82."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter

import numpy as np

from scripts.window_input import save
from scripts.seq_common import training, play, sources, POLICIES, check
from scripts.seq_sensor import sender
from vida_forge.windows import blocks


def validate(folder, target):
    t = perf_counter()
    bank = training(folder)
    intro = perf_counter()-t
    record = {}
    for name, x, y in sources(folder,False):
        print(name, "simulación", flush=True)
        predictions, data, logs, timing = play(bank,y,oracle=sender(x,y))
        print("tiempos",timing, flush=True)
        restored, received, audit, _ = play(bank,y,packet=data.__getitem__)
        check(data==received and audit==logs, "La copia de las preguntas discrepa")
        row = {}
        for mode in POLICIES:
            img, stat, var = predictions[mode]
            img2, stat2, var2 = restored[mode]
            check(np.array_equal(img,img2) and stat==stat2 and np.array_equal(var,var2),
                  "Reproducción inválida")
            check(np.max(abs(blocks(img).astype(int).sum(-1)-y))<=1, "Suma imposible")
            row[mode] = dict(mse=float(np.mean((x.astype(float)-img)**2)),**stat)
        check(np.array_equal(predictions["prior"][0],predictions["same_sum"][0]),
              "La repetición sin información cambió el resultado")
        print(name, {k:round(v["mse"],4) for k,v in row.items()},flush=True)
        record[name] = row
    print("Duración", round(perf_counter()-t,3), "s. Ajuste", round(intro,3), "s.")
    save(target,dict(protocol="G33-known",exam=False,rows=record,weights=bank.weights.tolist()))


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--training",type=Path,required=True)
    cli.add_argument("--out",type=Path,required=True)
    a = cli.parse_args()
    validate(a.training,a.out)
