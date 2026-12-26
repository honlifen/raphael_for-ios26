import io
import unittest
from unittest.mock import patch, MagicMock

import observe


class ReadOnly(unittest.TestCase):
    def test_headers(self):
        with patch.object(observe.socket, "create_connection") as connect:
            sock = MagicMock()
            connect.return_value.__enter__.return_value = sock
            for reply in [b"ERR 5\n", b"OK 5\nabc", b"OK 32769\n", b"OK 1 2\nxx"]:
                sock.makefile.return_value = io.BytesIO(reply)
                with self.assertRaises(ValueError):
                    observe.request("test", "DIAG")
            sock.makefile.return_value = io.BytesIO(b"OK 2\n{}")
            self.assertEqual(observe.request("test", "DIAG"), (2, b"{}"))
            sock.sendall.assert_called_with(b"DIAG\n")

    def test_commands(self):
        with patch.object(observe.socket, "create_connection") as connect:
            for cmd in ["GET /tmp/file", "DIAG\nPUT", "KLOG -1 2"]:
                with self.assertRaises(ValueError):
                    observe.request("test", cmd)
            connect.assert_not_called()

    def test_gap(self):
        with patch.object(observe, "request", return_value=(99, b"x")):
            with self.assertRaises(ValueError):
                observe.events("test", 0, 100)

    def test_split_and_redaction(self):
        raw = b"[ 12.34] SWEET GPU: pool: no 24 bytes free (2 MB in use)"
        blob = b"private\n" + raw + b"\n" + raw + b" free_bytes=40 largest=16 holes=3\n"
        with patch.object(observe, "request", side_effect=[(16, blob[:16]), (len(blob), blob[16:])]):
            self.assertEqual(observe.events("test", 0, len(blob)),
                             [[12.34, 24, 2], [12.34, 24, 2, 40, 16, 3]])
