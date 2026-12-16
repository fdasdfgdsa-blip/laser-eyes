"""On-demand LAN receiver for the Android Lens Link companion."""

import ipaddress
import secrets
import socket
import socketserver
import struct
import threading
import time
from collections import deque
from pathlib import Path

import av
import cv2 as cv
import numpy as np
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

PAIRING_TTL = 15 * 60
APK = Path(__file__).parent / "android" / "LensLink.apk"


def addresses():
    ranges = [
        ipaddress.ip_network(v)
        for v in ("192.168.0.0/16", "10.0.0.0/8", "172.16.0.0/12")
    ]
    ips = socket.gethostbyname_ex(socket.gethostname())[2]
    return [ip for net in ranges for ip in ips if ipaddress.ip_address(ip) in net]


PAGE = """<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lens Link</title>
<style>body{background:#10111a;color:#eee;font:18px/1.5 system-ui;margin:9vw auto;padding:24px;max-width:460px}small{color:#70edce;letter-spacing:3px}a{display:block;color:white;text-align:center;border-radius:16px;background:#303044;text-decoration:none;padding:17px;font-weight:bold}#pair{color:#10111a;background:#b9a2ff}p{color:#c3c0d0}</style>
<small>LASER EYES / ANDROID</small><h1>Lens Link</h1>
<p>1. Установи или обнови Lens Link до 2.1. Вернись в браузер после установки.</p>
<a href="APKPATH">Скачать Lens Link 2.1 · APK</a>
<p>2. Открой приложение кнопкой ниже. Сверь код на обоих экранах, нажми «Начать» и разреши камеру.</p>
<a id="pair">Подключить к ПК</a>
<p>Держи телефон горизонтально. Для остановки нажми «Стоп». Не пересылай эту ссылку.</p>
<script>
const key=location.hash.slice(1);
if(/^[a-f0-9]{64}$/.test(key)){
document.querySelector('#pair').href='lenslink://pair?ip='+location.hostname+'&port='+location.port+'&key='+key;
}else document.querySelector('#pair').textContent='Отсканируй QR заново';
</script></html>"""


class Handler(socketserver.StreamRequestHandler):
    timeout = 10
    disable_nagle_algorithm = True

    def handle(self):
        link = self.server.link
        decoder = None
        try:
            first = self.rfile.read(4)
            if first == b"GET ":
                self.page(link)
                return
            while len(first) == 4 and not link.closed.is_set():
                size = struct.unpack(">I", first)[0]
                if not 20 < size <= 2_000_000:
                    return
                nonce = self.rfile.read(12)
                if len(nonce) != 12:
                    return
                cipher = link.cipher
                payload = cipher.decrypt(nonce, self.rfile.read(size), None)
                timestamp = None
                if not payload:
                    return
                if 16 <= payload[0] <= 19 and len(payload) > 9:
                    if decoder is None:
                        decoder = av.CodecContext.create("h264", "r")
                        decoder.thread_count = 1
                    timestamp = struct.unpack_from(">q", payload, 1)[0] / 1000000
                    decoded = decoder.decode(av.Packet(payload[9:]))
                    if not decoded:
                        self.wfile.write(b"\x01")
                        first = self.rfile.read(4)
                        continue
                    frame = decoded[-1].to_ndarray(format="bgr24")
                elif payload[0] <= 3 and payload[1:3] == b"\xff\xd8":
                    frame = cv.imdecode(
                        np.frombuffer(payload[1:], np.uint8),
                        cv.IMREAD_COLOR | cv.IMREAD_IGNORE_ORIENTATION,
                    )
                else:
                    return
                rotation = payload[0] & 3
                if frame is None or max(frame.shape[:2]) > 1920:
                    return
                if rotation:
                    frame = cv.rotate(
                        frame,
                        (
                            None,
                            cv.ROTATE_90_CLOCKWISE,
                            cv.ROTATE_180,
                            cv.ROTATE_90_COUNTERCLOCKWISE,
                        )[rotation],
                    )
                with link.lock:
                    # Manual refresh may invalidate this frame during decoding.
                    if cipher is not link.cipher:
                        return
                    if link.sender is not None and link.sender is not self:
                        return
                    seq = int.from_bytes(nonce[8:], "big")
                    if seq <= link.recent.get(nonce[:8], 0):
                        return
                    if len(link.recent) > 512:
                        return
                    link.recent[nonce[:8]] = seq
                    if link.sender is None:
                        link.buffer.clear()
                        link.origin = None
                    link.sender = self
                    link.accept(frame, timestamp, size)
                self.wfile.write(b"\x01")
                first = self.rfile.read(4)
        except (OSError, ValueError, InvalidTag, cv.error, IndexError, av.FFmpegError):
            return
        finally:
            with link.lock:
                if link.sender is self:
                    link.sender = None

    def page(self, link):
        path = self.rfile.readline(512).split(b" ")[0]
        status = "200 OK"
        current = link.refresh_pairing()
        if path == current.encode():
            body = PAGE.replace("APKPATH", current + "/LensLink.apk").encode()
            kind = "text/html; charset=utf-8"
        elif path == (current + "/LensLink.apk").encode() and APK.exists():
            body = APK.read_bytes()
            kind = "application/vnd.android.package-archive"
        else:
            status = "410 Gone"
            body = "Ссылка устарела. Снова отсканируй QR-код на экране ПК. / Scan the new QR code on your PC.".encode()
            kind = "text/plain; charset=utf-8"
        for _ in range(64):
            if self.rfile.readline(4096) in (b"\r\n", b""):
                break
        self.wfile.write(
            (
                f"HTTP/1.1 {status}\r\nContent-Type: {kind}\r\nCache-Control: no-store\r\nReferrer-Policy: no-referrer\r\nContent-Length: {len(body)}\r\nConnection: close\r\n\r\n"
            ).encode()
            + body
        )


class Server(socketserver.ThreadingTCPServer):
    daemon_threads = True

    def process_request(self, request, address):
        if not self.slots.acquire(False):
            self.shutdown_request(request)
            return
        super().process_request(request, address)

    def process_request_thread(self, *args):
        try:
            super().process_request_thread(*args)
        finally:
            self.slots.release()


class Phone:
    def __init__(self, ip):
        self.created = time.monotonic()
        self.lock = threading.Lock()
        self.event = threading.Event()
        self.closed = threading.Event()
        self.last = 0
        self.frame = self.sender = None
        self.buffer = deque(maxlen=9)
        self.delay = 0.070
        self.origin = None
        self.codec = "JPEG"
        self.total = 0
        self.octets = 0
        self.recent = {}
        self.key = secrets.token_bytes(32)
        self.cipher = AESGCM(self.key)
        self.path = "/" + secrets.token_urlsafe(18)
        self.server = Server((ip, 0), Handler)
        self.server.slots = threading.BoundedSemaphore(6)
        self.server.link = self
        threading.Thread(
            target=self.server.serve_forever, args=(0.1,), daemon=True
        ).start()

    @property
    def url(self):
        ip, port = self.server.server_address
        return f"http://{ip}:{port}{self.path}#{self.key.hex()}"

    def refresh_pairing(self, *, manual=False):
        # Automatic expiry only affects browser links. Manual renewal also
        # revokes previous camera credentials while no sender is streaming.
        with self.lock:
            now = time.monotonic()
            if manual and self.sender is None:
                self.key = secrets.token_bytes(32)
                self.cipher = AESGCM(self.key)
                self.recent.clear()
                self.frame = None
                self.buffer.clear()
                self.origin = None
            if (manual and self.sender is None) or now - self.created >= PAIRING_TTL:
                self.created = now
                self.path = "/" + secrets.token_urlsafe(18)
            return self.path

    def get(self, prop):
        return 30

    def accept(self, frame, stamp, size):
        # Schedule by camera time, not by Wi-Fi packet arrival time.
        now = time.monotonic()
        self.codec = "H.264" if stamp is not None else "JPEG"
        self.total += 1
        self.octets += size
        self.last = now
        if stamp is None:
            self.frame = frame
        else:
            offset = now - stamp
            if self.origin is None or abs(offset - self.origin) > 0.5:
                self.buffer.clear()
                self.origin = offset
                self.delay = 0.070
            # Bound delay even after a long Wi-Fi stall. Ease back to the
            # low-latency target once packet delivery becomes regular again.
            self.origin = min(self.origin + 0.00004, offset)
            jitter = offset - self.origin
            self.delay = min(0.220, max(0.070, self.delay - 0.0007, jitter + 0.018))
            due = max(now, stamp + self.origin + self.delay)
            if self.buffer:
                due = min(now + 0.250, max(due, self.buffer[-1][0] + 0.026))
            self.buffer.append((due, frame))
        self.event.set()

    def read(self):
        deadline = time.monotonic() + 0.1
        while not self.closed.is_set():
            with self.lock:
                self.event.clear()
                now = time.monotonic()
                if self.frame is not None:
                    f, self.frame = self.frame, None
                    return True, f
                if self.buffer and self.buffer[0][0] <= now:
                    # Skip late frames only if a fresher one is already due.
                    while len(self.buffer) > 1 and self.buffer[1][0] <= now:
                        self.buffer.popleft()
                    return True, self.buffer.popleft()[1]
                wake = min(deadline, self.buffer[0][0]) if self.buffer else deadline
                if now >= deadline:
                    break
            self.event.wait(max(0, wake - now))
        return True, None

    def release(self):
        if self.closed.is_set():
            return
        self.closed.set()
        self.event.set()
        self.server.shutdown()
        self.server.server_close()
        with self.lock:
            if self.sender:
                try:
                    self.sender.request.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
            self.frame = None
            self.buffer.clear()
