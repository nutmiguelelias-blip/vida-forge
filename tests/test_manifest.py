"""Pruebas sin red ni acceso al examen fotográfico."""

import io
import json
import unittest
from unittest.mock import Mock

import numpy as np
from PIL import Image, ImageOps

from scripts.fetch_data import distance, fingerprints, read_manifest, verify


class ManifestTests(unittest.TestCase):
    def test_provenance(self):
        records = read_manifest()
        fields = {"title", "author", "page", "license", "license_url", "accessed",
                  "revision", "sha256", "bytes", "width", "height", "scene"}
        self.assertEqual({r["split"] for r in records}, {"dev", "external"})
        for item in records:
            self.assertTrue(all(item[field] for field in fields))
            if item["source"] in ("gb82", "nasa-apollo"):
                self.assertEqual(item["split"], "external")

    def test_reject_repeated_digest_and_source_leak(self):
        records = read_manifest()
        first = records[0]
        other = next(r for r in records if r["split"] != first["split"])
        path = Mock()
        for key in ("sha256", "source", "scene"):
            modified = {**other, key: first[key]}
            path.read_text.return_value = json.dumps({"version": 1, "items": [first, modified]})
            with self.subTest(key=key), self.assertRaises(ValueError):
                read_manifest(path)

    def test_modified_bytes(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            verify(b"abc", {"id": "example", "bytes": 3, "sha256": "0" * 64})

    def test_thumbnail_jpeg_mirror(self):
        # Dos patrones independientes, con detalle grueso para sobrevivir a la compresión.
        rng = np.random.default_rng(214)
        images = [
            Image.fromarray(rng.integers(0, 256, (18, 24, 3), dtype=np.uint8))
            .resize((512, 384), Image.Resampling.BICUBIC)
            for _ in range(2)
        ]
        original = fingerprints(images[0])
        thumb = ImageOps.mirror(images[0])
        thumb.thumbnail((96, 96))
        buffer = io.BytesIO()
        thumb.save(buffer, "JPEG", quality=75)
        with Image.open(buffer) as recoded:
            self.assertLessEqual(distance(original, fingerprints(recoded)), 9)
        self.assertGreater(distance(original, fingerprints(images[1])), 9)
