"""Independent exam v1 audit. No training, network calls, cache or summary inputs."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
from statistics import fmean, quantiles
import sys

for env in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[env] = "1"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
sys.dont_write_bytecode = True
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
PUBLIC = RESULTS / "exam-v1"
KINDS = "blur distort down2 exposure jpeg missing motion noise".split()
METHODS = "A B C D0 D E".split()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def load(name, keys):
    with (PUBLIC / name).open(encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    index = {tuple(row[k] for k in keys): row for row in rows}
    check(len(index) == len(rows), name + " duplicate")
    print(name, len(index), sha(PUBLIC / name))
    return index


def paired(values):
    # Escenas completas, cuantiles por interpolación lineal de la biblioteca estándar.
    n = len(values)
    samples = np.random.default_rng(418293).choice(values, (10000, n))
    cuts = quantiles(map(fmean, samples), n=40, method="inclusive")
    avg = fmean(values)
    loo = [fmean(values[:i] + values[i+1:]) for i in range(n)]
    print(f"{avg:+.10f} [{cuts[0]:+.10f}, {cuts[-1]:+.10f}]",
          "negative/positive", sum(v < 0 for v in values), sum(v > 0 for v in values),
          f"leave-one-out [{min(loo):+.9f}, {max(loo):+.9f}]")
    return avg, cuts[0], cuts[-1]


def audit():
    commit = read(RESULTS / "commitment.json")
    lock = read(RESULTS / "prediction-lock.json")
    for name, digest in commit["files"].items():
        check(sha(ROOT / name) == digest, name)
    check(lock["fingerprint"]["inputs"] == commit["inputs"], "index")
    check(len(lock["submissions"]) == commit["count"] == 288, "lock")
    rows = load("rows.csv", ["scene", "kind", "method"])
    twins = load("twins.csv", ["scene", "method"])
    costs = load("costs.csv", ["scene", "kind"])
    photos = read(ROOT / "data/manifest.json")["items"]
    check(len({r["sha256"] for r in photos}) == len(photos), "duplicate photo")
    scenes = {r["id"]: r["source"] for r in photos if r["split"] == "external"}
    scenes.update({f"chart-{i:03d}": "procedural" for i in range(24)})
    pairs = [f"twins-{i:03d}" for i in range(8)]
    expected = {(s, k) for s in scenes for k in KINDS}
    check(rows.keys() == {(s, k, m) for s, k in expected for m in METHODS}, "grid")
    check(all(r["source"] == scenes[s] for (s, k, m), r in rows.items()), "labels")
    check(twins.keys() == {(s, m) for s in pairs for m in METHODS}, "twins")
    check(costs.keys() == expected | {(s, "down2") for s in pairs}, "costs")
    for r in twins.values():
        a, b, mean, gap, cert = map(float, (r[k] for k in
            ("a_mse", "b_mse", "pair_mse", "excess", "certified_abstention")))
        check(abs((a+b)/2-mean) < 2e-11 and abs(mean-gap-1/64) < 2e-11
              and gap >= 0 and cert == 1, "twin identity")
    for m in METHODS:
        print("twins", m, *(round(fmean(float(twins[s,m][field]) for s in pairs), 8)
                              for field in ("pair_mse", "empirical_abstention")))
    for group in ("gb82", "procedural", "nasa-apollo"):
        ids = sorted(s for s in scenes if scenes[s] == group)
        check(len(ids) == {"gb82": 10, "procedural": 24, "nasa-apollo": 1}[group], group)
        print(group, len(ids))
        if group == "gb82":
            fields = "mae damage repairs changed coverage accepted_wrong risk_at_80 measurement_mae".split()
            print(*fields, "pooled_risk")
            for m in METHODS:
                v = [fmean(float(rows[s,k,m][f]) for k in KINDS for s in ids) for f in fields]
                print(m, *(round(x, 9) for x in v + [v[5]/v[4]]))
        for a, b, field in [("C", "E", "mae"), ("D", "D0", "damage"), ("D", "D0", "mae"),
                            ("D", "D0", "repairs"), ("C", "B", "mae"), ("D", "E", "mae"),
                            ("D", "D0", "risk_at_80"), ("C", "E", "measurement_mae"), ("C", "E", "ssim")]:
            def diff(s, k):
                return float(rows[s,k,a][field]) - float(rows[s,k,b][field])
            d = [fmean(diff(s,k) for k in KINDS) for s in ids]
            print(a, b, field, end=" ")
            if len(ids) == 1:
                print(d[0])
                continue
            paired(d)
            if group == "gb82" and (a, b, field) in (("C","E","mae"), ("D","D0","damage")):
                print({k: round(fmean(diff(s,k) for s in ids), 9) for k in KINDS})
                print({s: round(v, 9) for s, v in zip(ids, d)})
    return rows, twins, costs, commit, lock

def replay(lab, rows, twins, costs, commit, lock):
    """Opcional. Requiere los archivos originales del ensayo cerrado."""
    run, models = lab / "exam-1", lab / "runs-v2"
    inbox, pred = run / "inbox", run / "predictions"
    check(read(run / "commitment.json") == commit and read(pred / "lock.json") == lock, "locks")
    check(sha(run / "vault/key.json") == commit["key_sha256"], "key")
    check(sha(inbox / "index.json") == commit["inputs"], "index")
    queue = read(inbox / "index.json")
    check(queue.keys() == lock["submissions"].keys(), "queue")
    for name, digest in lock["fingerprint"]["models"].items():
        check(sha(models / name) == digest, name)
    for uid, digest in lock["submissions"].items():
        rec = pred / (uid + ".json")
        check(sha(rec) == digest and sha(pred / (uid + ".npz")) == read(rec)["sha256"], uid)
        check(sha(inbox / (uid + ".npy")) == queue[uid]["sha256"], uid)
    print("Verified 288 submissions, inputs, model and key hashes", flush=True)
    sys.path.insert(0, str(ROOT))
    import torch
    from scripts.exam import tasks
    from vida_forge.verifier import Verifier
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    verifier = Verifier(models)
    seen = set()
    reruns = 0
    max_delta = 0.
    for uid, s, source, ref, key, y, p in tasks(lab / "data", read(run / "vault/key.json")):
        k = p["kind"]
        check(uid not in seen and queue[uid]["params"] == p, uid)
        seen.add(uid)
        measured = np.load(inbox / (uid + ".npy"), allow_pickle=False)
        check(np.array_equal(y, measured), uid)
        info = read(pred / (uid + ".json"))["info"]
        check(int(costs[s,k]["accepted"]) == sum(i["accepted"] for i in info["local_history"]), uid)
        test = s in ("gb82-bulb", "twins-000", "chart-000")
        if test:
            result, _ = verifier.predict(measured, p)
            reruns += 1
        with np.load(pred / (uid + ".npz"), allow_pickle=False) as batch:
            gold = ref.astype(float)
            base = batch["E"]
            original_error = np.abs(gold - base).mean(-1)
            for m in METHODS:
                x, u = batch[m], batch[m + "_u"]
                if test:
                    max_delta = max(max_delta, float(np.abs(result[m].image - x).max()),
                                    float(np.abs(result[m].uncertainty - u).max()))
                if source == "twins":
                    other = key.astype(float)
                    check(np.all(np.abs(gold - other) == .25), uid)
                    for img in (gold, other):
                        check(np.array_equal(img.reshape(96,2,96,2,3).mean((1,3)), y), uid)
                    row = twins[s,m]
                    metrics = dict(a_mse=((gold-x)**2).mean(), b_mse=((other-x)**2).mean(),
                                   empirical_abstention=(u >= .5).mean(),
                                   certified_abstention=batch["abstain"].mean())
                else:
                    row = rows[s,k,m]
                    err = np.abs(gold-x).mean(-1)
                    metrics = dict(mae=err.mean(), coverage=(u < .5).mean(),
                                   damage=((original_error <= .025) & (err > .05)).mean(),
                                   repairs=((original_error > .05) & (err <= .025)).mean(),
                                   changed=(x != base).any(-1).mean(),
                                   accepted_wrong=((u < .5) & (err > .1)).mean())
                for f, value in metrics.items():
                    check(abs(value - float(row[f])) < 6e-11, (s,k,m,f,value,row[f]))
    check(seen == queue.keys(), "missing tasks")
    print("All scores checked for specified fields. Inference reruns", reruns, "max absolute delta", max_delta)
    check(max_delta <= 1e-6, "replay mismatch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", type=Path, help="Optional local archive with exam-1, data, runs-v2")
    args = parser.parse_args()
    inputs = audit()
    if args.lab:
        replay(args.lab, *inputs)
