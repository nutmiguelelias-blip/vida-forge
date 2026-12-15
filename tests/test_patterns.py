"""Pruebas de desarrollo. Estas semillas públicas nunca se usan para el examen."""

import json
import unittest

import numpy as np

from vida_forge.patterns import ambiguous_pair, make_chart


class PatternTests(unittest.TestCase):
    def check_rgb(self, image, size):
        self.assertEqual(image.shape, (size, size, 3))
        self.assertEqual(image.dtype, np.float32)
        self.assertTrue(0 <= image.min() <= image.max() <= 1)

    def test_reproducible(self):
        first, key = make_chart(7)
        repeat, duplicate = make_chart(7)
        self.check_rgb(first, 256)
        np.testing.assert_array_equal(first, repeat)
        self.assertEqual(json.loads(json.dumps(key, allow_nan=False)), duplicate)
        self.assertNotIn("seed", key)
        self.assertNotEqual(key["binary"], make_chart(8)[1]["binary"])

    def test_regions(self):
        for size in (128, 160, 256, 1024):
            image, key = make_chart(12, size)
            self.check_rgb(image, size)
            h, q = size // 2, size // 4
            binary = key["binary"]
            self.assertEqual(binary["box"], [0, 0, h, h])
            self.assertEqual(binary["n"], 16)
            grid = np.array([list(row) for row in binary["bits"]])
            self.assertEqual(grid.shape, (16, 16))
            self.assertEqual(set(grid.flat), {"0", "1"})
            expected = (grid == "0").repeat(h // 16, 0).repeat(h // 16, 1)
            np.testing.assert_array_equal(image[:h, :h], np.repeat(expected[..., None], 3, 2))
            self.assertRegex(key["text"]["value"], r"^([A-Z][0-9]){3}$")
            x0, y0, x1, y1 = key["text"]["box"]
            self.assertGreater(np.ptp(image[y0:y1, x0:x1]), 0.5)
            self.assertGreater(np.ptp(image[:h, h:]), 0.9)
            for k in range(3):
                self.assertGreater(np.ptp(image[h:h+q, k*q:(k+1)*q]), 0.7)
            for item in key["shapes"]:
                x0, y0, x1, y1 = item["box"]
                center = image[(y0+y1)//2, (x0+x1)//2]
                np.testing.assert_array_equal(np.rint(center * 255), item["rgb"])
            for i, cycles in enumerate(key["cycles_per_tile"]):
                wave = image[-1, h+i*q:h+(i+1)*q, 0]
                self.assertEqual(np.argmax(abs(np.fft.rfft(wave))[1:]) + 1, cycles)

    def test_ambiguity_exact(self):
        a, b, y = ambiguous_pair(23)
        self.assertTrue(np.all(a != b))
        self.check_rgb(y, 64)
        for original in (a, b):
            self.check_rgb(original, 128)
            measured = original.reshape(64, 2, 64, 2, 3).mean(axis=(1, 3))
            np.testing.assert_array_equal(measured, y)
        for first, second in zip((a, b, y), ambiguous_pair(23)):
            np.testing.assert_array_equal(first, second)
        # Riesgo medio de estimar la media condicional, con originales equiprobables.
        self.assertEqual(np.mean((a - (a + b) / 2) ** 2), 1 / 64)

    def test_invalid_sizes(self):
        for function in (make_chart, ambiguous_pair):
            for size in (96, 130, 1056):
                with self.assertRaises(ValueError):
                    function(1, size)
