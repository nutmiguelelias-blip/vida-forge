"""Comprobaciones de la unidad de análisis y de la longitud real del canal."""
from hashlib import sha256

import pytest

from scripts import small_channel, small_report


def rows_for_test():
    info = {str(i): dict(group=g) for i, g in enumerate(
        ["gb82"] * 8 + ["bowl"] * 4 + ["seashell"] * 4 + ["synthetic"] * 4
    )}
    methods = ("mean", "mean_edge", "mean_random", "mean_minimax", *small_channel.SCHEMES)
    paired = ("protected", "protected_edge", "protected_random", "protected_minimax", "guided")
    rows = []
    for rid, meta in info.items():
        values = dict.fromkeys(small_report.METRICS, 1.)
        for m in methods + paired:
            for seed in ((0,) if m in methods else small_report.SEEDS):
                row = dict(id=rid, group=meta["group"], seed=seed, stage=m, **values)
                if m == "guided":
                    row["mse"] = 0.2 if seed == small_report.SEEDS[0] else 1.4
                rows.append(row)
    return info, rows


def test_mean_of_seeds_and_paired_reduction():
    info, rows = rows_for_test()
    assert len(rows) == 360
    out = small_report.report(rows, info)
    assert out["photos"]["n"] == 16
    assert out["synthetic"]["n"] == 4
    reg = out["photos"]["paired"]["guided-protected"]["mse"]
    assert reg["less"] == 16
    for endpoint in ("mean", "lo", "hi"):
        assert reg["reduction_pct"][endpoint] == pytest.approx(20.)
        assert reg["delta"][endpoint] == pytest.approx(-.2)


def test_reject_bad_groups_or_duplicate():
    info, rows = rows_for_test()
    for bad in (rows[:-1], rows[:-1] + rows[:1]):
        with pytest.raises(ValueError):
            small_report.report(bad, info)
    rows[0]["group"] = "synthetic"
    with pytest.raises(ValueError):
        small_report.report(rows, info)


def test_charge_mask_and_refuse_hidden_payload(tmp_path):
    full_bits = 128**2 + 1638 * 3 * 27
    assert full_bits == small_report.EXTRA == 149062
    count = small_channel.MESSAGE_BYTES + small_channel.PAD_BYTES
    assert count == (full_bits + 7) // 8 == 18633
    name = "example-multi.bin"
    for packet in (bytes(count - 1) + b"X", bytes(count - 1), bytes(count + 1)):
        (tmp_path / name).write_bytes(packet)
        log = dict(messages={name: sha256(packet).hexdigest()})
        with pytest.raises(ValueError):
            small_channel.read_message(tmp_path, log, "example", "multi")
