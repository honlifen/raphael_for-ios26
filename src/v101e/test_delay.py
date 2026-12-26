import unittest

from compare_delay import summarize
from test_trace import ROW


def frame(i):
    return ROW.replace("4 4 3 D", f"{i} {i} {2+i%2} D").replace(
        "1130 1140 1150 1160", " ".join(str(i*100+j) for j in range(0, 40, 10)))


class Delay(unittest.TestCase):
    def test_alternation(self):
        result = summarize([[frame(i) for i in range(6)]])
        self.assertEqual(result["same_id_2"], 4)
        self.assertEqual(result["same_id_1"], 0)
        self.assertEqual(result["pending_changed"], 6)

    def test_boundaries(self):
        result = summarize([[frame(1), frame(2)], [frame(3), frame(5)]])
        self.assertEqual(result["pairs_1"], 1)
        self.assertNotIn("pairs_2", result)

    def test_invalid(self):
        for lines in [[ROW, ROW], ["R101E invalid"], [ROW.replace(" D ", " V ")]]:
            with self.assertRaises(ValueError):
                summarize([lines])
