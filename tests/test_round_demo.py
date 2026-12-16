"""Cotejo de la demostración autónoma con el módulo NumPy, sin usar fotos."""
from base64 import b64encode
from hashlib import sha256
import json
import re
import shutil
import subprocess

import numpy as np
import pytest

from scripts.round_demo import render, ROOT, WEB
from vida_forge.safe_band import inside_band
from vida_forge.safe_rounding import alternatives
from vida_forge.windows import WindowSensor


def test_demo_matches_the_checked_sources():
    page = (WEB / "redondeo.html").read_text(encoding="utf8")
    assert render() == page
    body = re.search("<script>(.*?)</script>", page, re.S).group(1)
    code = b64encode(sha256(body.encode()).digest()).decode()
    assert f"script-src 'sha256-{code}'" in page
    assert "connect-src 'none'" in page
    assert "script src=" not in page
    assert page.count("3 USD") == page.count("7 USD") == 2


@pytest.mark.skipif(not shutil.which("node"), reason="El cotejo JS requiere Node")
def test_python_and_browser_decisions_match():
    program = """
    const {plan} = require('./web/round-core.js');
    const data = JSON.parse(require('node:fs').readFileSync(0,'utf8'));
    const rows = data.map(([p,y,m])=>{
      const z=plan(p,y,m);
      return [z.common,z.balanced,z.forced,z.prudent,z.free,z.cap];
    });
    process.stdout.write(JSON.stringify(rows));
    """
    inp, expected = [], []
    rng = np.random.default_rng(376812)
    for m in (1, 5, 17, 255):
        y = np.tile(np.arange(-1, 4*m + 2), 4)
        a = rng.integers(0, m+1, size=(len(y),4))
        a[::4,0] = 0
        a[1::4,1] = m
        a[2::4,2] = a[2::4,3]
        sensor = WindowSensor(m, 1, 1)
        old = alternatives(a, y, sensor=sensor)
        new = inside_band(a, y, sensor=sensor)
        for i in range(len(y)):
            inp.append([a[i].tolist(), int(y[i]), m])
            expected.append([old["common"].values[i].tolist(), old["balanced"].values[i].tolist(),
                             new.forced.values[i].tolist(), new.prudent.values[i].tolist(),
                             int(old["common"].worst_change[i]), int(new.forced.worst_change[i])])
    out = subprocess.run(["node", "-e", program], cwd=ROOT, input=json.dumps(inp),
                         capture_output=True, check=True, encoding="utf8")
    assert json.loads(out.stdout) == expected
