#!/usr/bin/env python3
"""Build v101c userdata.simg: root-v31j + DONT_CARE + v101c v2 SWBLOB at 0x800000 (no trailing pad).
Also builds v101c-fallback-small.simg (2-chunk: DONT_CARE 0x800000 + RAW blob)."""
import hashlib, struct
from pathlib import Path
BLK=4096; ROOT_BLOCKS=0x700000; BLOB_BLOCK=0x800000
ROOT_SRC=Path('root-v31j.simg')
BLOB=Path('v101c_stable.bin')
OUT=Path('v101c-userdata.simg')
SMALL=Path('v101c-fallback-small.simg')

def file_sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def main():
    blob=BLOB.read_bytes(); nblk=len(blob)//BLK
    assert len(blob)%BLK==0
    src=open(ROOT_SRC,'rb'); hdr=src.read(28)
    magic,maj,mn,fhs,chs,bs,tb,tc,ck=struct.unpack('<IHHHHIIII',hdr)
    assert magic==0xED26FF3A and bs==BLK and tb==ROOT_BLOCKS
    out=open(OUT,'wb'); out.write(hdr); blk=0
    for i in range(tc):
        h=src.read(12); typ,res,sz,ts=struct.unpack('<HHII',h); out.write(h)
        if typ==0xCAC1: out.write(src.read(sz*BLK))
        elif typ==0xCAC2: out.write(src.read(4))
        blk+=sz
    assert blk==ROOT_BLOCKS
    nch=tc
    out.write(struct.pack('<HHII',0xCAC3,0,BLOB_BLOCK-ROOT_BLOCKS,12)); nch+=1
    out.write(struct.pack('<HHII',0xCAC1,0,nblk,12+nblk*BLK)); out.write(blob); nch+=1
    total=BLOB_BLOCK+nblk
    out.seek(16); out.write(struct.pack('<I',total)); out.seek(20); out.write(struct.pack('<I',nch))
    out.close(); src.close()
    print('userdata',OUT,OUT.stat().st_size,'blocks=0x%x'%total,'chunks',nch,'sha',file_sha256(OUT))
    # fallback small
    with open(SMALL,'wb') as f:
        f.write(struct.pack('<IHHHHIIII',0xED26FF3A,1,0,28,12,BLK,BLOB_BLOCK+nblk,2,0))
        f.write(struct.pack('<HHII',0xCAC3,0,BLOB_BLOCK,12))
        f.write(struct.pack('<HHII',0xCAC1,0,nblk,12+len(blob))); f.write(blob)
    print('small',SMALL,SMALL.stat().st_size,'sha',file_sha256(SMALL))
if __name__ == "__main__":
    main()
