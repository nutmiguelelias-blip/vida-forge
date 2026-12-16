"""Contraste del censo desde una CPU. Verifica registros, no vuelve a ejecutar CUDA."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import dual_cuda, joint_cuda
from vida_forge.joint import JointReadings

HERE = Path(__file__).resolve().parents[1]/"results"/"census"


def check(ok, what):
    if not ok:
        raise ValueError(what)


def audit(folder=HERE):
    joint = JointReadings()
    sensor = joint.sensor
    # El sensor usa convoluciones. El otro programa usa inclusión y exclusión.
    lut = np.array(joint_cuda.table(), dtype=np.int64)
    for d in (2, 3, 4):
        cdf = sensor.cdf[d]
        check(np.array_equal(cdf, lut[d-2,:len(cdf)]), "Difieren los recuentos.")
        check(np.all(lut[d-2,len(cdf):] == cdf[-1]), "Extremos incorrectos.")
    check(np.array_equal(lut[3], joint.prefix), "Prefijos diferentes.")
    check(sensor.peak == (509,33554176) and sensor.levels == 100662528, "Capacidad.")

    for name, source in (("linear",dual_cuda),("joint",joint_cuda)):
        rec = json.loads((folder/(name+".json")).read_text(encoding="utf8"))["report"]
        check(rec["kernel"] == sha256(source.CUDA.encode()).hexdigest(), "Otro núcleo.")
        check(rec["cases"] == 9*2**32 and rec["entered"] == [2**32]*9, "Cobertura.")
        for field in ("mismatch","wire_errors"):
            check(rec[field] == [0]*9, "Fallo del censo en "+field)
        if name == "linear":
            check(rec["controls"] == [0,1,2**32-1,2**32,2**32], "Controles lineales.")
        else:
            check(rec["pair_errors"] == [0]*9, "Pérdida de lecturas.")
            n = 2**21
            keys = {str(i+j) for i in (0,2**31,2**32-n) for j in (0,n//2,n-1)}
            check(rec["chunk"] == n and keys == set(rec["probes"]), "Sondas incompletas.")
            for original, saved in rec["probes"].items():
                x = np.array(list(int(original).to_bytes(4,"little")))
                noisys = sensor.primary(x) + np.repeat([-1,0,1],3)
                noisyy = sensor.auxiliary(x) + np.tile([-1,0,1],3)
                codes = joint.pack(noisys,noisyy)
                check(codes.tolist() == saved, "Sonda de GPU distinta en "+original)
                a, b = joint.unpack(joint.from_bytes(joint.to_bytes(codes),9))
                check(np.array_equal(noisys,a) and np.array_equal(noisyy,b),
                      "Lecturas distintas al reabrir los bytes.")
                check(np.all(sensor.recover(a,b) == x), "Reconstrucción incorrecta.")

    return dict(records=2, reported_cases_each=joint.alphabet, probes=81,
                separate_bits=sum(sensor.bits), joint_bits=joint.bits(),
                five_bits=joint.bits(5), five_bytes=len(joint.to_bytes([0]*5)))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=HERE)
    args = parser.parse_args()
    print(json.dumps(audit(args.folder), indent=2, sort_keys=True))
