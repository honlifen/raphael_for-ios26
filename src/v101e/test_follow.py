import io
import json
import unittest
from unittest.mock import patch

from follow import extract, follow
from test_trace import ROW


def diag(end, t=100, extra='sweetfb_delay=1 rapcpu_trace=1'):
    return 0, json.dumps(dict(system=dict(boot_args='raptouch=1 sweetpanelh=2340 ' + extra,
                                         uptime_ms=t, klog_bytes_total=end),
                              gpu=dict(recoveries=0, pool_alloc_failures=0),
                              runtime=dict(crashes_total=0))).encode()


class Follow(unittest.TestCase):
    def test_events(self):
        self.assertEqual(extract(b'CRASH analyticsd[4] sig 11 code xx'), {'event': 'process signal 11'})
        self.assertEqual(extract(b'panic(cpu 0 ...'), {'event': 'panic('})
        self.assertEqual(extract(b'R101E malformed'), {'event': 'invalid_trace'})
        self.assertIsNone(extract(b'other'))

    def test_disconnect(self):
        fp = io.StringIO()
        data = ROW.encode() + b'\n'
        replies = [diag(len(data)+1), (10, data[:10]), (len(data), data[10:]), TimeoutError()]
        with patch('follow.request', side_effect=replies), self.assertRaises(TimeoutError):
            follow('host', 1, fp)
        self.assertEqual(json.loads(fp.getvalue().splitlines()[1])['trace']['seq'], 4)

    def test_guard(self):
        for replies in [[diag(0, extra='')], [diag(1), (2, b'x')], [diag(0), diag(0, t=1)]]:
            with patch('follow.request', side_effect=replies), patch('follow.time.sleep'), self.assertRaises(ValueError):
                follow('host', 1, io.StringIO())
