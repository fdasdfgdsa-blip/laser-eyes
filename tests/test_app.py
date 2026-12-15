import hashlib
import unittest
from unittest.mock import Mock, patch

import cv2 as cv
import numpy as np

from app import App, base, detect
from demo import Demo
from effects import Effects
from quality import grade, scale


class Tests(unittest.TestCase):
    def setUp(self):
        self.f = np.zeros((240, 320, 3), np.uint8)
        self.fx = Effects()

    def test_model(self):
        path = base / "face.onnx"
        self.assertEqual(
            hashlib.sha256(path.read_bytes()).hexdigest(),
            "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4",
        )
        detector = cv.FaceDetectorYN.create(str(path), "", (320, 256), 0.65)
        self.assertIsNone(detect(self.f, detector, (320, 256), None))

    def test_modes(self):
        self.assertEqual(grade(self.f).dtype, np.uint8)
        self.assertEqual(scale(self.f, 1080).shape, (1080, 1440, 3))
        self.assertEqual(scale(self.f, 2160).shape, (2160, 2880, 3))
        self.assertIs(scale(self.f, 0), self.f)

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

    def test_camera_switch(self):
        a = App.__new__(App)
        a.cam = Mock()
        a.cam.current.return_value = 0
        a.devices = [Mock(index=2)]
        a.r = Mock()
        a.broadcast = True
        a.choose()
        self.assertFalse(a.broadcast)

    @patch("pyvirtualcam.Camera")
    def test_output(self, cam):
        a = App.__new__(App)
        a.output = None
        a.fps = 24
        a.broadcast = False
        a.publish(self.f)
        cam.assert_not_called()
        a.broadcast = True
        cam.side_effect = lambda **kw: Mock(**kw)
        a.publish(self.f)
        first = a.output
        first.send.assert_called_once()
        a.publish(scale(self.f, 480))
        first.close.assert_called_once()
        self.assertEqual(a.output.height, 480)
        a.broadcast = False
        a.publish(self.f)
        self.assertIsNone(a.output)
        cam.side_effect = RuntimeError("simulated busy camera")
        a.broadcast = True
        with patch("builtins.print"):
            a.publish(self.f)
        self.assertTrue(a.failed)
        self.assertFalse(a.broadcast)
