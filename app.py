"""Laser Eyes desktop preview and optional OBS output for Windows."""

import math
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from queue import Empty, SimpleQueue
from tkinter import ttk
from types import SimpleNamespace

import cv2 as cv
import numpy as np
from cv2_enumerate_cameras import enumerate_cameras
from PIL import Image, ImageTk

from demo import Demo
from effects import Effects
from quality import grade, scale

base = Path(__file__).resolve().parent
cv.setNumThreads(3)


def detect(frame, detector, dims, prev):
    """Return smoothed eye, nose and mouth landmarks for the largest face."""
    h, w = frame.shape[:2]
    faces = detector.detect(cv.resize(frame, dims))[1]
    if faces is None:
        return None
    face = max(faces, key=lambda v: v[2] * v[3])
    pts = face[4:14].reshape(5, 2) * np.array([w / dims[0], h / dims[1]])
    if prev is not None and np.linalg.norm(pts - prev) < w * 0.028:
        pts = 0.55 * pts + 0.45 * prev
    return pts


class App:
    def __init__(self, r):
        self.r = r
        r.title("Laser Eyes HD   /   iVCam")
        r.geometry("1024x780")
        r.minsize(890, 480)
        bg = "#11121a"
        r.configure(bg=bg)
        self.starts = (None,) * 4
        self.scene = None
        self.fx = Effects()
        self.mirror = True
        self.angle = None
        self.color = (255, 109, 203)
        self.broadcast = False
        self.output = None
        self.failed = False
        self.frames = SimpleQueue()
        self.source = None
        self.running = True
        self.full = False
        self.top = tk.Frame(r, bg=bg)
        self.bottom = tk.Frame(r, bg=bg)
        self.top.pack(fill="x", padx=18, pady=14)
        self.bottom.pack(side="bottom", fill="x", padx=18, pady=15)
        self.view = tk.Label(r, bg="#08090e", bd=0)
        self.view.pack(fill="both", expand=True)

        def label(parent, text, sz=10):
            return tk.Label(
                parent, text=text, font=("Segoe UI", sz, "bold"), fg="#ededfa", bg=bg
            )

        def btn(parent, text, action):
            return tk.Button(
                parent,
                text=text,
                command=action,
                bg="#292b3b",
                fg="white",
                activebackground="#424663",
                activeforeground="white",
                relief="flat",
                bd=0,
                padx=12,
                pady=9,
                font=("Segoe UI", 10, "bold"),
                cursor="hand2",
                takefocus=False,
            )

        label(self.top, "LASER  EYES", 15).pack(side="left")
        btn(self.top, "На весь экран  F11", self.screen).pack(side="right")
        btn(self.top, "Зеркало", self.flip).pack(side="right", padx=8)
        self.cam = ttk.Combobox(self.top, state="readonly", width=22)
        self.cam.pack(side="right", ipady=4)
        self.cam.bind("<<ComboboxSelected>>", self.choose)
        btn(self.top, "↻", self.refresh).pack(side="right", padx=5)
        self.controls = tk.Frame(self.bottom, bg=bg)
        self.controls.pack(side="top", fill="x", pady=(0, 10))
        self.buttons = []
        for i, name in enumerate(
            [
                "1   Лазеры",
                "2   Гроза",
                "3   Взрыв",
                "4   Замедление",
                "5   Как в ролике",
                "0   Сброс",
            ]
        ):
            b = btn(self.controls, name, lambda j=i: self.switch(j))
            b.pack(side="left", expand=True, fill="x", padx=3)
            self.buttons.append(b)
            r.bind(str((i + 1) % 6), lambda e, j=i: self.switch(j))
        self.cast = btn(self.top, "Discord · Включить", self.toggle_cast)
        self.cast.pack(side="left", padx=10)
        self.quality = 1080
        self.fps = 24
        row = tk.Frame(self.bottom, bg=bg)
        row.pack(side="top", fill="x", pady=(0, 8))
        label(row, "Качество").pack(side="left", padx=8)
        self.mode = ttk.Combobox(
            row,
            state="readonly",
            width=23,
            values=["Оригинал", "Edit · 1080p", "Edit · 2160p"],
        )
        self.mode.current(1)
        self.mode.pack(side="left")
        self.mode.bind("<<ComboboxSelected>>", self.set_quality)
        self.info = label(row, "")
        self.info.pack(side="left", padx=12)
        btn(row, "Помощь  F1", self.help).pack(side="right")
        r.bind("<F1>", self.help)
        self.tick()
        self.status = label(self.bottom, "Подключение…")
        self.status.pack(side="left", padx=12)
        label(self.bottom, "Пробел  ·  Лазеры").pack(side="left", padx=10)
        for hexcode, c in [
            ("#ffe5ff", (255, 109, 203)),
            ("#bb60ff", (255, 40, 164)),
            ("#21dafa", (255, 207, 0)),
            ("#ff284e", (35, 35, 255)),
        ]:
            sw = btn(self.bottom, " ", lambda c=c: setattr(self, "color", c))
            sw.configure(bg=hexcode, padx=10, pady=4)
            sw.pack(side="right", padx=3)
        self.aim = ttk.Combobox(
            self.bottom,
            state="readonly",
            values=["По лицу", "Влево", "Вниз", "Вправо", "Вверх"],
            width=10,
        )
        self.aim.current(0)
        self.aim.pack(side="right", padx=8, ipady=4)
        self.aim.bind("<<ComboboxSelected>>", self.direction)
        r.bind("<space>", self.toggle)
        r.bind("<F11>", self.screen)
        r.bind("<Escape>", lambda e: self.screen() if self.full else None)
        self.view.bind("<Double-Button-1>", self.screen)
        r.protocol("WM_DELETE_WINDOW", self.close)
        self.demo_only = "--demo" in sys.argv
        if self.demo_only:
            self.devices = [SimpleNamespace(index=-1, name="Демо · без камеры")]
            self.cam["values"] = [self.devices[0].name]
            self.cam.current(0)
            self.choose()
        else:
            self.refresh()
        threading.Thread(target=self.worker, daemon=True).start()
        self.show()

    def help(self, event=None):
        from tkinter.messagebox import showinfo

        showinfo(
            "Laser Eyes · Подсказки",
            "1 или пробел — лазеры. 2 — гроза. 3 — вспышка.\n4 — замедление. 5 — сценка на 17 секунд. 0 — сброс.\n\n"
            "Для Discord нажмите «Включить», затем выберите OBS Virtual Camera в настройках видео Discord. "
            "Если камера занята, остановите вывод в OBS Studio. После смены источника включите передачу снова.\n\n"
            "Слева от стрелки указано разрешение камеры, справа — выход после увеличения. "
            "Если картинка тормозит, выберите «Оригинал».",
            parent=self.r,
        )

    def close(self):
        self.broadcast = False
        self.running = False
        self.r.destroy()

    def screen(self, e=None):
        self.full = not self.full
        self.r.attributes("-fullscreen", self.full)
        if self.full:
            self.top.pack_forget()
            self.bottom.pack_forget()
        else:
            self.top.pack(before=self.view, fill="x", padx=18, pady=14)
            self.bottom.pack(
                before=self.view, side="bottom", fill="x", padx=18, pady=15
            )

    def flip(self):
        self.mirror = not self.mirror

    def direction(self, e):
        self.angle = [None, 2.7, math.pi / 2, 0.44, -math.pi / 2][self.aim.current()]
        self.r.focus_set()

    def refresh(self):
        if self.demo_only:
            return
        self.broadcast = False
        self.devices = [
            d
            for d in enumerate_cameras(cv.CAP_DSHOW)
            if "obs virtual" not in d.name.lower()
        ]
        self.devices.append(SimpleNamespace(index=-1, name="Демо · без камеры"))
        self.cam["values"] = [d.name for d in self.devices]
        preferred = next(
            (i for i, d in enumerate(self.devices) if "ivcam" in d.name.lower()), 0
        )
        self.cam.current(preferred)
        self.choose()

    def choose(self, e=None):
        self.broadcast = False
        self.source = self.devices[self.cam.current()].index
        self.r.focus_set()

    def toggle(self, e=None):
        self.switch(0)
        return "break"

    def switch(self, i):
        now = time.monotonic()
        old = self.scene
        self.scene = None
        if i >= 4:
            self.starts = (None,) * 4
            if i == 4 and old is None:
                self.scene = now
                self.color = (255, 109, 203)
                self.aim.current(0)
                self.direction(None)
        else:
            times = list(self.starts)
            times[i] = now if times[i] is None or i == 2 else None
            self.starts = tuple(times)
        self.update_modes()

    def update_modes(self):
        now = time.monotonic()
        s = self.scene
        if s is not None:
            t = now - s
            if t >= 17:
                self.scene = None
                self.starts = (None,) * 4
            else:
                self.starts = (
                    s,
                    s + 3 if 3 <= t < 7 else s + 14 if t >= 14 else None,
                    s + 7 if 7 <= t < 9.5 else None,
                    s + 8 if 8 <= t < 11 else None,
                )
        else:
            self.starts = tuple(
                x if x is None or now - x < limit else None
                for x, limit in zip(self.starts, [math.inf, math.inf, 2.5, 3])
            )
        for i, b in enumerate(self.buttons):
            active = (
                i < 4
                and self.starts[i] is not None
                or i == 4
                and self.scene is not None
            )
            b.configure(bg="#7744d9" if active else "#292b3b")

    def set_quality(self, event):
        self.quality = (0, 1080, 2160)[self.mode.current()]
        self.r.focus_set()

    def toggle_cast(self):
        self.failed = False
        self.broadcast = not self.broadcast

    def disconnect(self):
        if self.output is not None:
            self.output.close()
            self.output = None

    def publish(self, f):
        if not self.broadcast:
            self.disconnect()
            return
        try:
            if (
                self.output is not None
                and (self.output.height, self.output.width) != f.shape[:2]
            ):
                self.disconnect()
            if self.output is None:
                import pyvirtualcam as vc

                h, w = f.shape[:2]
                self.output = vc.Camera(
                    width=w,
                    height=h,
                    fps=self.fps,
                    fmt=vc.PixelFormat.BGR,
                    backend="obs",
                )
            self.output.send(np.ascontiguousarray(f))
        except (
            RuntimeError,
            ValueError,
            OSError,
            ImportError,
            TypeError,
            cv.error,
        ) as err:
            print(err)
            self.failed = True
            self.broadcast = False
            self.disconnect()

    def tick(self):
        live = self.output is not None
        self.cast.configure(
            text="Ошибка OBS · Повтор"
            if self.failed
            else "Discord · Выключить"
            if live
            else "Discord · Ждём кадр"
            if self.broadcast
            else "Discord · Включить",
            bg="#14684f" if live else "#a72845" if self.failed else "#5356cd",
        )
        self.update_modes()
        self.r.after(60, self.tick)

    def worker(self):
        while self.running:
            src = self.source
            if src is None:
                time.sleep(0.2)
                continue
            cap = Demo() if src == -1 else cv.VideoCapture(src, cv.CAP_DSHOW)
            try:
                self.fps = round(cap.get(cv.CAP_PROP_FPS)) or 24
                last = time.monotonic()
                count = 0
                measured = 0
                prev = None
                shape = None
                detector = None
                while self.running and self.source == src:
                    ok, f = cap.read()
                    if not ok:
                        self.offer((None, "Нет видео · проверьте камеру"))
                        break
                    if self.source != src or not self.running:
                        break
                    if self.mirror and src != -1:
                        f = cv.flip(f, 1)
                    h, w = f.shape[:2]
                    if src != -1 and (detector is None or shape != (h, w)):
                        shape = (h, w)
                        prev = None
                        self.fx.buffer.clear()
                        dims = tuple(
                            max(32, round(x * 14 / max(w, h)) * 32) for x in (w, h)
                        )
                        detector = cv.FaceDetectorYN.create(
                            str(base / "face.onnx"), "", dims, 0.65
                        )
                    prev = cap.points if src == -1 else detect(f, detector, dims, prev)
                    msg = "●  Глаза найдены" if prev is not None else "Лицо не видно"
                    if src == -1:
                        msg = "Демо · без камеры"
                    quality = self.quality
                    if quality:
                        f = grade(f)
                    f = self.fx.render(
                        f, prev, time.monotonic(), self.starts, self.angle, self.color
                    )
                    f = scale(f, quality)
                    self.publish(f)
                    count += 1
                    now = time.monotonic()
                    if now - last >= 1:
                        measured = round(count / (now - last))
                        count = 0
                        last = now
                    msg = (
                        msg,
                        f"{w}×{h}  →  {f.shape[1]}×{f.shape[0]}    ·    {measured} кадр/с",
                    )
                    self.offer((f, msg))
            except (
                RuntimeError,
                ValueError,
                OSError,
                ImportError,
                TypeError,
                cv.error,
            ) as err:
                self.offer((None, "Ошибка обработки · см. консоль"))
                print(err)
            finally:
                self.broadcast = False
                self.fx.buffer.clear()
                cap.release()
                self.disconnect()
            time.sleep(0.65)

    def offer(self, packet):
        # Drop stale frames when Tk is slower than capture.
        try:
            self.frames.get_nowait()
        except Empty:
            pass
        self.frames.put(packet)

    def show(self):
        try:
            packet = self.frames.get_nowait()
        except Empty:
            packet = None
        if packet:
            f, msg = packet
            if isinstance(msg, tuple):
                msg, info = msg
                self.info.configure(text=info)
            self.status.configure(text=msg)
            if f is not None:
                h, w = f.shape[:2]
                ratio = min(self.view.winfo_width() / w, self.view.winfo_height() / h)
                img = cv.resize(f, (max(1, int(w * ratio)), max(1, int(h * ratio))))
                self.photo = ImageTk.PhotoImage(
                    Image.fromarray(cv.cvtColor(img, cv.COLOR_BGR2RGB))
                )
                self.view.configure(image=self.photo)
            else:
                self.view.configure(image="")
                self.info.configure(text="")
        self.r.after(15, self.show)


def main():
    if not (base / "face.onnx").is_file():
        raise SystemExit("Missing face.onnx. Extract the entire project folder.")
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
