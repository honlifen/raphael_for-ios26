"""Read bounded kernel log chunks on a private host. Never send gestures."""
import argparse
from ipaddress import IPv4Address
import json
import os
from pathlib import Path
import re
import time

from trial import request
from analyze import parse

EVENTS = re.compile(rb'panic\(|watchdog (?:reset|timeout)|GPU: (?:hang|recover|fault)|Halt/Restart Timed Out|CRASH [^ ]+ sig \d+', re.I)


def extract(line):
    if b'R101E ' in line:
        try:
            sample = parse(line[line.index(b'R101E '):].decode('ascii'))
        except ValueError:
            return {'event': 'invalid_trace'}
        return {'trace': sample}
    match = EVENTS.search(line)
    if match:
        label = match[0].decode('ascii', errors='replace')
        if label.lower().startswith('crash '):
            label = 'process signal ' + label.split()[-1]
        return {'event': label}


def follow(host, seconds, output, verify_d1=True):
    deadline = time.monotonic() + seconds
    last = cursor = None
    carry = b''
    while True:
        d = json.loads(request(host, 'DIAG')[1])
        system = d['system']
        args = set(system['boot_args'].split())
        now, end = system['uptime_ms'], system['klog_bytes_total']
        if 'raptouch=1' not in args or 'sweetpanelh=2340' not in args:
            raise ValueError('wrong target')
        if verify_d1 and not {'sweetfb_delay=1', 'rapcpu_trace=1'} <= args:
            raise ValueError('D1 not active')
        if last is not None and (now < last or end < cursor):
            raise ValueError('boot changed')
        if cursor is None:
            cursor = max(0, end - 16384)
        last = now
        print(json.dumps(dict(t=now, end=end, crashes=d['runtime']['crashes_total'],
                              resets=d['gpu']['recoveries'], failures=d['gpu']['pool_alloc_failures'])),
              file=output, flush=True)
        while cursor < end:
            limit = min(end - cursor, 16384)
            n, data = request(host, f'KLOG {cursor} {limit}')
            if not 0 < len(data) <= limit or n != cursor + len(data):
                raise ValueError('log gap')
            lines = (carry + data).split(b'\n')
            carry = lines.pop()
            if len(carry) > 16384:
                raise ValueError('unterminated line')
            for line in lines:
                event = extract(line)
                if event:
                    print(json.dumps(event), file=output)
            output.flush()
            cursor = n
        if time.monotonic() >= deadline:
            break
        time.sleep(0.5)


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('host', type=IPv4Address)
    cli.add_argument('--seconds', type=int, default=300)
    cli.add_argument('--baseline', action='store_true')
    opt = cli.parse_args()
    if not opt.host.is_private or opt.host.is_loopback or opt.host.is_link_local or not 1 <= opt.seconds <= 900:
        cli.error('expected private device IPv4 and 1..900 seconds')
    os.umask(0o077)
    path = Path('/root/rap-build/v101e-d1/report') / f'follow-{time.time_ns()}.jsonl'
    print(path, flush=True)
    with path.open('x') as fp:
        follow(str(opt.host), opt.seconds, fp, not opt.baseline)
