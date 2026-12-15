"""Selección y corrección con restricciones observables, sin verdad reservada."""

from collections.abc import Mapping
from dataclasses import dataclass
from numbers import Integral, Real

import numpy as np

from .restore import _rgb


@dataclass
class Result:
    image: np.ndarray
    losses: dict[str, float] | None
    history: list[dict]
    reason: str
    best_index: int


def _integer(value, minimum=0):
    if isinstance(value, bool) or not isinstance(value, Integral) or value < minimum:
        raise ValueError(f"Expected an integer >= {minimum}")
    return int(value)


def _number(value):
    if isinstance(value, bool) or not isinstance(value, Real) or not np.isfinite(float(value)):
        raise ValueError("Expected finite real number")
    return float(value)


def _measure(verify, image):
    if verify is None:
        return None
    raw = verify(image.copy())
    if raw is None:
        return None
    if not isinstance(raw, Mapping) or any(not isinstance(k, str) for k in raw):
        raise ValueError("Expected named losses")
    if not raw or any(v is None for v in raw.values()):
        return None
    try:
        return {k: _number(v) for k, v in raw.items()}
    except ValueError:
        # Un resultado indefinido jamás permite aprobar una edición.
        return None


def _search(initial, verify, propose, mask, primary, budget, tolerances, min_gain, patience):
    _rgb(initial)
    budget = _integer(budget)
    local = patience is not None
    if local:
        patience = _integer(patience, 1)
    limits = {k: _number(v) for k, v in (tolerances or {}).items()}
    threshold = _number(min_gain)
    if threshold < 0 or any(v < 0 for v in limits.values()) or primary in limits:
        raise ValueError("Nonnegative tolerances only for secondary losses")

    best = initial.copy()
    base = current = _measure(verify, best)
    history = [dict(step=0, losses=base, accepted=False, reason="initial")]
    best_index = stalled = 0
    if not base or primary not in base:
        return Result(best, base, history, "no_observation", 0)
    if limits.keys() - base.keys():
        raise ValueError("Unknown tolerance key")

    reason = "budget"
    for step in range(1, budget + 1):
        if local:
            region = mask(best.copy(), step) if callable(mask) else mask
            region = np.asarray(region).copy()
            if region.dtype != np.bool_ or region.shape != best.shape[:2]:
                raise ValueError("Expected boolean HxW mask")
            if not region.any():
                reason = "empty_mask"
                break
            proposal = propose(best.copy(), region.copy(), step)
        else:
            proposal = next(propose, None)
        if proposal is None:
            reason = "exhausted"
            break
        _rgb(proposal, *best.shape[:2])
        if local:
            # El generador puede alterar toda la escena. Solo copiamos la zona permitida.
            trial = best.copy()
            trial[region] = proposal[region]
        else:
            trial = proposal.copy()
        losses = _measure(verify, trial)
        violations = []
        if losses is None or losses.keys() != base.keys():
            decision = "no_observation"
        else:
            for key in base:
                if key == primary:
                    continue
                # Evita que pequeñas regresiones se acumulen entre iteraciones.
                anchor = min(base[key], current[key]) if local else base[key]
                if losses[key] > anchor + limits.get(key, 0.0):
                    violations.append(key)
            # Al ordenar propuestas independientes el umbral se fija una sola vez.
            reference_loss = current[primary] if local else base[primary]
            gain = reference_loss - losses[primary]
            if violations:
                decision = "regression"
            elif gain <= threshold or losses[primary] >= current[primary]:
                decision = "no_gain"
            else:
                decision = "improved"
        accepted = decision == "improved"
        history.append(dict(step=step, losses=losses, accepted=accepted,
                            reason=decision, violations=violations))
        if accepted:
            best, current, best_index, stalled = trial, losses, step, 0
        elif local:
            stalled += 1
            if stalled >= patience:
                reason = "stalled"
                break
    return Result(best, current, history, reason, best_index)


def select_candidates(initial, candidates, verify, *, primary, budget=4,
                      tolerances=None, min_gain=0.0):
    """Minimiza una pérdida entre candidatos admisibles respecto a la imagen inicial."""
    return _search(initial, verify, iter(candidates), None, primary, budget,
                   tolerances, min_gain, None)


def correct_local(initial, mask, propose, verify, *, primary, budget=4,
                  tolerances=None, min_gain=0.0, patience=1):
    """Aplica propuestas solo dentro de la máscara y detiene el ciclo sin progreso."""
    if patience is None:
        raise ValueError("Expected positive patience")
    return _search(initial, verify, propose, mask, primary, budget,
                   tolerances, min_gain, patience)


def preserve_patch(edited, patch, top, left):
    """Repone un recorte público, alineado y sin escalar. No infiere contenido oculto."""
    _rgb(edited)
    _rgb(patch)
    top, left = _integer(top), _integer(left)
    h, w = patch.shape[:2]
    if top + h > edited.shape[0] or left + w > edited.shape[1]:
        raise ValueError("Patch outside image")
    box = np.s_[top:top+h, left:left+w]
    mask = np.zeros(edited.shape[:2], dtype=bool)
    mask[box] = True

    def replace(image, region, step):
        image[box] = patch
        return image

    def verify(image):
        return {"wrong_pixels": np.count_nonzero(np.any(image[box] != patch, axis=2))}

    result = correct_local(edited, mask, replace, verify, primary="wrong_pixels", budget=1)
    if result.losses["wrong_pixels"] or result.image[~mask].tobytes() != edited[~mask].tobytes():
        raise RuntimeError("Patch preservation failed")
    return result
