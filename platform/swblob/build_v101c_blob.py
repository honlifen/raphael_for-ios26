#!/usr/bin/env python3
"""Build v101c SWBLOB (format v2: metadata-explicit) from v101b blob.

v2 keeps the same 16-byte entry header but fills the v1 pad bytes:
    u16 path_len | u16 mode | u8 type | u8 flags | u16 uid | u32 size | u16 gid | u16 reserved
flags: 0x01 PRESERVE_OWNER, 0x02 PRESERVE_MODE, 0x04 OWNER_EXPLICIT.

v101c rule (restores original v31j catalog metadata, NOT the polluted on-disk state):
  - path exists in v31j catalog (70): mode = catalog mode, uid/gid = catalog uid/gid,
    flags = OWNER_EXPLICIT if uid|gid != 0 else 0
  - new path (201): uid/gid from explicit table (mobile 501:501, timed 266:266, else 0:0),
    mode = v101b mode, flags = OWNER_EXPLICIT if uid|gid != 0 else 0
  - PRESERVE_OWNER / PRESERVE_MODE not used by v101c (they mean "keep CURRENT disk metadata",
    which would keep the polluted v101b ownership on an already-touched root).
"""
import hashlib, struct, json
from pathlib import Path

BLK=4096
V101B=Path('v101b_stable.bin')
OUT=Path('v101c_stable.bin')
CAT='catalog.txt'
MAN=Path('v101c-manifest.json')

SWB_F_PRESERVE_OWNER=0x01
SWB_F_PRESERVE_MODE=0x02
SWB_F_OWNER_EXPLICIT=0x04

def fnv1a64(b):
    h=0xcbf29ce484222325
    for x in b:
        h^=x; h=(h*0x100000001b3)&0xFFFFFFFFFFFFFFFF
    return h

def main():
    cat={}
    with open(CAT) as f:
        for line in f:
            head,path=line.rstrip('\n').split('\t')
            num,typ,uid,gid,mode,cnid,mt=head.split()
            cat[path]=(int(uid),int(gid),int(mode))

    b=V101B.read_bytes()
    assert b[:8]==b'SWBLOB1\0'
    ver,hsz=struct.unpack_from('<II',b,8)
    total,count=struct.unpack_from('<QI',b,16)
    assert ver==1 and hsz==80 and total==len(b)
    pos=BLK; entries=[]
    for i in range(count):
        plen,mode=struct.unpack_from('<HH',b,pos); typ=b[pos+4]; size=struct.unpack_from('<I',b,pos+8)[0]
        pos+=16
        path=b[pos:pos+plen].decode('utf-8'); pos+=plen
        data=b[pos:pos+size] if typ in (0,2) else b''
        if typ in (0,2): pos+=size
        entries.append(dict(path=path,type=typ,mode=mode,size=size,data=data))
    # trailing zero pad to the 4096 block boundary (part of payload / hash)
    padlen = total - pos
    assert padlen >= 0 and b[pos:] == b'\0' * padlen, padlen

    for e in entries:
        if e['path'] in cat:
            cu,cg,cm=cat[e['path']]
            e['v2_uid'],e['v2_gid'],e['v2_mode']=cu,cg,cm
            e['origin']='catalog'
        else:
            if e['path'].startswith('/private/var/mobile/'):
                u,g=501,501
            elif e['path'].startswith('/private/var/db/timed'):
                u,g=266,266
            else:
                u,g=0,0
            e['v2_uid'],e['v2_gid'],e['v2_mode']=u,g,e['mode']
            e['origin']='explicit'
        e['v2_flags']=SWB_F_OWNER_EXPLICIT if (e['v2_uid'] or e['v2_gid']) else 0

    # serialize v2 payload
    payload=bytearray()
    for e in entries:
        pb=e['path'].encode()
        payload+=struct.pack('<HHBBHIHH', len(pb), e['v2_mode'], e['type'], e['v2_flags'],
                              e['v2_uid'], e['size'], e['v2_gid'], 0)
        payload+=pb
        if e['type']==2: payload+=e['data']
        elif e['type']==0: payload+=e['data']
    payload+=b'\0'*padlen
    assert len(payload)==total-BLK
    h=fnv1a64(payload)
    hdr=b'SWBLOB1\0'+struct.pack('<IIQIIQ',2,80,total,count,0,h)+b'\0'*(4096-40)
    assert len(hdr)==4096
    OUT.write_bytes(hdr+bytes(payload))
    print('v101c blob: total=%d entries=%d fnv=%016x size=%d'%(total,count,h,OUT.stat().st_size))
    print('v101c blob sha256',hashlib.sha256(OUT.read_bytes()).hexdigest())

    man={'blob_total':total,'entry_count':count,'payload_hash':'%016x'%h,
         'blob_sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),
         'entries':[{'path':e['path'],'type':e['type'],'v101b_mode':oct(e['mode']),
                     'v2_mode':oct(e['v2_mode']),'v2_uid':e['v2_uid'],'v2_gid':e['v2_gid'],
                     'v2_flags':e['v2_flags'],'origin':e['origin'],
                     'v101b_after':'0:0 '+oct(e['mode'])} for e in entries]}
    MAN.write_text(json.dumps(man,indent=1))
    # summary
    from collections import Counter
    print(Counter(e['origin'] for e in entries))
    print('flags dist',Counter(e['v2_flags'] for e in entries))

if __name__ == "__main__":
    main()
