import unittest
from analyze import summarize

A = "GPU R102 tick=60 flip=1 flush_done=0 copy=2 drop=1 fail=0 time=19200000"
B = "GPU R102 tick=120 flip=49 flush_done=47 copy=3 drop=2 fail=0 time=38400000"


class Samples(unittest.TestCase):
    def test_rate(self):
        result = summarize([A, "other log", B])
        self.assertEqual(result["per_second"], dict(tick=60, flip=48, flush_done=47, copy=1))
        self.assertEqual(result["counts"]["drop"], 1)

    def test_invalid(self):
        for rows in ([A], [A, A], [A, B[:-9]], [B, A], [A, B.replace("120", "180")],
                     [A, B.replace("copy=3", "copy=0")], [A, B.replace("47", "50")]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                summarize(rows)
