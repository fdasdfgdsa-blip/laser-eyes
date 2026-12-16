import socket
import struct
import time
import unittest
from urllib.parse import urldefrag
from urllib.request import ProxyHandler, build_opener

import cv2 as cv
import numpy as np
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from phone import Phone
from sources import Source
from studio import Studio


class PhoneTest(unittest.TestCase):
    def setUp(self):
        self.link = Phone("127.0.0.1")
        self.addCleanup(self.link.release)
        self.addr = self.link.server.server_address

    def send(self, s, i, key):
        f = np.full((240, 320, 3), i * 20, np.uint8)
        nonce = i.to_bytes(12, "big")
        data = AESGCM(key).encrypt(
            nonce, b"\x01" + cv.imencode(".jpg", f)[1].tobytes(), None
        )
        s.sendall(struct.pack(">I", len(data)) + nonce + data)
        return s.recv(1)

    def test_expired_link(self):
        from urllib.error import HTTPError

        opener = build_opener(ProxyHandler({}))
        old = urldefrag(self.link.url).url
        self.link.created -= 901
        with self.assertRaises(HTTPError) as err:
            opener.open(old, timeout=2)
        self.assertEqual(err.exception.code, 410)
        err.exception.close()
        current = urldefrag(self.link.url).url
        self.assertNotEqual(current, old)
        with opener.open(current, timeout=2) as res:
            self.assertIn(b"lenslink://pair", res.read())

    def test_manual_refresh(self):
        from urllib.error import HTTPError

        old = urldefrag(self.link.url).url
        previous = self.link.key
        self.link.refresh_pairing(manual=True)
        opener = build_opener(ProxyHandler({}))
        with self.assertRaises(HTTPError) as err:
            opener.open(old, timeout=2)
        self.assertEqual(err.exception.code, 410)
        err.exception.close()
        with socket.create_connection(self.addr, timeout=2) as sock:
            self.assertEqual(self.send(sock, 1, previous), b"")
        with socket.create_connection(self.addr, timeout=2) as sock:
            current = self.link.key
            self.assertEqual(self.send(sock, 1, current), b"\x01")
            self.link.refresh_pairing(manual=True)
            self.link.created -= 901
            self.link.refresh_pairing()
            self.assertEqual(self.send(sock, 2, current), b"\x01")

    def test_pair(self):
        opener = build_opener(ProxyHandler({}))
        with opener.open(urldefrag(self.link.url).url, timeout=2) as res:
            html = res.read()
            self.assertIn(b"lenslink://pair", html)
            self.assertNotIn(self.link.key.hex().encode(), html)

    def test_frames(self):
        with socket.create_connection(self.addr, timeout=2) as sock:
            for i in range(1, 9):
                self.assertEqual(self.send(sock, i, self.link.key), b"\x01")
            _, f = self.link.read()
            self.assertEqual(f.shape, (320, 240, 3))
            self.assertAlmostEqual(f.mean(), 160, delta=2)
            self.assertEqual(self.send(sock, 8, self.link.key), b"")

    def test_invalid_key(self):
        with socket.create_connection(self.addr, timeout=2) as sock:
            self.assertEqual(self.send(sock, 1, bytes(32)), b"")
            self.assertIsNone(self.link.frame)

    def test_studio(self):
        studio = Studio()
        studio.select(Source("phone", self.link))
        studio.start()
        try:
            with socket.create_connection(self.addr, timeout=2) as sock:
                self.assertEqual(self.send(sock, 1, self.link.key), b"\x01")
                for i in range(50):
                    packet, state, *_ = studio.poll()
                    if packet:
                        break
                    time.sleep(0.02)
                self.assertEqual(state, "phone")
                self.assertEqual(packet[0].shape, (320, 240, 3))
                self.link.last -= 2
                for _ in range(50):
                    if studio.state == "stalled":
                        break
                    time.sleep(0.01)
                self.assertEqual(studio.state, "stalled")
                self.assertEqual(self.send(sock, 2, self.link.key), b"\x01")
                for _ in range(50):
                    if studio.state == "phone":
                        break
                    time.sleep(0.01)
                self.assertEqual(studio.state, "phone")
        finally:
            studio.stop()
            studio.join(2)
