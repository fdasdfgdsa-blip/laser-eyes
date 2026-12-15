import math
from collections import deque

import cv2 as cv
import numpy as np


def pixel(p):
    return tuple(np.rint(p).astype(int))


def lasers(f, points, angle, age, color, style=0):
    a, b, n, left, right = points
    span = max(12, np.linalg.norm(b - a))
    mid = (a + b) * 0.5
    u = (b - a) / span
    v = np.array([-u[1], u[0]])
    if angle is None:
        yaw = (n - mid) @ u / span
        pitch = (n - mid) @ v / max(span * 0.42, ((left + right) * 0.5 - mid) @ v)
        d = u * (yaw * 3.4) + v * ((pitch - 0.49) * 5.5)
        if abs(d[1]) < 0.14 and abs(d[0]) < 0.21:
            d += v * 0.34
    else:
        d = np.array([math.cos(angle), math.sin(angle)])
    size = span * (1 + 0.035 * math.sin(33 * age))
    h, w = f.shape[:2]
    reach = math.hypot(w, h) * min(1, age * 6)
    mask = np.zeros((h, w), np.uint8)
    t = np.linspace(0, 1, 81)[:, None]
    for i, eye in enumerate((a, b)):
        ray = d + (eye - mid) * 0.19 / span
        ray /= max(0.001, np.linalg.norm(ray))
        side = np.array([-ray[1], ray[0]])
        path = eye + ray * t * reach
        if style == 0:
            # Solid beam with a travelling ripple.
            rad = size * (0.032 + 0.046 * t) * (0.93 + 0.07 * np.cos(45 * t - age * 18))
            cv.fillPoly(
                mask,
                [np.int32(np.vstack((path + side * rad, (path - side * rad)[::-1])))],
                235,
                cv.LINE_AA,
            )
        elif style == 1:
            # Two intertwined filaments and a fine core.
            wave = (
                side
                * size
                * 0.089
                * np.sin(t * reach / size * 5 - age * 8)
                * np.minimum(1, t * 20)
            )
            for sign in (-1, 1):
                cv.polylines(
                    mask,
                    [np.int32(path + sign * wave)],
                    False,
                    235,
                    max(1, int(size * 0.025)),
                    cv.LINE_AA,
                )
            cv.line(mask, pixel(eye), pixel(path[-1]), 175, 1, cv.LINE_AA)
        # Style 2 deliberately draws only the glowing eyes and lens flares.
        p = pixel(eye)
        cv.ellipse(
            mask,
            p,
            (max(3, int(size * 0.18)), max(2, int(size * 0.066))),
            math.degrees(math.atan2(u[1], u[0])) + (8 if i == 0 else -8),
            0,
            360,
            255,
            -1,
            cv.LINE_AA,
        )
        for k in range(4):
            q = (
                np.array([math.cos(0.785 * k), math.sin(0.785 * k)])
                * size
                * ((0.57 if style == 2 else 0.32) if k == 0 else 0.17)
            )
            cv.line(mask, pixel(eye - q), pixel(eye + q), 245, 1, cv.LINE_AA)
    small = cv.resize(mask, (w // 3, h // 3), interpolation=cv.INTER_AREA)
    glow = cv.addWeighted(
        cv.GaussianBlur(small, (0, 0), min(8, max(1, size * 0.026))),
        1.5,
        cv.GaussianBlur(small, (0, 0), min(14, max(2, size * 0.082))),
        1.65,
        0,
    )
    halo = cv.resize(glow, (w, h))
    layer = cv.merge([cv.convertScaleAbs(halo, alpha=c / 255) for c in color])
    cv.add(f, layer, f)
    cv.add(f, cv.cvtColor(mask, cv.COLOR_GRAY2BGR), f)


def storm(f, t, calm=False):
    h, w = f.shape[:2]
    cycle = t / 1.26
    phase = cycle % 1
    power = 0.32 * math.sin(math.pi * phase) ** 2 if calm else math.exp(-phase * 5)
    cv.addWeighted(f, 0.91, f, 0, 0, f)
    cv.add(f, (22 + power * 45, 10 + power * 31, 4 + power * 20, 0), f)
    if phase > 0.65 and not calm:
        return
    rng = np.random.default_rng(int(cycle) + 21)
    mask = np.zeros((h, w), np.uint8)

    def bolt(a, b, depth=1):
        path = np.array([a, b], float)
        for j in range(6 if depth else 4):
            m = (path[:-1] + path[1:]) * 0.5
            m += rng.normal(0, np.linalg.norm(b - a) * 0.105 * 0.53**j, m.shape)
            q = np.empty((2 * len(m) + 1, 2))
            q[::2] = path
            q[1::2] = m
            path = q
        cv.polylines(
            mask,
            [np.int32(path)],
            False,
            255 if depth else 153,
            2 if depth else 1,
            cv.LINE_AA,
        )
        if depth:
            for j in [12, 26, 38, 51]:
                bolt(
                    path[j],
                    path[j]
                    + [rng.uniform(-0.24, 0.24) * w, rng.uniform(0.09, 0.36) * h],
                    0,
                )

    for s in [-1, 1]:
        bolt(
            np.array([w * (0.5 + s * rng.uniform(0.04, 0.44)), 0]),
            np.array([w * (0.5 + s * 0.47), h]),
        )
    bloom = cv.GaussianBlur(mask, (15, 15), 4)
    cv.add(
        f,
        cv.merge(
            [
                cv.addWeighted(mask, k * power * 1.6, bloom, k * power * 4, 0)
                for k in (1, 0.87, 0.8)
            ]
        ),
        f,
    )


class Effects:
    def __init__(self):
        rng = np.random.default_rng(42)
        self.noise = np.zeros((256, 256), np.float32)
        for i in range(6):
            self.noise += cv.resize(
                rng.standard_normal((8 << i, 8 << i)).astype("f"),
                (256, 256),
                interpolation=cv.INTER_CUBIC,
            ) * (0.62**i)
        y, x = np.mgrid[-1:1:144j, -1:1:192j].astype("f")
        self.x = x
        self.y = y
        self.radius = np.sqrt(x * x + y * y)
        self.buffer = deque(maxlen=125)
        self.since = None

    def fire(self, f, t, calm=False):
        x, y, r = self.x, self.y, self.radius
        scale = 115 / (1 + 0.38 * t)
        n = cv.remap(
            self.noise,
            128 + x * scale,
            128 + y * scale + 32 * t,
            cv.INTER_LINEAR,
            borderMode=cv.BORDER_WRAP,
        )
        detail = cv.remap(
            self.noise,
            110 + x * 192 + n * 11,
            120 + y * 192 + 53 * t + n * 8,
            cv.INTER_LINEAR,
            borderMode=cv.BORDER_WRAP,
        )
        ring = np.exp(-(((r - min(1.1, t * 1.75) + n * 0.12) / 0.32) ** 2))
        flame = np.maximum(
            0, (ring + 0.38 * r) * (0.82 + 0.24 * n + 0.39 * detail) - 0.22
        )
        p = np.clip(flame * min(1, t * 10, (2.5 - t) * 0.65), 0, 2)
        layer = np.stack(
            [np.maximum(0, p - 0.68) * 310 + p * 23, p * 175, p * 362], axis=2
        )
        cv.add(f, cv.resize(np.uint8(np.clip(layer, 0, 255)), f.shape[1::-1]), f)
        # Embers follow repeatable arcs, independent of the frame rate.
        h, w = f.shape[:2]
        for j in range(56):
            a = j * 2.39996
            age = t - j % 9 * 0.043
            if not 0 < age < 1.6:
                continue
            velocity = 0.54 + 0.075 * (j % 11)

            def position(u, velocity=velocity, a=a):
                radius = velocity * (1 - math.exp(-u * 2))
                return round(w * (0.5 + 0.64 * math.cos(a) * radius)), round(
                    h * (0.5 + 0.85 * math.sin(a) * radius + 0.29 * u * u)
                )

            energy = int(255 * (1 - age / 1.6))
            cv.line(
                f,
                position(age),
                position(max(0, age - 0.025)),
                (energy // 4, energy * 3 // 4, energy),
                1,
                cv.LINE_AA,
            )
        if calm:
            return
        flash = math.exp(-(((t - 0.31) / 0.17) ** 2))
        cv.add(f, (148 * flash, 131 * flash, 120 * flash, 0), f)

    def render(
        self,
        f,
        pts,
        now,
        starts,
        angle,
        color,
        *,
        style=0,
        strength=1.0,
        calm=False,
        prism=None,
    ):
        laser, thunder, fire, slow = starts
        if slow is None:
            self.buffer.clear()
        else:
            if slow != self.since:
                self.buffer.clear()
                self.since = slow
            # Keep the delay line under 128 MiB even for high-resolution sources.
            limit = max(1, (128 * 1024**2) // f.nbytes)
            while len(self.buffer) >= limit:
                self.buffer.popleft()
            self.buffer.append((now, f, pts))
            target = slow + (now - slow) * 0.4
            while len(self.buffer) > 1 and self.buffer[1][0] <= target:
                self.buffer.popleft()
            _, f, pts = self.buffer[0]
            f = f.copy()
        if strength <= 0:
            return f
        blend = min(1.0, strength) * (0.70 if calm else 1.0)
        original = f.copy() if blend < 1 else None
        if prism is not None:
            # Oscillating RGB split, compressed at the edges rather than wrapping.
            _h, w = f.shape[:2]
            age = max(0, now - prism)
            offset = max(1, int(w * (0.007 + 0.004 * math.sin(age * 3))))
            blue, green, red = cv.split(f)
            blue[:, offset:] = blue[:, :-offset].copy()
            red[:, :-offset] = red[:, offset:].copy()
            f = cv.merge([blue, green, red])
        if thunder is not None:
            storm(f, max(0, now - thunder), calm)
        if laser is not None and pts is not None:
            lasers(f, pts, angle, max(0, now - laser), color, style)
        if fire is not None and now - fire < 2.5:
            self.fire(f, max(0, now - fire), calm)
        if original is not None:
            cv.addWeighted(f, blend, original, 1 - blend, 0, f)
        return f
