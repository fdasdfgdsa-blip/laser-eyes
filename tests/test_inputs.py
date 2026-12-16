"""Run the actual Qt interface against synthetic frames only."""

import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import cv2 as cv
import numpy as np
from PySide6.QtCore import QSettings, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from app import Preview, Window
from sources import Clip, Source, cameras


class InputTest(unittest.TestCase):
    def test_device_order(self):
        devices = [Mock(index=i) for i in range(3)]
        for device, name in zip(devices, ["USB", "OBS Virtual Camera", "Phone"]):
            device.name = name
        with patch("sources.enumerate_cameras", return_value=devices):
            self.assertEqual(cameras(), [Source("USB", 0), Source("Phone", 2)])

    def test_loop(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.avi"
            out = cv.VideoWriter(
                str(path), cv.VideoWriter_fourcc(*"MJPG"), 30, (160, 120)
            )
            self.assertTrue(out.isOpened())
            for brightness in (15, 185):
                out.write(np.full((120, 160, 3), brightness, dtype=np.uint8))
            out.release()
            clip = Clip(path)
            try:
                values = [int(clip.read()[1].mean()) for _ in range(3)]
                self.assertEqual(values[0], values[2])
                self.assertLess(values[0], values[1])
            finally:
                clip.release()


class InterfaceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyle("Fusion")

    def test_padded_phone_preview(self):
        preview = Preview()
        preview.resize(720, 480)
        frame = np.zeros((480, 736, 3), np.uint8)[:, :720]
        frame[:] = (10, 150, 230)
        self.assertFalse(frame.flags.c_contiguous)
        preview.put(frame)
        color = preview.grab().toImage().pixelColor(360, 240)
        self.assertEqual(color.getRgb(), (230, 150, 10, 255))

    def test_phone_panel(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch("app.cameras", return_value=[]),
            patch("app.addresses", return_value=["127.0.0.1"]),
            patch("app.APK") as apk,
            patch(
                "app.QSettings",
                return_value=QSettings(
                    str(Path(tmp) / "test.ini"), QSettings.IniFormat
                ),
            ),
        ):
            apk.exists.return_value = True
            win = Window(False, "ru")
            try:
                win.show()
                win.connect_phone()
                deadline = time.monotonic() + 5
                while not win.qr.url and time.monotonic() < deadline:
                    self.app.processEvents()
                    time.sleep(0.01)
                self.assertTrue(win.pair_panel.isVisible())
                self.assertEqual(win.qr.url, win.phone.url)
                old = win.phone.key
                win.renew.click()
                self.assertNotEqual(win.phone.key, old)
                self.assertEqual(win.qr.url, win.phone.url)
                self.assertEqual(win.qr.pixmap().width(), win.qr.pixmap().height())
                win.fullscreen()
                win.fullscreen()
                win.select(0)
                win.paint_frame()
                self.assertTrue(win.pair_panel.isHidden())
            finally:
                win.close()
                self.app.processEvents()

    def test_private_demo(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch("app.cameras") as cams,
            patch("pyvirtualcam.Camera") as virtual,
        ):
            prefs = QSettings(str(Path(tmp) / "test.ini"), QSettings.IniFormat)
            with patch("app.QSettings", return_value=prefs):
                win = Window(True, "en")
            try:
                win.show()
                win.activateWindow()
                deadline = time.monotonic() + 5
                while not win.stats.text() and time.monotonic() < deadline:
                    self.app.processEvents()
                    time.sleep(0.01)
                self.assertEqual(win.engine.state, "demo")
                self.assertFalse(win.view.pixmap().isNull())
                QTest.keyClick(win, Qt.Key_1)
                self.assertIsNotNone(win.engine.settings.mix.starts[0])
                win.stylebox.setCurrentIndex(1)
                win.locale_swap()
                self.assertEqual(win.language, "ru")
                self.assertEqual(win.stylebox.currentIndex(), 1)
                for k in (2, 3, 4, 6, 5):
                    win.buttons[k].click()
                self.assertIsNotNone(win.engine.settings.mix.scene)
                win.fullscreen()
                win.fullscreen()
                self.assertFalse(win.full)
                self.assertEqual(win.main_layout.indexOf(win.view), 1)
                cams.assert_not_called()
                virtual.assert_not_called()
            finally:
                win.close()
                self.app.processEvents()
            self.assertFalse(win.engine.is_alive())
