"""Procedural demo. No camera, microphone, assets or network required."""

import math
import time

import cv2 as cv
import numpy as np


def sky():
    rng = np.random.default_rng(42)
    y, x = np.mgrid[:450, :800]
    ramp = (y / 450) ** 2.1
    glow = np.exp(-((x - 505) ** 2 + (y - 339) ** 2) / 49000)
    image = np.clip(
        np.array([44, 17, 12])
        + ramp[..., None] * [158, 44, 106]
        + glow[..., None] * [26, 58, 136],
        0,
        255,
    ).astype("uint8")
    for _ in range(165):
        xx, yy = rng.integers([0, 0], [800, 310])
        star = int(rng.integers(75, 220))
        cv.circle(image, (int(xx), int(yy)), 0, (star, star, star), 1, cv.LINE_AA)
    for k in range(3):
        curve = [
            (x, int(280 + 50 * k + rng.uniform(-40, 40))) for x in range(0, 821, 41)
        ]
        cv.fillPoly(
            image,
            [np.int32(curve + [(820, 450), (0, 450)])],
            [(125, 48, 97), (83, 32, 55), (55, 23, 29)][k],
            cv.LINE_AA,
        )
        cv.polylines(
            image,
            [np.int32(curve)],
            False,
            (158 - 30 * k, 75 - 15 * k, 149 - 39 * k),
            1,
            cv.LINE_AA,
        )
    cv.putText(
        image,
        "L A S E R   /   0 1",
        (26, 35),
        cv.FONT_HERSHEY_DUPLEX,
        0.46,
        (229, 204, 182),
        1,
        cv.LINE_AA,
    )
    return image


class Demo:
    def __init__(self):
        self.start = time.monotonic()
        self.next = self.start
        self.background = sky()

    def get(self, prop):
        return 30

    def release(self):
        pass

    def read(self):
        time.sleep(max(0, self.next - time.monotonic()))
        self.next = time.monotonic() + 1 / 30
        return True, self.draw(self.next - self.start)

    def draw(self, t):
        f = self.background.copy()
        x = 400 + int(78 * math.sin(0.9 * t))
        y = 207 + int(12 * math.cos(1.7 * t))
        yaw = int(14 * math.sin(t * 1.6))

        def oval(dx, dy, rx, ry, c, stroke=-1, start=0, end=360):
            cv.ellipse(
                f, (x + dx, y + dy), (rx, ry), 0, start, end, c, stroke, cv.LINE_AA
            )

        def line(a, b, c, width=2):
            cv.line(f, (x + a[0], y + a[1]), (x + b[0], y + b[1]), c, width, cv.LINE_AA)

        ice = (250, 251, 131)
        rim = (255, 210, 177)
        ink = (46, 23, 21)
        # Flight suit, collar, status lights.
        oval(0, 259, 173, 128, rim)
        oval(0, 265, 170, 126, (171, 113, 102))
        oval(0, 272, 140, 126, ink)
        for side in (-1, 1):
            oval(side * 131, 238, 49, 53, (252, 196, 160))
            oval(side * 131, 244, 45, 46, (193, 123, 110))
            line((side * 109, 190), (side * 70, 242), rim, 12)
        for radius, dy, col in [
            (104, 136, ink),
            (103, 126, rim),
            (92, 125, (115, 70, 69)),
            (79, 121, ice),
            (72, 116, ink),
        ]:
            oval(0, dy, radius, 33, col)
        for i, col in enumerate((ice, (163, 138, 255), rim)):
            line((-19 + i * 19, 203), (-13 + i * 19, 191), col, 7)
        # Headset and antenna.
        line((-68, -85), (-90, -142), rim, 5)
        oval(-90, -142, 12, 12, (230, 112, 212))
        oval(-90, -142, 7, 7, (255, 213, 252))
        for side in (-1, 1):
            oval(side * 130, 3, 26, 47, ink)
            oval(side * 133, 3, 20, 40, (200, 146, 132))
            line((side * 147, -12), (side * 147, 18), ice, 4)
        for a, b, dy, c in [
            (140, 124, 0, ink),
            (137, 120, -1, (163, 98, 93)),
            (135, 114, -6, rim),
            (128, 107, -3, (225, 165, 146)),
        ]:
            oval(0, dy, a, b, c)
        oval(0, -5, 123, 108, (255, 248, 237), 4, 210, 292)
        oval(yaw, 3, 113, 84, (112, 64, 69))
        oval(yaw, 0, 111, 80, ink)
        oval(yaw, -6, 104, 72, (64, 33, 27))
        oval(yaw, 7, 103, 63, ink)
        oval(yaw, 26, 22, 12, ice, 4, 8, 172)
        for sign in (-1, 1):
            dx = yaw + 48 * sign
            oval(dx, -7, 14, 22, (112, 69, 44))
            oval(dx, -7, 10, 18, ice)
            oval(dx - 2, -14, 5, 7, (254, 255, 238))
            for j in range(3):
                off = sign * (59 + j * 6) + yaw
                line((off, 16), (off - 2, 22), (219, 135, 254))
        self.points = np.array(
            [
                [x + yaw - 48, y - 7],
                [x + yaw + 48, y - 7],
                [x + yaw * 2, y + 24],
                [x + yaw - 22, y + 34],
                [x + yaw + 22, y + 34],
            ],
            float,
        )
        return f
