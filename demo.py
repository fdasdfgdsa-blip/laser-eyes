"""Synthetic source to try effects without opening any real cameras."""

import math
import time

import cv2 as cv
import numpy as np


class Demo:
    def __init__(self):
        self.start = time.monotonic()
        self.next = self.start
        self.background = np.zeros((450, 800, 3), np.uint8)
        self.background[:] = (32, 19, 15)
        for x in range(0, 800, 40):
            cv.line(self.background, (x, 0), (x, 450), (53, 30, 26))
        for y in range(0, 450, 40):
            cv.line(self.background, (0, y), (800, y), (53, 30, 26))
        cv.putText(
            self.background,
            "DEMO  /  NO CAMERA",
            (25, 36),
            cv.FONT_HERSHEY_DUPLEX,
            0.55,
            (244, 180, 132),
            1,
            cv.LINE_AA,
        )

    def get(self, prop):
        return 30

    def release(self):
        pass

    def read(self):
        time.sleep(max(0, self.next - time.monotonic()))
        self.next = time.monotonic() + 1 / 30
        t = self.next - self.start
        f = self.background.copy()
        x, y = 400 + int(84 * math.sin(t)), 200 + int(18 * math.cos(1.7 * t))
        cv.ellipse(f, (x, 487), (172, 142), 0, 0, 360, (159, 104, 75), -1, cv.LINE_AA)
        for r, c in [(124, (255, 205, 151)), (118, (136, 87, 55)), (106, (46, 29, 25))]:
            cv.circle(f, (x, y), r, c, -1, cv.LINE_AA)
        for i in [-1, 1]:
            cv.circle(f, (x + i * 46, y), 14, (253, 247, 189), -1, cv.LINE_AA)
        cv.ellipse(f, (x, y + 38), (28, 15), 0, 0, 180, (245, 217, 153), 4, cv.LINE_AA)
        self.points = np.array(
            [
                [x - 46, y],
                [x + 46, y],
                [x + 23 * math.sin(t), y + 36],
                [x - 28, y + 48],
                [x + 28, y + 48],
            ],
            float,
        )
        return True, f
