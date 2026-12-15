"""Medición posterior sobre imágenes ya generadas, con y sin regiones conocidas."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

from scripts.clock_control import independent_read
from vida_forge.clockface import correct_time, distance
from vida_forge.assessment import decode_chart
from vida_forge.correct import preserve_patch, select_candidates
from vida_forge.evaluator import evaluate, diagnose
from vida_forge.patterns import make_chart
from vida_forge.scenes import scene_input, historical, protected_mask, SCENE_SEED
from vida_forge.typography import check_languages, read_sign, read_codes, correct_labels, levenshtein


def array(pil):
    return np.asarray(pil, dtype=np.float32)/255


def pixels(x):
    return Image.fromarray(np.clip(np.rint(255*x), 0, 255).astype(np.uint8))


def selection_metrics(proposal, original, mask):
    error = np.abs(proposal-original).mean(-1)
    delta = float(error[~mask].mean())
    return dict(protected_mae=float(error[mask].mean()),
                insufficient_edit=max(0., .05-delta))


def select(images, reference, boxes):
    x = array(reference)
    mask = np.asarray(protected_mask(reference.size, boxes)) > 0
    result = select_candidates(array(images[0]), (array(i) for i in images[1:]),
                               lambda proposal:selection_metrics(proposal, x, mask),
                               primary="protected_mae", budget=len(images)-1)
    return dict(winner_index=result.best_index, history=result.history)


def assess_edit(case, generated, source, boxes, languages):
    mask = np.asarray(protected_mask(source.size, boxes)) > 0
    img, expected = array(generated), array(source)
    restored = img.copy()
    for x, y, right, bottom in boxes:
        updated = preserve_patch(restored, expected[y:bottom, x:right], y, x)
        restored = updated.image
    if not np.array_equal(restored[~mask], img[~mask]):
        raise ValueError("Cambió el exterior")
    metrics = dict(outside_unchanged=True, protected_pixels=int(mask.sum()),
                   output_change_outside=float(np.abs(img-expected)[~mask].mean()))
    for name, current in [("before", img), ("after", restored)]:
        error = np.abs(current-expected)
        score = dict(mae=float(error[mask].mean()),
                     wrong_pixels=int((error[mask].max(-1) > 0).sum()))
        if case == "poster":
            x, y, right, bottom = boxes[0]
            side = right-x
            ref, key = make_chart(SCENE_SEED, side)
            patch = current[y:bottom,x:right]
            q = side//2
            block = q//16
            bits = patch[:q, :q].mean(-1).reshape(16, block, 16, block).mean((1, 3)) < .5
            gold = ref[:q:block, :q:block, 0] < .5
            text = decode_chart(patch, key)
            score.update(bits_wrong=int((bits != gold).sum()), bits_total=256, code=text,
                         cer=levenshtein(key["text"]["value"], text)/6,
                         reference_code=key["text"]["value"])
        else:
            score.update(read_codes(pixels(current), boxes, languages))
        metrics[name] = score
    return pixels(restored), metrics


def check_clock(original):
    after, info = correct_time(original)
    # Esta lectura secundaria usa el centro nominal de la foto, sin los ángulos anteriores.
    geometry = (original.width/2, original.height/2, original.width*5/12)
    for key, photo in [("check_before", original), ("check_after", after)]:
        pair = independent_read(photo, geometry)
        info[key] = dict(angles=pair, errors=None if pair is None else
                         [distance(x,y) for x,y in zip(pair, (318.5, 222.))])
    return after, info


def history_scores(data, degraded, generated, cache):
    from scripts.perceptual import load_metric, distances
    ref = array(historical(data, degraded.width))
    x = array(degraded)
    # Una referencia clásica fija, sin escoger su intensidad por el examen.
    sharpened = np.clip(x+.7*(x-gaussian_filter(x, (1.2, 1.2, 0))), 0, 1)
    comparisons = dict(degraded=x, unsharp=sharpened, flux=array(generated))
    metric = load_metric(cache)
    values = distances(metric, ref, list(comparisons.values()))
    result = {}
    for (name, image), perceptual in zip(comparisons.items(), values):
        quality = evaluate(ref, image)[0]
        result[name] = dict(mae=quality["mae"], psnr=quality["psnr"],
                            ssim=quality["ssim"], lpips_squeeze=perceptual)
    return result


def inspect_case(case, photo, args):
    side = photo.width
    if case == "cafe":
        return None, read_sign(photo, args.languages)
    if case == "clock":
        return check_clock(photo)
    if case == "books":
        return correct_labels(photo, args.languages)
    if case in ("poster", "shelf_edit"):
        source, boxes = scene_input(case, side)
        return assess_edit(case, photo, source, boxes, args.languages)
    if case == "history":
        degraded, _ = scene_input(case, side, args.data)
        return None, history_scores(args.data, degraded, photo, args.cache)
    if case in ("nature", "water"):
        return None, diagnose(array(photo))[0]
    raise ValueError("Escena no contemplada")


def review(args):
    check_languages(args.languages, args.download_ocr)
    args.out.mkdir(exist_ok=True, parents=True)
    records = {}
    for path in sorted(args.images.glob("*.json")):
        record = json.loads(path.read_text(encoding="utf8"))
        case = record["case"]
        name = path.stem
        image_path = path.with_suffix(".png")
        if record["sha256"] != sha256(image_path.read_bytes()).hexdigest():
            raise ValueError(f"Archivo modificado {name}")
        photo = Image.open(image_path).convert("RGB")
        if record["rgb_sha256"] != sha256(photo.tobytes()).hexdigest():
            raise ValueError(f"RGB no coincide {name}")
        t0 = perf_counter()
        corrected, report = inspect_case(case, photo, args)
        seconds = perf_counter()-t0
        digest = None
        if corrected is not None:
            file = args.out/(name+"-after.png")
            corrected.save(file)
            if not np.array_equal(np.asarray(corrected), np.asarray(Image.open(file))):
                raise ValueError("Cambió el resultado al guardar la imagen")
            digest = sha256(file.read_bytes()).hexdigest()
        records[name] = dict(generation=record, diagnosis=report,
                             corrected_file_sha256=digest, review_seconds=seconds)
        print(name, flush=True)
    winners = {}
    for case in ("poster", "shelf_edit"):
        names = sorted(k for k,r in records.items() if r["generation"]["case"] == case)
        if len(names) > 1:
            images = [Image.open(args.images/(k+".png")).convert("RGB") for k in names]
            source, boxes = scene_input(case, images[0].width)
            top = select(images, source, boxes)
            winners[case] = dict(names=names, winner=names[top["winner_index"]], **top)
    target = args.out/"readout.json"
    target.write_text(json.dumps(dict(cases=records, selection=winners), indent=2,
                                 allow_nan=False, ensure_ascii=False)+"\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    import torch
    import psutil
    torch.set_num_threads(1)
    if hasattr(psutil, "BELOW_NORMAL_PRIORITY_CLASS"):
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    parser = argparse.ArgumentParser()
    for k in ("images", "out", "data", "cache", "languages"):
        parser.add_argument("--"+k, required=True, type=Path)
    parser.add_argument("--download-ocr", action="store_true")
    review(parser.parse_args())
