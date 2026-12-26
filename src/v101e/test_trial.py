from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

import trial


class Trial(unittest.TestCase):
    def test_private_lines(self):
        raw = b"private line\n[ 1.0] R101E 12\nother\n"
        with patch.object(trial, "request", side_effect=[(18, raw[:18]), (len(raw), raw[18:])]):
            self.assertEqual(trial.traces("test", 0, len(raw)), ["R101E 12"])
        with patch.object(trial, "request", return_value=(9, b"X")):
            with self.assertRaises(ValueError):
                trial.traces("test", 0, 9)

    def test_gestures(self):
        with patch.object(trial.socket, "create_connection") as connection:
            sock = MagicMock()
            connection.return_value.__enter__.return_value = sock
            for i, (a, b) in enumerate([(1510, 790), (790, 1510)]):
                line = f"SWEET CMD: swipe 500,{a} -> 500,{b} in 38 steps\n".encode()
                sock.makefile.return_value = BytesIO(f"OK {len(line)}\n".encode() + line)
                trial.swipe("test", i)
                sock.sendall.assert_called_with(f"CMD swipe 500 {a} 500 {b} 380\n".encode())
            sock.makefile.return_value = BytesIO(b"OK 0\n")
            with self.assertRaises(ValueError):
                trial.swipe("test", 0)

    def test_guard(self):
        with patch.object(trial, "request", return_value=(0, b'{"system":{"boot_args":""},"display":{},"gpu":{}}')):
            with self.assertRaises(ValueError):
                trial.status("test")

    def test_stop(self):
        with TemporaryDirectory() as d, patch.object(trial, "status") as status, \
                patch.object(trial, "swipe") as swipe, patch.object(trial.time, "sleep"):
            status.side_effect = [dict(t=i, swaps=0, resets=0, crashes=0) for i in range(3)]
            with self.assertRaises(RuntimeError):
                trial.run("test", Path(d) / "result", True)
            self.assertEqual(swipe.call_count, 2)
