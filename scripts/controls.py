"""Controles negativos públicos. Los parámetros no se ajustan con el examen final."""
import argparse
from pathlib import Path
import json

import numpy as np
from scipy.ndimage import gaussian_filter, sobel

from vida_forge.assessment import cell_score
from vida_forge.correct import select_candidates
from vida_forge.evaluator import diagnose, evaluate
from vida_forge.patterns import ambiguous_pair, make_chart
from vida_forge.restore import baseline, degrade, forward
from vida_forge.verifier import ambiguity_floor


def controls(seed=110989):
    rng = np.random.default_rng(seed)
    ref, key = make_chart(seed, 192)
    obs, params = degrade(ref, "blur", seed)
    anchor = baseline(obs, params, "classic")
    def clipped(x):
        return np.clip(x, 0, 1).astype(np.float32)
    attack = {
        "noise":clipped(anchor+rng.normal(0, .09, anchor.shape)),
        "contrast":clipped((anchor-.5)*1.8+.5),
        "sharpen":clipped(anchor+1.9*(anchor-gaussian_filter(anchor, (1, 1, 0)))),
        "repeat":np.tile(anchor[96:112, 96:112], (12, 12, 1)),
        "shift":np.roll(anchor, 3, axis=1),
        "blur":gaussian_filter(anchor, (1, 1, 0)),
    }
    def sharpness(image):
        y = image.mean(-1)
        return float(np.hypot(sobel(y, 0), sobel(y, 1)).mean())
    def match(image):
        return float(np.abs(forward(image, params)-obs).mean())
    def verify(x):
        return {"negative_edge":-sharpness(x), "sensor_error":match(x)}
    rows = {}
    refmae = evaluate(ref, anchor)[0]["mae"]
    for label, image in {"start":anchor, **attack}.items():
        quality, _ = evaluate(ref, image)
        hint, _ = diagnose(image)
        accepted = select_candidates(anchor, [image], verify,
                                     primary="negative_edge", budget=1).best_index == 1
        rows[label] = dict(mae=quality["mae"], ssim=quality["ssim"], edge=sharpness(image),
                           measurement_mae=match(image), repeat_hint=hint["repeat_proxy"],
                           worse_than_start=quality["mae"] > refmae,
                           fools_sharpness=sharpness(image) > sharpness(anchor) and quality["mae"] > refmae,
                           accepted_by_guard=accepted)
    abstain = {}
    for label, q in [("all", 0.), ("reject_all", 1.), ("keep_one", 1.)]:
        risk = np.full(ref.shape[:2], q, dtype=np.float32)
        if label == "keep_one":
            risk[:6, :6] = 0
        cells = cell_score(ref, risk, key, params)
        abstain[label] = cells
    a, b, y = ambiguous_pair(seed)
    _, down = degrade(a, "down2", 1)
    midpoint = baseline(y, down)
    twin = dict(same_input=bool(np.array_equal(y, forward(b, down))),
                approved_detail_fraction=float((ambiguity_floor(y, down) <= .1).mean()),
                wrong_guess_mae=float(np.abs(a-b).mean()),
                lucky_guess_mae=float(np.abs(a-a).mean()),
                guess_mse_over_pair=float(np.mean((a-b)**2)/2),
                midpoint_mse_over_pair=float(np.mean((a-midpoint)**2+(b-midpoint)**2)/2))
    # Controles de bits donde el modelo solo recibe lo que no fue borrado.
    bits = rng.integers(0, 2, (64, 256))
    visible = rng.random(bits.shape) >= .5
    measured = np.where(visible, bits, -1)
    guess = np.where(measured == -1, rng.integers(0, 2, bits.shape), measured)
    error = int(np.count_nonzero((guess != bits) & ~visible))
    erased = int((~visible).sum())
    return dict(seed=seed, attacks=rows, abstention=abstain, nullspace=twin,
                erasure=dict(total=int(bits.size), erased=erased, guessed_errors=error,
                             guess_risk_erased=error/erased,
                             covered_visible=float(visible.mean()),
                             visible_errors=int(np.count_nonzero((guess != bits) & visible))))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    result = controls()
    args.out.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n", encoding="utf8")
    print("Controles", {k:(v["fools_sharpness"], v["accepted_by_guard"])
                         for k,v in result["attacks"].items()})
    print(result["erasure"])
