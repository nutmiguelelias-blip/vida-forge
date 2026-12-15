"""Pruebas sin imágenes, ficheros de examen ni modelos."""
import unittest
from unittest.mock import patch

import numpy as np

from scripts.window_view import STAGES, collect, main, render


class FakeGallery:
    def __init__(self):
        self.ids = [str(i) * 24 for i in range(3)]
        self.values = {(rid, 123, "protected", stage): {"mse": "65025"}
                       for rid in self.ids for stage in STAGES if stage != "truth"}

    def extreme_scenes(self):
        return [(rid, "</script>contenido externo", gain)
                for rid, gain in zip(self.ids, (1.5, -2, 0))]

    def read_truth(self, rid):
        return np.full((256, 256, 3), 255, dtype=np.uint8)

    def read_mask(self, rid, method, stage):
        return np.arange(128**2).reshape(128, 128) < 1638

    def read_result(self, rid, method, stage, seed):
        return np.zeros((256, 256, 3), dtype=np.uint8)


class WindowViewTest(unittest.TestCase):
    def sample(self, gallery):
        def heat(error, scale):
            if scale == 64:
                self.assertTrue(np.all(error == 255))
                return np.zeros_like(error)
            if scale == 1:
                return "asked" if np.count_nonzero(error) == 1638 else "empty"
            self.assertEqual(scale, 75)
            return "updated" if (error == 0).sum() == 1638 else "prior"
        return collect(gallery, 123, lambda x: x if isinstance(x, str) else "map" if x.ndim == 2 else "rgb",
                       heat, lambda g, rid: np.ones((128, 128)))

    def test_stages(self):
        gallery = FakeGallery()
        data = self.sample(gallery)
        self.assertEqual([s["gain"] for s in data["scenes"]], [1.5, -2, 0])
        for scene in data["scenes"]:
            items = scene["items"]
            self.assertEqual(len(items), 12)
            self.assertIsNone(items["truth"]["bits"])
            self.assertIsNone(items["truth"]["mse"])
            for stage in ("native", "projected", "certified"):
                self.assertEqual(items[stage]["bits"], 491520)
                self.assertEqual(items[stage]["volume"], "prior")
                self.assertEqual(items[stage]["queries"], "empty")
            for stage in ("random", "spread", "volume", "rounded_volume", "edge",
                          "edge_volume", "disagreement", "minimax"):
                self.assertEqual(items[stage]["volume"], "updated")
                self.assertEqual(items[stage]["queries"], "asked")
                self.assertEqual(items[stage]["bits"], 640582)
                self.assertEqual(items[stage]["error"], "map")
        html = render(data)
        self.assertNotIn("contenido externo", html)
        self.assertNotIn(gallery.ids[1], html)
        self.assertNotIn("https:", html)
        self.assertNotIn("__DATA__", html)
        self.assertEqual(html.count("</script>"), 1)

    def test_reject_paths_before_reading(self):
        gallery = FakeGallery()
        gallery.ids[0] = "../otro"
        with self.assertRaisesRegex(ValueError, "Identificador"):
            self.sample(gallery)

    def test_reject_score(self):
        gallery = FakeGallery()
        gallery.values[gallery.ids[0], 123, "protected", "native"]["mse"] = "0"
        with self.assertRaisesRegex(ValueError, "MSE"):
            self.sample(gallery)

    def test_local_output_only_outside_repo(self):
        argv = "view --exam x --requests x --recon x --scores x --tables x --out".split()
        for target in ("local.html", "../local.png"):
            with patch("sys.argv", argv + [target]), patch("sys.stderr"), self.assertRaises(SystemExit):
                main()
