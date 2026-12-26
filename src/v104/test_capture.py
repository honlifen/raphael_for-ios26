import unittest

from analyze import summarize
from capture import parse


def row(t, *events):
    return dict(t=t, on=True, gpu=1, cpu=0, swap=1, sync=t, fail=0,
                crashes=0, resets=0, used=700, recent=[], events=list(events))


class Events(unittest.TestCase):
    def test_filters(self):
        self.assertEqual(list(parse(b"[ 935.463] exec Preferences")), [[935463, "exec:Preferences"]])
        self.assertFalse(list(parse(b"[ 1.0] exec PreferencesExtra")))
        self.assertFalse(list(parse(b"[ 1.0] exec other")))
        self.assertFalse(list(parse(b"no timestamp R104 band=2 seq=4")))
        self.assertEqual(list(parse(b"[ 1.0] R104 band=3 seq=4")), [[1000, "band", 3, 4]])
        self.assertEqual(list(parse(b"[ 1.0] pool: no 32 bytes free (7 MB in use)")),
                         [[1000, "pool", 32, 7]])

    def test_bounds(self):
        data = [row(100), row(200), row(350), row(400, [300, "band", 3, 10],
                [260, "pool", 24, 7], [160, "Preferences"])]
        result = summarize(data, 200, 350)
        self.assertEqual(result["pool_requests"], [[24, 7, 1]])
        self.assertEqual(result["events"], [[300, 300, "band", 3, 10]])
        self.assertEqual(result["delta"]["sync"], 150)

    def test_invalid(self):
        for rows in ([row(1)], [row(2), row(1)], [row(1), dict(row(2), gpu=0)],
                     [row(1), row(2, [2, "tick", 60, 3, 0, 1, 0])]):
            with self.assertRaises(ValueError):
                summarize(rows)
