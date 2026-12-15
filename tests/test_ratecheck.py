import io

import numpy as np
import pytest

from review.ratecheck import audit, read_table


@pytest.fixture
def data():
    lines = ["id,group,branch,family,b,mse,extra"]
    for g, n in zip(("bowl", "seashell", "synthetic", "gb82"), (4, 4, 4, 8)):
        for i in range(n):
            for branch in ("flux", "mean"):
                for family, bits in dict(fixed=[10], none=[0], matched=range(1, 10),
                                         sparse=range(1, 10), group=range(1, 10),
                                         field=range(2, 10), ideal=[1], packet=[1]).items():
                    for b in bits:
                        v = i + 1
                        if family == "packet" and branch == "flux" and g == "bowl":
                            v = 3
                        lines.append(f"{g}{i},{g},{branch},{family},{b},{v},ok")
    return lines


def test_paired(data):
    rows = audit(io.StringIO("\n".join(data[:1] + data[:0:-1])))
    assert len(rows) == 112
    rng = np.random.default_rng(321589)
    a, b, c = [rng.choice(np.arange(1, n+1), (20000, n)) .sum(axis=1) for n in (4, 8, 4)]
    boot = 100 * (a - 12) / (a + b + c)
    center = -200 / 56
    radius = np.quantile(abs(boot - center), .95)
    for subset, branch, family, bits, *scores in rows:
        if (subset, branch) != ("photos", "flux"):
            assert scores == [0] * 5
        elif family == "packet":
            assert scores == pytest.approx([center, *np.quantile(boot, [.025, .975]),
                                             center - radius, center + radius])
        else:
            assert scores == pytest.approx([0, 0, 0, -radius, radius])


@pytest.mark.parametrize("bad", ["", "duplicate", "nan", "inf", "-1", "badgroup", "badbit"])
def test_reject(data, bad):
    line = data.pop()
    if bad == "duplicate":
        data.extend([line, line])
    elif bad == "badgroup":
        data.append(line.replace(",gb82,", ",bowl,"))
    elif bad == "badbit":
        data.append(line.replace("packet,1", "packet,2"))
    elif bad:
        data.append(line.replace(",8,ok", f",{bad},ok"))
    with pytest.raises(ValueError):
        read_table(io.StringIO("\n".join(data)))


def test_zero_resampled_control(data):
    source = "\n".join(data).replace("mean,fixed,10,1,ok", "mean,fixed,10,0,ok")
    with pytest.raises(ValueError, match="Denominador nulo"):
        audit(io.StringIO(source))
