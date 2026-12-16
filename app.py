"""Laser Eyes — a local webcam effects studio."""

import itertools
import math
import sys
import time
from pathlib import Path

import numpy as np
import qrcode
from PySide6.QtCore import QLocale, QSettings, QSize, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QIcon,
    QImage,
    QKeySequence,
    QPainter,
    QPen,
    QPixmap,
    QShortcut,
)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from phone import APK, PAIRING_TTL, Phone, addresses
from sources import Source, cameras
from studio import Studio

ROOT = Path(__file__).parent
ACCENT = "#ad96ff"
THEME = """
QWidget {background:#0d0e14; color:#f1f1f8; font: 14px 'Segoe UI';}
QLabel {background:transparent;}
QLabel[role="brand"] {font: 800 20px 'Segoe UI'; letter-spacing:2px;}
QLabel[role="caption"] {color:#a1a4b9; font:600 11px 'Segoe UI'; letter-spacing:1.5px;}
QLabel[role="title"] {font:700 17px 'Segoe UI';}
QLabel[role="small"] {color:#a6a8bb; font:12px 'Segoe UI';}
QLabel[role="stat"] {color:#b4b8ce; font:12px 'Consolas';}
QFrame#card {background:#171821;border-radius:16px;}
QFrame#rule {background:#2b2c39;}
QPushButton, QComboBox {background:#20222e;border:1px solid #303340;border-radius:9px; padding:7px 12px; min-height:20px; font-weight:600;}
QPushButton:hover, QComboBox:hover {background:#303243;border-color:#595c71;}
QPushButton:focus, QComboBox:focus {border-color:#b8a4ff;}
QPushButton:checked {background:#362c59;border-color:#ab91ff;color:#e4d9ff;}
QPushButton#primary {background:#b49aff; color:#170d30;border:none;padding:10px 18px;font-weight:700;}
QPushButton#primary:hover {background:#cabaff;}
QPushButton#primary:checked {background:#66e8be;color:#062e24;}
QPushButton:disabled,QComboBox:disabled {color:#77788b;}
QPushButton#tile {padding:10px 3px; text-align:center; font:600 13px 'Segoe UI';border-radius:11px;}
QComboBox {padding-right:30px;}
QComboBox::drop-down {width:23px;border:none;}
QComboBox QAbstractItemView {background:#252635;selection-background-color:#503e83;outline:0px;padding:4px;}
QScrollArea {border:0;background:#171821;}
QScrollBar:vertical {width:7px;background:#171821;}
QScrollBar::handle:vertical {background:#4b4c60;border-radius:3px;min-height:26px;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0;}
QCheckBox {spacing:8px; background:transparent;font:13px 'Segoe UI';}
QCheckBox::indicator {width:17px;height:17px;border-radius:6px;border:1px solid #56576b;background:#242533;}
QCheckBox::indicator:checked {background:#b49aff;border:3px solid #433967;width:13px;height:13px;}
QSlider {background:transparent;}
QSlider::groove:horizontal {height:5px;border-radius:2px;background:#393b4e;}
QSlider::sub-page:horizontal {background:#a78af6;border-radius:2px;}
QSlider::handle:horizontal {width:15px;margin:-5px 0;border-radius:7px;background:#e6dfff;}
QToolTip {color:white;background:#2c2d40;border:1px solid #55576d;padding:5px;}
"""


def symbol(name):
    """Small vector glyphs for the mixer and window icon."""
    img = QPixmap(72, 72)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(3, 3)
    colors = [
        "#bea5ff",
        "#76cbff",
        "#ff9974",
        "#63e3ca",
        "#ffc7ec",
        "#f2d579",
        "#b69aff",
    ]
    p.setPen(QPen(QColor(colors[name]), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))

    def path(*points):
        for a, b in itertools.pairwise(points):
            p.drawLine(*a, *b)

    if name == 0:
        path((2, 6), (10, 9), (7, 12), (2, 9))
        path((22, 6), (14, 9), (17, 12), (22, 9))
        path((7, 13), (4, 21))
        path((17, 13), (14, 21))
    elif name == 1:
        path((14, 2), (4, 14), (11, 14), (9, 22), (20, 9), (13, 9), (14, 2))
    elif name == 2:
        for i in range(8):
            a = i * math.pi / 4
            path(
                *[
                    (round(12 + math.cos(a) * r), round(12 + math.sin(a) * r))
                    for r in (4, 10 if i % 2 == 0 else 8)
                ]
            )
    elif name == 3:
        p.drawEllipse(3, 3, 18, 18)
        path((12, 7), (12, 12), (16, 14))
    elif name == 4:
        p.drawEllipse(2, 6, 12, 12)
        p.setPen(QPen(QColor("#77deff"), 1.8))
        p.drawEllipse(10, 6, 12, 12)
    elif name == 5:
        path(
            (3, 8),
            (10, 10),
            (12, 19),
            (14, 10),
            (21, 8),
            (14, 6),
            (12, 1),
            (10, 6),
            (3, 8),
        )
        path((19, 15), (19, 21))
        path((16, 18), (22, 18))
    else:
        p.setPen(Qt.NoPen)
        for i, c in enumerate(("#cabaff", "#9c76ff", "#6ae5d1")):
            p.setBrush(QColor(c))
            p.drawRoundedRect(2 + i * 7, 3 + 3 * i, 5, 16 - i * 2, 2, 2)
    p.end()
    return QIcon(img)


def box(parent, vertical=False, spacing=10, pad=0):
    layout = (QVBoxLayout if vertical else QHBoxLayout)(parent)
    layout.setContentsMargins(pad, pad, pad, pad)
    layout.setSpacing(spacing)
    return layout


def row(layout, spacing=8):
    line = box(None, spacing=spacing)
    layout.addLayout(line)
    return line


def label(layout, text, role="small"):
    item = QLabel(text)
    item.setProperty("role", role)
    layout.addWidget(item)
    return item


def button(layout, text, slot, tip="", toggle=False):
    item = QPushButton(text)
    item.setCursor(Qt.PointingHandCursor)
    item.setCheckable(toggle)
    item.setToolTip(tip)
    item.clicked.connect(slot)
    layout.addWidget(item)
    return item


class DropDown(QComboBox):
    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor("#bab9cf"), 1.6, Qt.SolidLine, Qt.RoundCap))
        x, y = self.width() - 18, self.height() // 2
        p.drawLine(x - 4, y - 2, x, y + 2)
        p.drawLine(x, y + 2, x + 4, y - 2)
        p.end()


def combo(layout, values, slot):
    item = DropDown()
    item.addItems(values)
    item.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    item.currentIndexChanged.connect(slot)
    layout.addWidget(item)
    return item


class Preview(QLabel):
    def __init__(self):
        super().__init__()
        self.setAlignment(Qt.AlignCenter)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.setObjectName("preview")
        self.setStyleSheet(
            "QLabel#preview {background:#06070b;border-radius:12px;color:#c3badf;}"
        )
        self.setWordWrap(True)

    def put(self, f):
        # H.264 decoders can pad each row. Qt requires a contiguous memoryview.
        f = np.ascontiguousarray(f)
        h, w = f.shape[:2]
        image = QImage(f.data, w, h, f.strides[0], QImage.Format_BGR888)
        self.setPixmap(
            QPixmap.fromImage(
                image.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )
        )


class PairCode(QLabel):
    """Render whole black and white modules at the display pixel density."""

    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.setAlignment(Qt.AlignCenter)
        self.url = None
        self.rendered = None

    def display(self, url):
        import cv2 as cv

        if url != self.url:
            self.url = url
            self.rendered = None
            detector = cv.QRCodeDetector()
            for mask in (None, *range(8)):
                code = qrcode.QRCode(border=4, mask_pattern=mask)
                code.add_data(url, optimize=0)
                self.modules = np.where(code.get_matrix(), 0, 255).astype(np.uint8)
                sample = cv.resize(
                    self.modules, None, fx=6, fy=6, interpolation=cv.INTER_NEAREST
                )
                if detector.detectAndDecode(sample)[0] == url:
                    break
        n = len(self.modules)
        ratio = self.devicePixelRatioF()
        step = max(1, int(min(self.width(), self.height(), 620) * ratio / n))
        if self.rendered == (step, ratio):
            return
        self.rendered = (step, ratio)
        size = step * n
        bitmap = cv.resize(self.modules, (size, size), interpolation=cv.INTER_NEAREST)
        img = QImage(bitmap.data, size, size, size, QImage.Format_Grayscale8)
        pixmap = QPixmap.fromImage(img)
        pixmap.setDevicePixelRatio(ratio)
        self.setPixmap(pixmap)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.url:
            self.display(self.url)


class Window(QWidget):
    def __init__(self, demo=False, language=None):
        super().__init__()
        self.phone = None
        self.demo = demo
        self.prefs = QSettings("LaserEyes", "Studio")
        self.language = language or self.prefs.value(
            "language", QLocale.system().name()[:2]
        )
        self.engine = Studio()
        self.restore_preferences()
        self.setWindowTitle("Laser Eyes")
        self.setWindowIcon(symbol(6))
        self.setMinimumSize(820, 550)
        area = self.screen().availableGeometry()
        self.resize(min(1180, area.width() - 32), min(754, area.height() - 56))
        self.setStyleSheet(THEME)
        self.root = box(self, True, 0)
        self.full = False
        self.shortcuts = []
        self.sources = [Source()]
        self.build()
        if not demo:
            self.refresh()
        for key in range(7):
            self.shortcut(str(key), lambda k=key: self.engine.toggle(k))
        self.shortcut("Space", lambda: self.engine.toggle(1))
        self.shortcut("F1", self.help)
        self.shortcut("F11", self.fullscreen)
        self.shortcut("Esc", lambda: self.fullscreen() if self.full else None)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.paint_frame)
        self.timer.start(16)
        self.engine.start()
        if not demo and "--phone" in sys.argv:
            QTimer.singleShot(100, self.connect_phone)

    def restore_preferences(self):
        for field, count in (("look", 4), ("style", 3)):
            value = self.prefs.value(field, 0, type=int)
            self.engine.configure(**{field: value if 0 <= value < count else 0})
        for field in ("calm", "mirror"):
            self.engine.configure(**{field: self.prefs.value(field, False, type=bool)})
        color = QColor(self.prefs.value("color", "#b568ff"))
        if color.isValid():
            self.engine.configure(color=color.getRgb()[:3][::-1])
        strength = self.prefs.value("strength", 85, type=int)
        self.engine.configure(strength=max(0, min(100, strength)) / 100)

    def shortcut(self, key, fn):
        sc = QShortcut(QKeySequence(key), self)
        sc.setAutoRepeat(False)
        sc.activated.connect(fn)
        self.shortcuts.append(sc)

    def tr2(self, ru, en):
        return ru if self.language == "ru" else en

    def build(self):
        t = self.tr2
        cfg = self.engine.settings
        self.body = QWidget()
        self.root.addWidget(self.body)
        shell = box(self.body, True, 16, 20)
        head = row(shell, 10)
        label(head, "").setPixmap(symbol(6).pixmap(28, 28))
        label(head, "LASER EYES", "brand")
        head.addStretch()
        self.indicator = label(head, "", "caption")
        button(head, t("EN", "RU"), self.locale_swap, t("English", "Русский"))
        button(head, "?  F1", self.help, t("Подсказки", "Help"))
        self.cast = button(
            head,
            "",
            self.engine.cast,
            t("Вывод через OBS Virtual Camera", "Send to OBS Virtual Camera"),
            True,
        )
        self.cast.setObjectName("primary")
        self.cast.setMinimumWidth(188)
        content = row(shell, 16)
        main = box(None, True, 12)
        self.main_layout = main
        content.addLayout(main, 1)
        self.sourcebar = row(main)
        self.inputs = combo(self.sourcebar, [], self.select)
        self.inputs.setDisabled(self.demo)
        self.sourcebar.setStretch(0, 1)
        self.populate()
        if not self.demo:
            button(
                self.sourcebar,
                "↻",
                self.refresh,
                t(
                    "Обновить список и вернуться в демо",
                    "Refresh inputs and return to demo",
                ),
            )
            button(self.sourcebar, "Android", self.connect_phone)
            button(self.sourcebar, t("Файл…", "File…"), self.file)
        button(
            self.sourcebar, "⛶  F11", self.fullscreen, t("На весь экран", "Full screen")
        )
        self.view = Preview()
        self.view.mouseDoubleClickEvent = lambda e: self.fullscreen()
        main.addWidget(self.view, 1)
        self.pair_panel = QFrame()
        self.pair_panel.setObjectName("card")
        box(self.view, pad=0).addWidget(self.pair_panel)
        pairing = box(self.pair_panel, spacing=12, pad=12)
        self.qr = PairCode()
        pairing.addStretch(1)
        pairing.addWidget(self.qr, 12)
        instructions = box(None, True, 6)
        pairing.addLayout(instructions)
        pairing.addStretch(1)
        instructions.addStretch()
        label(instructions, "Lens Link  2.1", "title")
        label(
            instructions,
            t(
                "1. Выбери ту же сеть Wi-Fi.\n2. Сканируй QR камерой.\n3. Открой ссылку на телефоне.",
                "1. Join the PC’s Wi-Fi network.\n2. Scan with the phone camera.\n3. Open the link on your phone.",
            ),
        )
        self.pair_info = label(instructions, "", "stat")
        self.renew = button(
            instructions,
            t("Обновить QR", "Refresh QR"),
            self.renew_pair,
            t("Старый код перестанет работать", "Invalidate the previous code"),
        )
        self.renew.setObjectName("primary")
        button(instructions, t("Другие приложения", "Other apps"), self.phone_apps)
        self.qr.setMinimumWidth(159)
        instructions.addStretch()
        self.pair_panel.hide()
        info = row(main)
        self.status = label(info, "")
        info.addStretch()
        self.stats = label(info, "", "stat")
        self.deck = box(None, True, 8)
        main.addLayout(self.deck)
        line = row(self.deck)
        label(line, t("ЭФФЕКТЫ", "EFFECTS"), "caption")
        self.countdown = label(line, "")
        line.addStretch()
        button(
            line, t("Сброс   0", "Reset   0"), lambda: self.engine.toggle(0)
        ).setFixedHeight(34)
        tiles = row(self.deck, 6)
        self.buttons = {}
        names = [
            t("Лазер", "Laser"),
            t("Гроза", "Storm"),
            t("Огонь", "Burst"),
            t("Слоу-мо", "Slow"),
            t("Призма", "Prism"),
            t("Шоу", "Show"),
        ]
        for i, (key, name) in enumerate(zip((1, 2, 3, 4, 6, 5), names)):
            b = button(
                tiles,
                f"{key}  {name}",
                lambda checked=False, k=key: self.engine.toggle(k),
                toggle=True,
            )
            b.setObjectName("tile")
            b.setIcon(symbol(i))
            b.setIconSize(QSize(22, 22))
            b.setMinimumWidth(0)
            b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            b.setFixedHeight(60)
            self.buttons[key] = b
        scroll = QScrollArea()
        scroll.setFixedWidth(288)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content.addWidget(scroll)
        panel = QFrame()
        panel.setObjectName("card")
        scroll.setWidget(panel)
        side = box(panel, True, 10, 18)
        label(side, t("Настройка лучей", "Beam controls"), "title")
        self.stylebox = combo(
            side,
            t(["Классика", "Спираль", "Сияние глаз"], ["Classic", "Helix", "Eye glow"]),
            lambda i: self.engine.configure(style=i),
        )
        self.stylebox.setCurrentIndex(cfg.style)
        self.angles = [None, math.pi, 0.5 * math.pi, 0, -0.5 * math.pi]
        aim = combo(
            side,
            t(
                ["По лицу", "Влево", "Вниз", "Вправо", "Вверх"],
                ["Follow face", "Left", "Down", "Right", "Up"],
            ),
            lambda i: self.engine.configure(angle=self.angles[i]),
        )
        aim.setCurrentIndex(self.angles.index(cfg.angle))
        self.palette = {}
        paints = row(side, 6)
        for color in ("#b568ff", "#38d8ff", "#45edac", "#ffbd54", "#ff4567", "#ff86c4"):
            b = button(paints, "", lambda checked=False, c=color: self.color(c), color)
            self.palette[color] = b
            b.setFixedSize(28, 28)
        button(
            paints, "+", self.custom, t("Другой цвет", "Custom color")
        ).setFixedWidth(36)
        self.color(QColor(*cfg.color[::-1]).name())
        self.rule(side)
        strength = row(side)
        label(strength, t("Сила эффектов", "Effect intensity"))
        strength.addStretch()
        self.percent = label(strength, "", "stat")
        slider = QSlider(Qt.Horizontal)
        slider.setRange(0, 100)
        slider.valueChanged.connect(self.intensity)
        slider.setValue(round(cfg.strength * 100))
        self.intensity(slider.value())
        side.addWidget(slider)
        self.check(side, t("Приглушить вспышки", "Reduce flashes"), "calm")
        self.rule(side)
        label(side, t("Изображение", "Picture"), "title")
        look = combo(
            side,
            t(
                ["Естественные цвета", "Контраст", "Чёрно-белый", "Холодный тон"],
                ["Natural", "Punch", "Monochrome", "Cool"],
            ),
            lambda i: self.engine.configure(look=i),
        )
        look.setCurrentIndex(cfg.look)
        self.check(side, t("Зеркало", "Mirror"), "mirror")
        label(side, t("РАЗМЕР ВЫХОДА", "OUTPUT SIZE"), "caption")
        heights = (0, 720, 1080, 2160)
        size = combo(
            side,
            [t("Как у источника", "Source size"), "720p", "1080p", "2160p"],
            lambda i: self.engine.configure(height=heights[i]),
        )
        size.setCurrentIndex(heights.index(cfg.height))
        label(
            side, t("Пропорции кадра сохраняются.", "Aspect ratio is preserved.")
        ).setWordWrap(True)
        side.addStretch()
        self.fit_tiles()
        self.last = None
        self.paint_frame()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "buttons"):
            self.fit_tiles()

    def fit_tiles(self):
        for i, k in enumerate((1, 2, 3, 4, 6, 5)):
            self.buttons[k].setIcon(QIcon() if self.width() < 1010 else symbol(i))

    def rule(self, layout):
        line = QFrame()
        line.setObjectName("rule")
        line.setFixedHeight(1)
        layout.addWidget(line)

    def check(self, layout, text, field):
        check = QCheckBox(text)
        check.setChecked(getattr(self.engine.settings, field))
        check.toggled.connect(lambda v: self.engine.configure(**{field: v}))
        layout.addWidget(check)

    def color(self, value):
        self.engine.configure(color=QColor(value).getRgb()[:3][::-1])
        for c, b in self.palette.items():
            b.setStyleSheet(
                f"background:{c};border-radius:14px;padding:0;min-height:0;border:2px solid {'white' if c == value else c};"
            )

    def custom(self):
        chosen = QColorDialog.getColor(QColor(*self.engine.settings.color[::-1]), self)
        if chosen.isValid():
            self.color(chosen.name())

    def intensity(self, value):
        self.percent.setText(f"{value}%")
        self.engine.configure(strength=value / 100)

    def locale_swap(self):
        self.language = self.tr2("en", "ru")
        self.prefs.setValue("language", self.language)
        old = self.body
        self.root.removeWidget(old)
        old.hide()
        old.deleteLater()
        self.build()

    def populate(self):
        self.inputs.blockSignals(True)
        self.inputs.clear()
        for src in self.sources:
            self.inputs.addItem(
                src.name or self.tr2("Демо  ·  без камеры", "Demo  ·  no camera")
            )
        self.inputs.setCurrentIndex(self.sources.index(self.engine.source))
        self.inputs.blockSignals(False)

    def phone_apps(self, checked=False, *, notice=""):
        t = self.tr2
        dialog = QDialog(self)
        dialog.setWindowTitle(t("Камера по Wi-Fi", "Wi-Fi webcam"))
        dialog.setFixedWidth(440)
        layout = box(dialog, True, 14, 22)
        if notice:
            label(layout, notice).setWordWrap(True)
        label(layout, t("Другие приложения для телефона", "Other phone apps"), "title")
        for name, url, hint in (
            (
                "Iriun Webcam",
                "https://iriun.com/",
                t("Автоматический поиск по Wi-Fi.", "Automatic discovery over Wi-Fi."),
            ),
            (
                "DroidCam",
                "https://droidcam.app/windows/",
                t(
                    "Можно ввести IP телефона вручную.",
                    "Supports manual phone IP entry.",
                ),
            ),
        ):
            link = label(
                layout, f'<a style="color:#c4acff" href="{url}">{name} ↗</a><br>{hint}'
            )
            link.setOpenExternalLinks(True)
        label(
            layout,
            t(
                "Установи выбранное приложение на телефон и его клиент на ПК. Запусти оба в одной сети. Когда появится видео, нажми ↻ рядом со списком камер в Laser Eyes и выбери Iriun Webcam или DroidCam Video. Обновление списка завершит сеанс Lens Link.",
                "Install the phone app and its Windows client. Start both on the same network. Once video appears, click ↻ next to the camera list in Laser Eyes and select Iriun Webcam or DroidCam Video. Refreshing the list ends the Lens Link session.",
            ),
        ).setWordWrap(True)
        button(layout, t("Закрыть", "Close"), dialog.accept)
        dialog.exec()

    def connect_phone(self):
        try:
            ips = addresses()
            if not ips or not APK.exists():
                raise RuntimeError(
                    self.tr2(
                        "Проверь сеть и наличие android/LensLink.apk",
                        "Check LAN connection and android/LensLink.apk",
                    )
                )
            ip = ips[0]
            if len(ips) > 1 and ("--phone" not in sys.argv or self.phone):
                ip, ok = QInputDialog.getItem(
                    self, "Lens Link", "IP компьютера / PC address", ips, 0, False
                )
                if not ok:
                    return
            link = Phone(ip)
        except (OSError, RuntimeError) as err:
            self.phone_apps(notice=str(err))
            return
        self.close_phone()
        self.phone = link
        self.setWindowTitle("Laser Eyes · Lens Link 2.1.1")
        self.sources.append(Source("Lens Link · " + ip, link))
        self.engine.select(self.sources[-1])
        self.populate()
        self.view.clear()
        self.stats.clear()
        self.last = None

    def close_phone(self):
        if self.phone:
            self.setWindowTitle("Laser Eyes")
            self.phone.release()
            self.phone = None
            self.sources = [s for s in self.sources if not isinstance(s.device, Phone)]

    def renew_pair(self):
        if self.phone and self.engine.state == "waiting":
            self.phone.refresh_pairing(manual=True)
            self.paint_frame()

    def show_pair(self):
        self.view.clear()
        self.pair_panel.show()
        self.qr.display(self.phone.url)
        self.stats.setText(self.tr2("F11  ·  Увеличить QR", "F11  ·  Enlarge QR"))

    def refresh(self):
        self.close_phone()
        self.engine.select(Source())
        self.sources = [Source()]
        try:
            self.sources.extend(cameras())
        except (OSError, RuntimeError, ValueError) as err:
            print(err)
        self.populate()
        self.view.clear()
        self.stats.clear()

    def select(self, i):
        if i >= 0:
            src = self.sources[i]
            self.engine.select(src)
            if self.phone and src.device is not self.phone:
                self.close_phone()
                self.populate()
            self.view.clear()
            self.stats.clear()
            self.setFocus()

    def file(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            self.tr2("Открыть видео", "Open video"),
            "",
            "Video (*.mp4 *.mkv *.webm *.avi *.mov)",
        )
        if path:
            src = Source(Path(path).name, Path(path))
            if src not in self.sources:
                self.sources.append(src)
                self.populate()
            if self.engine.source == src:
                self.select(self.sources.index(src))
            else:
                self.inputs.setCurrentIndex(self.sources.index(src))

    def fullscreen(self):
        if self.full:
            self.root.removeWidget(self.view)
            self.preview_layout.insertWidget(1, self.view, 1)
            self.body.show()
            if self.was_max:
                self.showMaximized()
            else:
                self.showNormal()
        else:
            self.was_max = self.isMaximized()
            self.preview_layout = self.main_layout
            self.root.addWidget(self.view)
            self.body.hide()
            self.showFullScreen()
        self.full = not self.full

    def paint_frame(self):
        t = self.tr2
        packet, status, live, error = self.engine.poll()
        if packet is not None:
            frame, stats = packet
            self.view.put(frame)
            self.stats.setText(stats)
        mix = self.engine.settings.mix.at(time.monotonic())
        path = (
            self.phone.refresh_pairing() if self.phone and status == "waiting" else None
        )
        if path:
            left = max(
                0, math.ceil(PAIRING_TTL + self.phone.created - time.monotonic())
            )
            code = self.phone.key.hex()[:6]
            self.pair_info.setText(
                self.tr2("Код ", "Code ")
                + f"{code}   ·   {left // 60:02}:{left % 60:02}"
            )
            self.renew.setEnabled(self.phone.sender is None)
        key = (status, live, error, self.engine.broadcast, mix, path)
        if key != self.last:
            self.last = key
            self.status.setText(
                {
                    "waiting": t(
                        "Только домашняя сеть",
                        "Trusted Wi-Fi only",
                    ),
                    "stalled": t(
                        "Пауза · жду видео по Wi-Fi", "Paused · waiting for Wi-Fi video"
                    ),
                    "phone": t("Телефон подключён", "Phone connected"),
                    "demo": t("Демо · камера не используется", "Demo · camera off"),
                    "loading": t("Подключение…", "Connecting…"),
                    "face": t("Лицо в кадре", "Face tracked"),
                    "search": t("Ищу лицо…", "Looking for a face…"),
                    "error": t("Нет видео", "No video"),
                }[status]
            )
            if path:
                self.show_pair()
            else:
                self.pair_panel.hide()
            if status == "stalled":
                self.stats.clear()
            if status == "error":
                self.stats.clear()
                self.view.setText(
                    t(
                        "Нет видео. Проверь источник и выбери его снова.",
                        "No video. Check your source and select it again.",
                    )
                )
            self.cast.setEnabled(
                status not in ("loading", "error", "waiting", "stalled")
            )
            self.cast.setChecked(live)
            self.cast.setText(
                t("Остановить вывод", "Stop output")
                if self.engine.broadcast
                else t("Повторить вывод", "Retry output")
                if error
                else t("Виртуальная камера", "Virtual camera")
            )
            self.indicator.setText(
                t("ОШИБКА OBS · F1", "OBS ERROR · F1")
                if error
                else "●  OBS LIVE"
                if live
                else t("ПРОСМОТР", "PREVIEW")
            )
            self.indicator.setStyleSheet(
                "color:" + ("#fb9f91" if error else "#57e7bd" if live else "#9da1b7")
            )
            for k, start in enumerate((*mix.starts, mix.scene, mix.prism), 1):
                self.buttons[k].setChecked(start is not None)
        self.countdown.setText(
            ""
            if mix.scene is None
            else f"{math.ceil(17 + mix.scene - time.monotonic())} s"
        )

    def help(self):
        QMessageBox.information(
            self,
            "Laser Eyes",
            self.tr2(
                "Выбери камеру или файл слева вверху. 1 или пробел — лучи, 2 — гроза, 3 — огонь, 4 — замедление, 5 — шоу, 6 — призма. 0 отключает эффекты. Возможны яркие вспышки.\n\nДля видеозвонков установи OBS Studio. Нажми «Виртуальная камера» здесь и выбери OBS Virtual Camera в приложении для звонков. Если вывод занят, останови его в OBS Studio. При смене источника вывод выключается.",
                "Select a camera or file at the top left. 1 or Space toggles lasers, 2 storm, 3 burst, 4 slow motion, 5 show, 6 prism. 0 clears effects. Effects include bright flashes.\n\nFor calls, install OBS Studio. Click Virtual camera here and choose OBS Virtual Camera in the calling app. Stop any competing output in OBS Studio. Changing the input stops output.",
            ),
        )

    def closeEvent(self, event):
        cfg = self.engine.settings
        for field in ("calm", "mirror", "look", "style"):
            self.prefs.setValue(field, getattr(cfg, field))
        self.prefs.setValue("color", QColor(*cfg.color[::-1]).name())
        self.prefs.setValue("strength", round(cfg.strength * 100))
        self.timer.stop()
        self.engine.stop()
        self.close_phone()
        self.engine.join(timeout=1)
        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = Window("--demo" in sys.argv)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
