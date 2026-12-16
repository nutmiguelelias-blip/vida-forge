"""Si cambia el registro, la auditoría local debe fallar."""
import json

import pytest

from scripts.census_check import HERE, audit


def test_census_checks():
    assert audit() == {"records":2, "reported_cases_each":38654705664,
                       "probes":81, "separate_bits":37, "joint_bits":36,
                       "five_bits":176, "five_bytes":22}


@pytest.mark.parametrize("name,field", [("linear","kernel"), ("joint","pair_errors"),
                                      ("joint","probes"), ("linear","entered")])
def test_changed_record(tmp_path, name, field):
    for f in ("linear","joint"):
        data = json.loads((HERE/(f+".json")).read_text(encoding="utf8"))
        if f == name:
            report = data["report"]
            if field == "probes":
                report[field]["0"][0] += 1
            elif field == "kernel":
                report[field] = "0"*64
            else:
                report[field][4] += 1
        (tmp_path/(f+".json")).write_text(json.dumps(data), encoding="utf8")
    with pytest.raises(ValueError):
        audit(tmp_path)
