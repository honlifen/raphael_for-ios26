import tempfile
import unittest
from pathlib import Path

from analyze import FIELDS, HEADER, analyze, parse


def frame(sw=6, sh=4, dw=6, dh=4, **overrides):
    h = dict(magic=0x31434652, version=1, seq=23, surface=77, stage=1, slot=2,
             fence=100, observed=100, width=sw + 2, height=sh + 2,
             pitch=((sw + 17) // 16) * 64, apitch=((sw + 15) // 16) * 64,
             sw=sw, sh=sh, sx=2, sy=1, dx=3, dy=2, dw=dw, dh=dh,
             pw=dw + 3, ph=dh + 2, bpitch=((dw + 18) // 16) * 64, cpitch=(dw + 3) * 4,
             start=1, queued=2, landed=3, before=4, copied=5, end=6)
    h.update(overrides)
    a = bytes([60, 90, 120, 255]) * (sw * sh)
    b = bytes(round(i * (255-h.get('dim', 0)) / 255) for i in a[:3]) + b'\xff'
    b = bytearray(b * (dw * dh))
    ext = h.get('ext', 0)
    if ext == 1:
        for i in (0, dw-1, dw*(dh-1), dw*dh-1):
            b[4*i:4*i+3] = bytes(3)
    payload = a + b + b + bytes(ext * ext)
    h['bytes'] = len(payload) + HEADER.size
    return HEADER.pack(*(h.get(k, 0) for k in FIELDS)) + payload


class Capture(unittest.TestCase):
    def test_scaled_corners_and_dimming(self):
        for filtering in (0, 1):
            r = analyze(frame(9, 7, 6, 5, dim=128, ext=1, filter=filtering), None, 0)
            self.assertEqual(r['ab_rgb_estimate']['pixels'], 0)
            self.assertTrue(r['copy_equal'])

    def test_b_corruption_propagates(self):
        raw = bytearray(frame())
        for pos in (-192, -96):
            raw[pos] ^= 255
        r = analyze(raw, None)
        self.assertEqual(r['ab_rgb_estimate']['panel_bbox_xyxy'], [3, 2, 4, 3])
        self.assertTrue(r['copy_equal'])

    def test_c_alpha_only(self):
        raw = bytearray(frame())
        raw[-1] = 0
        r = analyze(raw, None)
        self.assertFalse(r['copy_equal'])
        self.assertEqual(r['bc_bgra_exact']['panel_bbox_xyxy'], [8, 5, 9, 6])
        self.assertEqual(r['ab_rgb_estimate']['pixels'], 0)

    def test_frame_wrap(self):
        parse(frame(fence=0xffffffff, observed=1, seq=0))

    def test_invalid(self):
        for sample in (b'', frame()[:-1], frame()+b'X', frame(version=2), frame(stage=2),
                       frame(slot=8), frame(observed=99), frame(fence=0), frame(dw=0),
                       frame(cpitch=5), frame(pitch=32), frame(apitch=32), frame(ext=3),
                       frame(sx=4), frame(dy=4), frame(offset=1<<24), frame(copied=1)):
            with self.subTest(size=len(sample)), self.assertRaises(ValueError):
                parse(sample)

    def test_real_size(self):
        r = analyze(frame(1125, 2436, 1080, 2340, filter=1, dx=0, sx=0,
                          width=1125, height=2436, pitch=4608, pw=1080, ph=2340,
                          dy=0, sy=0, cpitch=4320, bpitch=4352), None)
        self.assertTrue(r['copy_equal'])
        self.assertEqual(r['ab_rgb_estimate']['pixels'], 0)

    def test_outputs_private_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'frame'
            analyze(frame(), out)
            self.assertEqual(len(list(out.glob('*.png'))), 6)
            self.assertTrue((out / 'report.json').exists())
            with self.assertRaises(FileExistsError):
                analyze(frame(), out)


if __name__ == '__main__':
    unittest.main()
