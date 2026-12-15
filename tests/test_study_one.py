"""Comprueba las dos ediciones del estudio I a partir de los registros numéricos."""
import csv
import json
from pathlib import Path
import re
from xml.etree import ElementTree

from scripts.article_figures import make

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def report(name):
    return json.loads((ROOT / "results" / name).read_text(encoding="utf8"))


def manuscripts():
    return [(DOCS / name).read_text(encoding="utf8") for name in ("ARTICLE.md", "ARTICLE.en.md")]


def test_figures_against_data(tmp_path):
    make(tmp_path)
    for p in tmp_path.glob("*.svg"):
        expected = (DOCS / "figures/article" / p.name).read_text(encoding="utf8")
        # Los redondeos de píxel pueden diferir en el último decimal de una coordenada.
        def vertices(s):
            return re.sub(r"\d+\.\d+", lambda m: str(round(float(m[0]), 3)), s)
        assert vertices(p.read_text(encoding="utf8")) == vertices(expected)
        tree = ElementTree.fromstring(expected)
        if p.stem.startswith("motivation-"):
            assert len(tree.findall("{*}path")) == 72
        assert not tree.findall(".//{*}script")


def test_language_versions_and_sources():
    for md in manuscripts():
        assert len(md.split("\n\n---\n\n")) == 8
        for link in re.findall(r"\]\((.*?)\)", md):
            if link.startswith("https://"):
                continue
            file = (DOCS / link.split("#")[0]).resolve()
            assert file.is_relative_to(ROOT) and file.is_file(), file.name
        assert len(re.findall(r"!\[", md)) == 12


def _check(value, places, signed=False):
    es, en = manuscripts()
    token = format(value, ("+" if signed else "") + f".{places}f").replace("-", "−")
    assert token in en
    assert token.replace(".", ",") in es


def test_protected_network_effects():
    gb = report("exam-v1/summary.json")["sources"]["gb82"]
    perceptual = report("exam-v1/perceptual.json")["sources"]["gb82"]
    replica = report("museum/report.json")["effects"]
    for metric, scale, digits in (("mae", 1, 6), ("damage", 100, 4), ("repairs", 100, 4)):
        for method in ("D0", "D"):
            _check(gb["averages"][method][metric] * scale, digits)
        effect = gb["paired"]["D-D0"][metric]
        for tag in ("delta", "lo", "hi"):
            _check(effect[tag] * scale, digits)
        second = replica[metric.removesuffix("s")]
        for tag in ("D0", "D", "delta", "lower", "upper"):
            _check(second[tag] * scale, digits)
        _check(100 * (1 - second["D"] / second["D0"]), 2)
    _check(100 * (1 - gb["averages"]["D"]["mae"] / gb["averages"]["D0"]["mae"]), 2)
    for tag in ("delta", "lo", "hi"):
        _check(perceptual["paired"]["D-D0"][tag], 6, True)
        for pair in ("C-E", "C-B"):
            _check(gb["paired"][pair]["mae"][tag], 6, True)


def test_outputs_and_counterexamples():
    head = report("head/report.json")["summary"]["all"]
    for tag in ("delta", "lo", "hi"):
        _check(head["paired"]["protected-plain"]["mae"][tag], 6, True)
    for values in head["means"].values():
        for metric in ("mae", "ssim", "flow_mse"):
            _check(values[metric], 6)
    rows = report("generation.json")["cases"]
    assert len(rows) == 18
    for seed in range(12583, 12586):
        result = rows["clock-" + str(seed)]["diagnosis"]
        assert max(result["check_after"]["errors"]) < 2.24
    assert rows["books-12595"]["diagnosis"]["after"]["exact_codes"] == 8
    assert [rows[f"poster-{n}"]["diagnosis"]["before"]["bits_wrong"]
            for n in range(12643,12646)] == [0,0,118]
    hist = rows["history-12655"]["diagnosis"]
    for k in ("degraded", "flux", "unsharp"):
        _check(hist[k]["mae"], 5)
    with (ROOT / "results/exam-v1/rows.csv").open(encoding="utf8") as f:
        first = {r["method"]: r for r in csv.DictReader(f)
                 if r["scene"] == "chart-000" and r["kind"] == "blur"}
    assert first["A"]["bit_correct"] == "183" and first["A"]["bit_unknown"] == "73"
    assert first["D"]["bit_correct"] == first["E"]["bit_correct"] == "256"
