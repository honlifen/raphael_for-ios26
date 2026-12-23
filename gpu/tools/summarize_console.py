#!/usr/bin/env python3
"""Summarize a raphael iOS console capture for the GPU validation stages.

Reads a text file (OCR output or serial log) and prints per-stage evidence:
  stage 1 GPU power / bring-up, stage 2 GMU/HFI, stage 3 fences/commands,
  stage 4 Turnip, stage 5 Metal, stage 6 CoreAnimation/present, faults.
Only counts lines that are actually present in the file (no synthetic data).
"""
import argparse, collections, re

PATTERNS = collections.OrderedDict([
    ('bringup', r'SWEET GPU: (bring-up|power|gmu|hfi|zap|sqe|adreno|firmware|pool)'),
    ('gmu', r'(gmu: |gmu_fw_version|GMU_INIT|init result|babeface)'),
    ('smmu', r'(smmu fsr|smmu: smr|smmu cb|fault|DeviceLost)'),
    ('fence', r'(fence|5s: .*submits|GPU busy)'),
    ('stage', r'(GPUDIAG|gpustage|stage:|GPU present stage|stage_copy)'),
    ('metal2', r'(SWEET MTL: v2|HotMetal2|libvulkan_freedreno|Turnip Adreno|WMI READY|HTT VERSION)'),
    ('surf', r'SWEET SURF: .* (create|sel|trap)'),
    ('present', r'(SWEET FB: GPU present|present:|SWEET SURF: .* sel)'),
    ('crash', r'(CRASH|panic|EXC_|assert|push_surface)'),
])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('path')
    ap.add_argument('--example', type=int, default=3)
    args = ap.parse_args()
    text = open(args.path, 'r', errors='ignore').read().splitlines()
    buckets = collections.defaultdict(list)
    for line in text:
        for name, rx in PATTERNS.items():
            if re.search(rx, line, re.I):
                buckets[name].append(line.strip())
                break
    for name in PATTERNS:
        lines = buckets.get(name, [])
        print(f'== {name}: {len(lines)}')
        for l in lines[:args.example]:
            print('   ', l[:220])
    print('--- counts')
    for k in ('bringup', 'gmu', 'fence', 'stage', 'metal2', 'surf', 'present', 'crash'):
        print(f'{k}: {len(buckets.get(k, []))}')

if __name__ == '__main__':
    main()
