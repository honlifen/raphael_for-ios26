"""Read-only v105 observer. Never serialize raw logs, numbers, addresses or IDs."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import socket
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'v105-sim'))
from verify_live import get, request, LOCAL

NAMES = {'backboardd','SpringBoard','cellulard','InCallService','callservicesd',
         'MobilePhone','mobilephone','wland','mediaserverd','Phone','audiomxd'}
REASONS = ('Metal failed to build render pipeline','push_presentation',
           'TileAttachments','TwoPlaneBlend','DeviceLost','VK_ERROR_DEVICE_LOST',
           'VK_ERROR_OUT_OF_DEVICE_MEMORY','failed assertion','watchdog','SIGABRT',
           'render pipeline refused','pool: no ','GPU hang')
CALL = re.compile(rb'calls=\d+,(idle|end|cc_in_progress|originating|pre_alerting|alerting|incoming|conversation|disconnecting|hold|waiting|setup)\)')
ACTIONS = ('performStartCallAction','performEndCallAction','performAnswerCallAction',
           'didActivateAudioSession','didDeactivateAudioSession','providerDidReset',
           'providerDidBegin','reportNewIncomingCall','qmi_voice_dial failed')


def kernel(line):
    stamp = re.match(rb'\[\s*(\d+\.\d+)\]', line)
    fault = re.search(rb'GPU hang or fault \(fence (\d+), done (\d+), smmu fsr ([0-9a-f]+) far [0-9a-f]+ fsynr0 ([0-9a-f]+)\): reset', line)
    if fault and stamp:
        return [round(float(stamp[1])*1000), 'gpu_fault', int(fault[1]),
                int(fault[2]), int(fault[3],16), int(fault[4],16)]
    recovery = re.search(rb'recover: soft reset \+ CP init -> (-?\d+)', line)
    if recovery and stamp:
        return [round(float(stamp[1])*1000), 'gpu_recovered', int(recovery[1])]
    crash = re.search(rb'CRASH (\w+) reason ns (\d+) code (0x[0-9a-fA-F]+)', line)
    tags = [x for x in REASONS if x.lower().encode() in line.lower()]
    if crash or tags:
        t = round(float(stamp[1])*1000) if stamp else None
        if crash:
            name = crash[1].decode()
            return [t, 'reason', name if name in NAMES else 'other',
                    int(crash[2]), int(crash[3],16), tags]
        return [t, 'gpu_or_abort', tags]


def phone(data):
    events = []
    for line in data.splitlines():
        ts = re.match(rb'\d\d:\d\d:\d\d\.\d{3}', line)
        if not ts:
            continue
        call = CALL.search(line)
        kinds = [tag for tag in ACTIONS if tag.encode() in line]
        if call:
            kinds.append(call[1].decode())
        reason = re.search(rb'-> END \(end_reason=(\d{1,5})\)', line)
        if reason and int(reason[1]) <= 65535:
            events.append([ts[0].decode(), 'end_reason', int(reason[1])])
        for tag in kinds:
            events.append([ts[0].decode(), tag])
    return events


def metal(data):
    counts = Counter()
    for line in data.splitlines():
        if b'backboardd]' in line or b'InCallService]' in line:
            for tag in REASONS + ('OutOfMemory(Device)','refused','tile_simd_blur','tile_downsample','tile_average_luma'):
                if tag.encode() in line:
                    counts[tag] += 1
    return dict(counts)


def read_metal(host):
    with socket.create_connection((host,2223),timeout=4) as conn:
        conn.sendall(b'GET /private/var/local/mtl2.log\n')
        with conn.makefile('rb') as f:
            hdr = f.readline(64)
            if not hdr.startswith(b'OK '):
                return None
            n = int(hdr.split()[1])
            if not 0 <= n <= 8388608:
                return None
            data = f.read(n)
            if len(data) == n:
                return metal(data)


def collect(host, output, seconds):
    os.umask(0o077)
    start = time.monotonic()
    deadline = start + seconds
    retries = 0
    cursor, tail, prev, calls, base = None, b'', 0, [], None
    with open(output, 'x') as f:
        def log(event):
            print(json.dumps(event), file=f, flush=True)
        while time.monotonic() < deadline:
            try:
                d = json.loads(request(host,'DIAG')[1])
                retries = 0
            except (TimeoutError, ConnectionError):
                retries += 1
                log([prev, 'diag_interrupted', retries])
                if retries > 2:
                    raise
                continue
            s, rt, g = d['system'], d['runtime'], d['gpu']
            t, end = s['uptime_ms'], s['klog_bytes_total']
            if cursor is None:
                if not ({'raptouch=1','sweet-blob=0x800000'} <= set(s['boot_args'].split())
                        and d['display']['panel_h']==2340
                        and get(host,LOCAL+'.blob-stamp')==b'00866993d28c11bc:v2\n'):
                    raise ValueError('wrong baseline')
                cursor, base = end, rt['crashes_total']
                calls = phone(get(host,LOCAL+'cellulard.log') or b'')
                log([t,'baseline',base,read_metal(host)])
                print('ready', t, base, flush=True)
            if t <= prev or end < cursor:
                raise ValueError('new boot or clock reset')
            if end - cursor > 500000:
                log([t,'gap',end-cursor])
                tail, cursor = b'', end-500000
            while cursor < end:
                n, chunk = request(host, f'KLOG {cursor} {min(262144,end-cursor)}')
                if not chunk or n != cursor + len(chunk) or n > end:
                    raise ValueError('KLOG gap')
                cursor = n
                lines = (tail+chunk).split(b'\n')
                tail = lines.pop()[-8192:]
                for line in lines:
                    event = kernel(line)
                    if event:
                        log(event)
            log([t,'counters',rt['crashes_total'],g['pool_alloc_failures'],g['recoveries'],
                 s['wall_time_sec'],s['cpus_online'],g['pool_used_mb'],
                 {c['name']:c['pool_kb'] for c in g['clients']
                  if c['name'] in NAMES | {'SBRendererService','iconservicesagent'}}])
            if rt['crashes_total'] != base:
                base = rt['crashes_total']
                for c in rt['recent_crashes']:
                    if c['uptime_ms'] > prev and c['name'] in NAMES:
                        event = [c['uptime_ms'],'crash',c['name'],c['sig']]
                        log(event)
                        print(event,flush=True)
            if t//1000 != prev//1000:
                now = phone(get(host,LOCAL+'cellulard.log') or b'')
                if now != calls:
                    if now[:len(calls)] != calls:
                        log([t,'cell_log_changed'])
                    else:
                        for e in now[len(calls):]:
                            log([t,'call',*e])
                            print(e,flush=True)
                    calls = now
            prev = t
            time.sleep(.18)
        log([prev,'final',read_metal(host)])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('host')
    parser.add_argument('output')
    parser.add_argument('--seconds', type=int, default=180)
    args = parser.parse_args()
    collect(args.host, args.output, args.seconds)
