import hashlib
import unittest
from pathlib import Path

import numpy as np

from demo import Demo
from effects import Effects
from quality import grade, resize
from sources import Tracker


class Tests(unittest.TestCase):
    def setUp(self):
        self.f = np.zeros((240, 320, 3), np.uint8)
        self.fx = Effects()

    def test_model(self):
        path = Path(__file__).resolve().parents[1] / "face.onnx"
        self.assertEqual(
            hashlib.sha256(path.read_bytes()).hexdigest(),
            "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4",
        )
        detector = Tracker()
        self.assertIsNone(detector.detect(self.f))

    def test_modes(self):
        self.assertEqual(grade(self.f).dtype, np.uint8)
        self.assertEqual(resize(self.f, 1080).shape, (1080, 1440, 3))
        self.assertEqual(resize(self.f, 2160).shape, (2160, 2880, 3))
        self.assertIs(resize(self.f, 0), self.f)

    def test_effects(self):
        src = Demo()
        _, f = src.read()
        for modes in [
            (0, None, None, None),
            (None, 0, None, None),
            (None, None, 0, None),
            (0, 0, 0, 0),
        ]:
            out = self.fx.render(
                f.copy(), src.points, 0.31, modes, None, (255, 109, 203)
            )
            self.assertFalse(np.array_equal(out, f), modes)
            self.assertEqual(out.shape, f.shape)
        self.assertFalse(
            self.fx.render(self.f, None, 1, (0, None, None, None), None, None).any()
        )

    def test_slow(self):
        for i in range(11):
            out = self.fx.render(
                self.f + i, None, i / 10, (None, None, None, 0), None, None
            )
        self.assertEqual(out[0, 0, 0], 4)
        self.fx.render(self.f, None, 2, (None,) * 4, None, None)
        self.assertFalse(self.fx.buffer)
