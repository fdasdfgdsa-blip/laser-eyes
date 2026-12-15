import unittest
from unittest.mock import Mock, patch

import numpy as np

from quality import colorize, output_size
from sources import Source
from studio import Studio


class SessionTest(unittest.TestCase):
    def test_size(self):
        self.assertEqual(output_size(640, 480, 1080), (1440, 1080))
        self.assertEqual(output_size(2160, 3840, 720), (720, 1280))
        self.assertEqual(output_size(1920, 1080, 0), (1920, 1080))
        self.assertEqual(output_size(2560, 1080, 1080), (1920, 810))
        for look in range(4):
            self.assertEqual(
                colorize(np.zeros((40, 60, 3), np.uint8), look).shape, (40, 60, 3)
            )

    @patch("pyvirtualcam.Camera")
    def test_privacy(self, cam):
        a = Studio()
        f = np.zeros((80, 120, 3), np.uint8)
        a.deliver(0, f, 30, "demo", "")
        cam.assert_not_called()
        a.cast()
        a.deliver(0, f, 30, "demo", "")
        cam.return_value.send.assert_called_once()
        a.select(Source("Test", 3))
        self.assertFalse(a.broadcast)
        a.cast()
        a.deliver(0, f, 30, "demo", "")
        cam.return_value.send.assert_called_once()
        self.assertIsNone(a.poll()[0])
        a.stop()

    @patch("pyvirtualcam.Camera")
    def test_reopen(self, cam):
        a = Studio()
        cam.side_effect = lambda **kw: Mock(**kw)
        a.cast()
        for h in (360, 720):
            a.deliver(0, np.zeros((h, 640, 3), np.uint8), 30, "demo", "")
        self.assertEqual(cam.call_count, 2)
        self.assertTrue(a.live)
        cam.side_effect = RuntimeError("busy")
        with patch("builtins.print"):
            a.deliver(0, np.zeros((480, 640, 3), np.uint8), 30, "demo", "")
        self.assertTrue(a.output_error)
        self.assertFalse(a.live)
        self.assertIsNotNone(a.poll()[0])
