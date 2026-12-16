"""Thread-safe preview, local processing and opt-in virtual camera."""

import os
import threading
import time
from dataclasses import dataclass, field, replace

import cv2 as cv
import numpy as np

from effects import Effects
from phone import Phone
from quality import colorize, resize
from sources import Source, Tracker, rate
from timeline import Mix

cv.setNumThreads(3)


@dataclass(frozen=True)
class Settings:
    color: tuple = (255, 104, 181)
    style: int = 0
    strength: float = 0.85
    angle: float | None = None
    calm: bool = False
    mirror: bool = False
    look: int = 0
    height: int = 0
    mix: Mix = field(default_factory=Mix)


ERRORS = (RuntimeError, ValueError, OSError, ImportError, TypeError, cv.error)


class Output:
    def __init__(self):
        self.camera = None
        self.format = None

    def close(self):
        if self.camera is not None:
            camera, self.camera = self.camera, None
            camera.close()

    def send(self, f, fps):
        import pyvirtualcam as vc

        h, w = f.shape[:2]
        if w % 2 or h % 2:
            f = cv.copyMakeBorder(f, 0, h % 2, 0, w % 2, cv.BORDER_REPLICATE)
            h, w = f.shape[:2]
        if self.format != (w, h, fps):
            self.close()
        if self.camera is None:
            self.camera = vc.Camera(
                width=w, height=h, fps=fps, fmt=vc.PixelFormat.BGR, backend="obs"
            )
            self.format = (w, h, fps)
        self.camera.send(np.ascontiguousarray(f))


class Studio(threading.Thread):
    """Own capture objects in one worker. Never publish frames from a previous input."""

    def __init__(self):
        super().__init__(daemon=True)
        self.lock = threading.Lock()
        self.stopped = threading.Event()
        self.settings = Settings()
        self.source = Source()
        self.generation = 0
        self.frame = None
        self.output = Output()
        self.broadcast = False
        self.state = "loading"
        self.output_error = False
        self.live = False

    def select(self, source):
        with self.lock:
            self.generation += 1
            self.broadcast = self.output_error = self.live = False
            self.frame = None
            self.state = "loading"
            self.source = source
            self.settings = replace(self.settings, mix=Mix())

    def configure(self, **changes):
        with self.lock:
            self.settings = replace(self.settings, **changes)

    def toggle(self, key):
        with self.lock:
            self.settings = replace(
                self.settings, mix=self.settings.mix.toggle(key, time.monotonic())
            )

    def cast(self):
        with self.lock:
            self.output_error = False
            self.broadcast = not self.broadcast

    def poll(self):
        with self.lock:
            packet, self.frame = self.frame, None
            return packet, self.state, self.live, self.output_error

    def stop(self):
        self.stopped.set()
        with self.lock:
            self.broadcast = False
            self.generation += 1

    def deliver(self, gen, frame, fps, status, stats):
        with self.lock:
            if gen != self.generation or self.stopped.is_set():
                return
            if self.broadcast:
                try:
                    self.output.send(frame, fps)
                except ERRORS as err:
                    print(err)
                    self.broadcast = False
                    self.output_error = True
            if not self.broadcast:
                self.output.close()
            self.live = self.broadcast
            self.frame = (frame, stats)
            self.state = status

    def run(self):
        while not self.stopped.is_set():
            with self.lock:
                source, gen = self.source, self.generation
            cap = None
            try:
                cap = source.open()
                self.process(cap, gen, source.device is None)
            except ERRORS as err:
                print(err)
                with self.lock:
                    if gen == self.generation:
                        self.state = "error"
                        self.frame = None
                        self.broadcast = self.live = False
            finally:
                self.output.close()
                if cap is not None:
                    cap.release()
            # On error wait for an explicit input selection instead of opening
            # whatever camera Windows might assign to the disconnected index.
            while self.generation == gen and not self.stopped.wait(0.08):
                pass

    def process(self, cap, gen, demo):
        fps = rate(cap)
        fx = Effects()
        tracker = Tracker()
        last = time.monotonic()
        frames = measured = 0
        received = 0
        last_total = last_bytes = 0
        diagnostic = os.getenv("LENS_FPS_LOG")
        previous = None
        while not self.stopped.is_set() and gen == self.generation:
            ok, f = cap.read()
            if not ok:
                raise RuntimeError("Cannot read video source")
            if f is None and isinstance(cap, Phone):
                if time.monotonic() - cap.last > 1.25:
                    with self.lock:
                        if self.generation != gen:
                            break
                        # Keep the last preview during short network gaps.
                        gap = time.monotonic() - cap.last
                        paused = cap.sender is not None and gap < 5
                        if self.state not in ("waiting", "stalled"):
                            self.output.close()
                            self.broadcast = self.live = False
                            self.frame = None
                            fx.buffer.clear()
                            last = 0
                        self.state = "stalled" if paused else "waiting"
                continue
            cfg = self.settings
            h, w = f.shape[:2]
            key = (w, h, cfg.mirror, cfg.look)
            if previous != key:
                fx.buffer.clear()
                tracker.prev = None
                previous = key
            pts = cap.points.copy() if demo else None
            if cfg.mirror:
                f = cv.flip(f, 1)
                if demo:
                    pts[:, 0] = w - 1 - pts[:, 0]
                    pts = pts[[1, 0, 2, 4, 3]]
            tracking = (
                not isinstance(cap, Phone)
                or cfg.mix.at(time.monotonic()).starts[0] is not None
            )
            if not demo and tracking:
                pts = tracker.detect(f)
            now = time.monotonic()
            mix = cfg.mix.at(now)
            frame = fx.render(
                colorize(f, cfg.look),
                pts,
                now,
                mix.starts,
                cfg.angle,
                cfg.color,
                style=cfg.style,
                strength=cfg.strength,
                calm=cfg.calm,
                prism=mix.prism,
            )
            frame = resize(frame, cfg.height)
            if isinstance(cap, Phone) and (
                last == 0 or last_total == 0 and frames == 0
            ):
                last = now
                last_total = cap.total - 1
                last_bytes = cap.octets
                frames = 0
            frames += 1
            if now - last >= 1:
                measured = round(frames / (now - last))
                if isinstance(cap, Phone):
                    received = round((cap.total - last_total) / (now - last))
                    kbps = round((cap.octets - last_bytes) * 0.008 / (now - last))
                    last_total, last_bytes = cap.total, cap.octets
                    if diagnostic:
                        try:
                            with open(diagnostic, "a", encoding="ascii") as log:
                                log.write(
                                    f"{time.time():.1f} {cap.codec} {w}x{h} received={received} processed={measured} kbps={kbps}\n"
                                )
                        except OSError:
                            diagnostic = None
                frames, last = 0, now
            stats = f"{w}×{h}  →  {frame.shape[1]}×{frame.shape[0]}    /    {measured or '…'} FPS"
            if isinstance(cap, Phone):
                stats = f"{cap.codec}  {w}×{h}   IN {received} / OUT {measured} FPS"
            self.deliver(
                gen,
                frame,
                fps,
                "phone"
                if not tracking
                else "demo"
                if demo
                else "face"
                if pts is not None
                else "search",
                stats,
            )
