"""Comprobaciones locales del modelo G33."""
import json
import sys
import unittest
from math import exp
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import phase_counts as pc


class PhaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = pc.report()

    def test_errors(self):
        self.assertEqual(pc.squared_errors(), (51200, 34136, 103256))
        self.assertEqual(str(pc.LIMIT), "149/15120")
        self.assertAlmostEqual(self.data["control_mse"], 3840.104166667)

    def test_threshold(self):
        for name, first in zip(("ideal", "v80", "v50", "classical", "loss", "offset", "noisy"),
                               (4, 8, 21, 11, 15, 33, 10)):
            rows = self.data["scans"][name]["sweep"]
            self.assertEqual(len(rows), first + 1)
            self.assertTrue(all(r["gain_percent"] < 20 for r in rows[:-1]))
            self.assertGreaterEqual(rows[-1]["gain_percent"], 20)
            self.assertEqual(rows[-1]["incident_all"], first * 14336)

    def test_controls(self):
        for name in ("dark", "no_contrast", "quadrature"):
            self.assertAlmostEqual(self.data["controls_at_11_except_dark"][name]["q"], .5)
        self.assertAlmostEqual(self.data["unknown_phase_at_11"]["q"], .5)
        self.assertAlmostEqual(pc.measure(4, 1)["q"], exp(-4) / 2)
        self.assertAlmostEqual(pc.measure(8, .8, efficiency=.5)["q"], pc.measure(4, .8)["q"])
        self.assertLess(exp(-40) * (40 * exp(1) / 129) ** 129, 1.13e-27)
        with self.assertRaises(ValueError):
            pc.measure(40, 1, background=1)

    def test_packet(self):
        for word in range(2 ** 14):
            for noise in (-1, 0, 1):
                received = 3 * word + 1 + noise
                self.assertTrue(0 <= received < 65536)
                self.assertEqual(received // 3, word)

    def test_report(self):
        saved = json.loads((ROOT / "results/sequence/phase.json").read_text())
        self.assertEqual(saved, self.data)


if __name__ == "__main__":
    unittest.main()
