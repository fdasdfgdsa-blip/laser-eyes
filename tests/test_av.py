import os
import socket
import struct
import time
import unittest
from fractions import Fraction

import av
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from demo import Demo
from phone import Phone
from sources import Source
from studio import Studio


def sample(seconds=1, laser=False, jitter=0.027):
    encoder = av.CodecContext.create("libx264", "w")
    encoder.width, encoder.height = 800, 450
    encoder.time_base = Fraction(1, 30)
    encoder.framerate = Fraction(30, 1)
    encoder.pix_fmt = "yuv420p"
    encoder.bit_rate = 850000
    encoder.options = {
        "preset": "ultrafast",
        "tune": "zerolatency",
        "profile": "baseline",
    }
    demo = Demo()
    stream = []
    for i in range(30 * seconds):
        f = av.VideoFrame.from_ndarray(demo.draw(i / 30), format="bgr24")
        f.pts = i
        data = bytes(encoder.encode(f)[0])
        stream.append(struct.pack(">Bq", 16, round(i * 1e6 / 30)) + data)
    link = Phone("127.0.0.1")
    studio = Studio()
    studio.select(Source("phone", link))
    if laser:
        studio.toggle(1)
    studio.start()
    try:
        secret = AESGCM(link.key)
        with socket.create_connection(link.server.server_address, timeout=3) as sock:
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            seen = []
            start = time.monotonic()
            for i, data in enumerate(stream, 1):
                deadline = start + (i - 1) / 30 + (jitter if i % 8 == 0 else 0.002)
                while time.monotonic() < deadline:
                    packet = studio.poll()[0]
                    if packet:
                        seen.append(time.monotonic())
                    time.sleep(0.001)
                nonce = os.urandom(8) + struct.pack(">I", i)
                frame = secret.encrypt(nonce, data, None)
                sock.sendall(struct.pack(">I", len(frame)) + nonce + frame)
                assert sock.recv(1) == b"\1"
            while time.monotonic() < start + seconds + 0.38:
                if studio.poll()[0]:
                    seen.append(time.monotonic())
                time.sleep(0.001)
            return link.total, len(seen), link.codec, link.octets
    finally:
        studio.stop()
        studio.join(2)


class AvTest(unittest.TestCase):
    def test_video(self):
        received, shown, codec, _ = sample()
        self.assertEqual(received, 30)
        self.assertEqual(codec, "H.264")
        self.assertGreater(shown, 0)

