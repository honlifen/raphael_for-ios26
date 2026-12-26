"""Read an RFC1 RAM sample from a file or stdin. No device control."""
import argparse
import json
from pathlib import Path
import struct
import sys

from PIL import Image, ImageChops

HEADER = struct.Struct('<32I6Q')
FIELDS = ('magic version bytes seq surface slot stage fence prior observed drops epoch '
          'width height pitch apitch sx sy sw sh dx dy dw dh bpitch cpitch dim ext '
          'filter pw ph offset start queued landed before copied end').split()
MAX_SIZE = HEADER.size + (32 << 20) + 65536


def parse(raw):
    if len(raw) < HEADER.size or len(raw) > MAX_SIZE:
        raise ValueError('invalid capture length')
    h = dict(zip(FIELDS, HEADER.unpack_from(raw)))
    sw, sh, dw, dh = (h[k] for k in ('sw', 'sh', 'dw', 'dh'))
    a_size, plane = sw * sh * 4, dw * dh * 4
    ext = h['ext']
    if (raw[:4] != b'RFC1' or h['version'] != 1 or h['bytes'] != len(raw)
            or HEADER.size + a_size + 2 * plane + ext ** 2 != len(raw)):
        raise ValueError('wrong ABI or incomplete sample')
    if (min(sw, sh, dw, dh) == 0 or max(h['width'], h['height'], h['pw'], h['ph']) > 8192
            or h['sx'] + sw > h['width'] or h['sy'] + sh > h['height']
            or h['dx'] + dw > h['pw'] or h['dy'] + dh > h['ph']
            or ext > 256 or 2 * ext >= min(dw, dh) or h['dim'] > 255 or h['filter'] > 1
            or h['slot'] >= 8 or h['stage'] >= 2):
        raise ValueError('invalid geometry or slot')
    if (h['pitch'] < h['width'] * 4 or h['pitch'] % 64
            or h['pitch'] * h['height'] + h['offset'] > 16 << 20
            or h['apitch'] != (sw * 4 + 63) & ~63 or h['apitch'] * sh > 12 << 20
            or h['bpitch'] % 64 or h['bpitch'] * h['ph'] > 10 << 20
            or min(h['bpitch'], h['cpitch']) < 4 * h['pw']):
        raise ValueError('invalid stride or mapping')
    times = [h[k] for k in FIELDS[-6:]]
    if (times != sorted(times) or not h['fence']
            or (h['observed'] - h['fence']) % (1 << 32) >= 1 << 31):
        raise ValueError('unordered events or unfinished fence')
    pos = HEADER.size
    images = []
    for w, height in ((sw, sh), (dw, dh), (dw, dh)):
        end = pos + 4 * w * height
        images.append(Image.frombytes('RGBA', (w, height), raw[pos:end], 'raw', 'BGRA'))
        pos = end
    return h, images, raw[pos:]


def reference(h, a, coverage):
    # Pillow RGBA resampling premultiplies alpha. The A2D colour sampler
    # filters channels independently. Compare visible channels for A/B.
    mode = Image.Resampling.BILINEAR if h['filter'] else Image.Resampling.NEAREST
    w, height, ext = h['dw'], h['dh'], h['ext']
    expected = a.convert('RGB').resize((w, height), mode)
    expected = expected.point([round(i * (255 - h['dim']) / 255) for i in range(256)] * 3)
    if ext:
        tile = Image.frombytes('L', (ext, ext), coverage)
        for y in (0, height - ext):
            for x in (0, w - ext):
                mask = tile
                if x:
                    mask = mask.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                if y:
                    mask = mask.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                expected.paste((0, 0, 0), (x, y, x + ext, y + ext), ImageChops.invert(mask))
    return expected


def compare(left, right, threshold, h):
    channels = ImageChops.difference(left, right).split()
    peak = channels[0]
    for channel in channels[1:]:
        peak = ImageChops.lighter(peak, channel)
    mask = peak.point([255 if x > threshold else 0 for x in range(256)])
    bounds = mask.getbbox()
    if bounds:
        bounds = [v + h['dx' if i % 2 == 0 else 'dy'] for i, v in enumerate(bounds)]
    return peak, dict(threshold=threshold, pixels=mask.histogram()[255],
                      max_delta=peak.getextrema()[1], panel_bbox_xyxy=bounds)


def analyze(raw, out, threshold=8):
    if not 0 <= threshold <= 255:
        raise ValueError('threshold outside 0..255')
    h, (a, b, c), mask = parse(raw)
    expected = reference(h, a, mask)
    ab, estimate = compare(expected, b.convert('RGB'), threshold, h)
    bc, exact = compare(b, c, 0, h)
    result = dict(frame=h, ab_rgb_estimate=estimate, bc_bgra_exact=exact,
                  copy_equal=b.tobytes() == c.tobytes())
    if out:
        out.mkdir(parents=True, exist_ok=False, mode=0o700)
        for name, image in [('A', a), ('B', b), ('C', c), ('reference', expected),
                            ('AB-delta', ab), ('BC-delta', bc)]:
            image.save(out / (name + '.png'))
        (out / 'report.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sample', help='RFC1 file or - for stdin')
    parser.add_argument('out', type=Path, help='new private output directory')
    parser.add_argument('--threshold', type=int, default=8)
    args = parser.parse_args()
    try:
        if args.sample == '-':
            data = sys.stdin.buffer.read(MAX_SIZE + 1)
        else:
            with open(args.sample, 'rb') as stream:
                data = stream.read(MAX_SIZE + 1)
        print(json.dumps(analyze(data, args.out, args.threshold)))
    except (ValueError, OSError) as err:
        parser.error(str(err))
