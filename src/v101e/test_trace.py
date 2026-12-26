from pathlib import Path
import unittest
from analyze import parse, analyze, annotate


ROW = "R101E 4 4 3 D 1130 1140 1150 1160 17 1 0 0 0 0 1 0 1000000000 0 0 0 1125 2436 6 17 1060 2300"


class Trace(unittest.TestCase):
    def test_frame(self):
        r = parse("[1.01] " + ROW)
        self.assertEqual((r["moved"], r["copy_us"], r["probe_us"]), ([36], 10, 20))
        self.assertEqual(r["bad"], [])

    def test_invalid(self):
        for s in [ROW[:-5], ROW.replace(" D ", " X "), ROW.replace("1130", "1180"),
                  ROW.replace("1000000000", "0"), ROW.replace("1060", "8193"),
                  ROW.replace("1000000000", "10000000000000000"), ROW.replace("1125", "-1")]:
            with self.assertRaises(ValueError):
                parse(s)

    def test_empty_and_duplicates(self):
        for rows in [["no log"], [ROW, ROW]]:
            with self.assertRaises(ValueError):
                analyze(rows)

    def test_video(self):
        r = parse(ROW)
        marks = [dict(video_us=v, observed="hole") for v in [49, 50, 51, 70, 101]]
        a = annotate([r], marks, [(0, 1100), (100, 1200)], 1)
        self.assertEqual([x["candidate"] for x in a], [4, 4, 4, None, None])
        self.assertIsNone(annotate([r, r], marks, [(0, 1100), (100, 1200)], 5)[0]["candidate"])
        with self.assertRaises(ValueError):
            annotate([], marks, [(1, 2), (1, 3)], 0)

    def test_panel_match(self):
        mark = dict(video_us=50, observed="hole", left=550, top=1200, right=600, bottom=1220)
        hit, = annotate([parse(ROW)], [mark], [(0, 1100), (100, 1200)], 1)
        self.assertTrue(hit["moved_overlap"])
        self.assertFalse(hit["bad_overlap"])
        mark["right"] = 1081
        with self.assertRaises(ValueError):
            annotate([parse(ROW)], [mark], [(0, 1100), (100, 1200)], 1)

    def test_replay(self):
        if not Path("samples.txt").exists():
            self.skipTest("run check.py to generate actual C++ replay")
        rows = analyze(Path("samples.txt").read_text().splitlines())["samples"]
        self.assertEqual(len(rows), 8)
        self.assertEqual([r["seq"] for r in rows if r["changed"]], [4])
        self.assertEqual([r["seq"] for r in rows if r["mismatch"]], [5])
        self.assertEqual(rows[4]["bad"], [36])
        self.assertEqual([r["seq"] for r in rows if not r["comparable"]], [6, 8])
        self.assertEqual((rows[3]["busy_before"], rows[3]["busy_after"]), (1, 0))
