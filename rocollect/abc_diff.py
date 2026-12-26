#!/usr/bin/env python3
"""Three-way diff: A=root-v31j, B=root-v31j + v101c 271 overlay (expected), C=read-back HFS.
Catalog TSV columns: path, type, uid, gid, mode, size, mtime, xattr, sha256
Priority path filter: LaunchServices/MobileInstallation/FrontBoard/SystemGroup/IconServices.

Usage: abc_diff.py --a A.tsv --b B.tsv --c C.tsv --out report.md
"""
import sys, csv, argparse, collections

FIELDS = ['type','uid','gid','mode','size','mtime','xattr','sha256']

def load(p):
    d = {}
    with open(p, newline='') as f:
        r = csv.DictReader(f, delimiter='\t')
        for row in r:
            d[row['path']] = row
    return d

def key_diff(x, y):
    if y is None: return 'DELETED'
    if x is None: return 'NEW'
    for k in FIELDS:
        if (x.get(k) or '') != (y.get(k) or ''): return 'CHANGED:' + k
    return None

def bucket(path, n=4):
    return '/'.join(path.split('/')[:n+1]) if path.count('/')>n else path

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--a'); ap.add_argument('--b'); ap.add_argument('--c'); ap.add_argument('--out', default='-')
    z = ap.parse_args()
    A, B, C = load(z.a), load(z.b), load(z.c)
    rows=[]; summary=collections.Counter()
    for p in sorted(set(B)|set(C)):
        k = key_diff(B.get(p), C.get(p))
        if k: rows.append((p,k,C.get(p))); summary[k.split(':')[0]] += 1
    out = open(z.out,'w') if z.out!='-' else sys.stdout
    print('# C - B diff', file=out); print('counts:', dict(summary), file=out)
    # top dirs
    top = collections.Counter(bucket(r[0]) for r in rows); print('\n## top dirs'); 
    for k,v in top.most_common(30): print(v,k,file=out)
    print('\n## detail table: path | change | size | uid | gid | mode | mtime | xattr | sha256',file=out)
    for p,k,row in rows:
        if row is None: print('| %s | %s |'%(p,k),file=out); continue
        print('| %s | %s | %s | %s | %s | %s | %s | %s | %s |'%(p,k,row.get('size',''),row.get('uid',''),row.get('gid',''),row.get('mode',''),row.get('mtime',''),row.get('xattr',''),row.get('sha256','')),file=out)

if __name__ == '__main__': main()
