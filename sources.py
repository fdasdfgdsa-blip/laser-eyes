"""Capture from Windows, a local looping clip, or the built-in animation."""

import time
from dataclasses import dataclass
from pathlib import Path

import cv2 as cv
import numpy as np
from cv2_enumerate_cameras import enumerate_cameras

from demo import Demo
from phone import Phone


@dataclass(frozen=True)
class Source:
    name: str = ""
    device: int | Path | Phone | None = None

    def open(self):
        if isinstance(self.device, Phone):
            return self.device
        if self.device is None:
            return Demo()
        if isinstance(self.device, Path):
            return Clip(self.device)
        return cv.VideoCapture(self.device, cv.CAP_DSHOW)


def cameras():
    """Never select our own output as an input."""
    return [
        Source(d.name, d.index)
        for d in enumerate_cameras(cv.CAP_DSHOW)
        if "obs virtual" not in d.name.casefold()
    ]


def rate(cap):
    fps = cap.get(cv.CAP_PROP_FPS)
    return fps if 1 <= fps <= 240 else 30


class Clip:
    def __init__(self, path):
        if not path.is_file() or path.suffix.lower() not in {
            ".mp4",
            ".avi",
            ".mov",
            ".mkv",
            ".webm",
        }:
            raise ValueError("Choose a local video file")
        self.reader = cv.VideoCapture(str(path))
        self.interval = 1 / rate(self.reader)
        self.deadline = time.monotonic()

    def get(self, prop):
        return self.reader.get(prop)

    def read(self):
        time.sleep(max(0, self.deadline - time.monotonic()))
        self.deadline = max(self.deadline + self.interval, time.monotonic())
        ok, f = self.reader.read()
        if not ok:
            self.reader.set(cv.CAP_PROP_POS_FRAMES, 0)
            return self.reader.read()
        return ok, f

    def release(self):
        self.reader.release()


class Tracker:
    """Track one face in original pixel coordinates using a small detection image."""

    def __init__(self):
        self.detector = None
        self.prev = None
        self.shape = None

    def detect(self, frame):
        h, w = frame.shape[:2]
        if self.shape != (h, w):
            dims = tuple(max(32, round(x * 14 / max(w, h)) * 32) for x in (w, h))
            model = Path(__file__).with_name("face.onnx").read_bytes()
            self.detector = cv.FaceDetectorYN.create("onnx", model, b"", dims, 0.65)
            self.dims = dims
            self.shape = (h, w)
            self.prev = None
        faces = self.detector.detect(cv.resize(frame, self.dims))[1]
        if faces is None:
            self.prev = None
            return None
        face = max(faces, key=lambda v: v[2] * v[3])
        pts = face[4:14].reshape(5, 2) * np.array([w / self.dims[0], h / self.dims[1]])
        if self.prev is not None:
            distance = np.linalg.norm(pts - self.prev) / w
            weight = min(1, 0.34 + distance * 16)
            pts = weight * pts + (1 - weight) * self.prev
        self.prev = pts
        return pts
