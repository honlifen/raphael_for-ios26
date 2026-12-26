#!/usr/bin/env python3
"""Guard: every SWBLOB dir entry must be 0755 for /private*, /usr* (kernel chmods EXISTING dirs to blob mode)."""
import sys,os
sys.path.insert(0,'/root/rap-build/gpu-audit')
from merge_userdata import blob_of,parse_swblob
bad=0
for f in sys.argv[1:]:
    s,b=blob_of(f); es=parse_swblob(b)
    for t,p,m,d in es:
        if t==1 and m!=0o755:
            print('BAD DIR %04o %s  (%s)'%(m,p,os.path.basename(f))); bad+=1
print('checked %d images, bad=%d'%(len(sys.argv)-1,bad))
sys.exit(1 if bad else 0)
