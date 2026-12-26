"""Verify the compressed Aloha volume and its embedded ARM64 EFI executables."""
import hashlib
import json
import lzma
from pathlib import Path
import struct
import sys
import uuid
from verify_aloha import validate

MODULES = {
    'UniXNU': '9B665204-A133-47A2-9396-9E2B370A4E25',
    'UniXNUDxe': '29B950CF-586D-49EA-9D71-F88645CCDAF6',
    'UniXNURamDiskDxe': '75CA63AD-FBAE-4A06-92A0-F937C671251D',
    'DarwinBoot': '1B64AF87-8415-4B57-9B16-680D70913B9F',
}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def integer(buf, offset, size):
    require(offset>=0 and offset+size<=len(buf), 'truncated field')
    return int.from_bytes(buf[offset:offset+size],'little')

def files(fv):
    require(fv[40:44]==b'_FVH' and integer(fv,32,8)==len(fv),'FV length or signature')
    n=integer(fv,48,2)
    require(56<=n<=len(fv) and n%2==0,'FV header length')
    require(sum(struct.unpack_from(f'<{n//2}H',fv))%65536==0,'FV checksum')
    ext=integer(fv,52,2)
    if ext:
        n=ext+integer(fv,ext+16,4)
    pos=(n+7)&~7
    while pos+24<=len(fv):
        if fv[pos:pos+24]==b'\xff'*24:
            break
        size=integer(fv,pos+20,3)
        require(24<=size<=len(fv)-pos and size!=0xffffff,'FFS length')
        yield str(uuid.UUID(bytes_le=bytes(fv[pos:pos+16]))).upper(), fv[pos+24:pos+size]
        pos=(pos+size+7)&~7

def sections(body):
    pos=0
    while pos+4<=len(body):
        size=integer(body,pos,3)
        require(4<=size<=len(body)-pos and size!=0xffffff,'section length')
        yield body[pos+3], body[pos:pos+size]
        pos=(pos+size+3)&~3

def expand(fd):
    outer=dict(files(fd))
    packed=outer['9E21FD93-9C72-4C15-8C4B-E77F1DB2D792']
    section=dict(sections(packed))[2]
    require(section[4:20]==uuid.UUID('EE4E5898-3914-4259-9D6E-DC7BD79403CF').bytes_le,'compression GUID')
    stream=section[integer(section,20,2):]
    decoder=lzma.LZMADecompressor(format=lzma.FORMAT_ALONE,memlimit=128<<20)
    raw=decoder.decompress(stream,max_length=16<<20)
    require(decoder.eof and not decoder.unused_data,'invalid FV stream')
    return dict(sections(raw))[0x17][4:]

def verify_modules(fv, directory):
    entries=list(files(fv))
    result={}
    for name,guid in MODULES.items():
        body,=[body for key,body in entries if key==guid]
        pe,=[s[4:] for kind,s in sections(body) if kind==0x10]
        offset=integer(pe,60,4)
        require(pe[offset:offset+6]==b'PE\0\0\x64\xaa',name+' architecture')
        require(integer(pe,offset+24+68,2)==(10 if name=='UniXNU' else 11),name+' subsystem')
        require(pe==(directory/(name+'.efi')).read_bytes(),name+' content')
        result[name]=hashlib.sha256(pe).hexdigest()
    return result

if __name__=='__main__':
    uefi=Path(sys.argv[1])
    out=uefi/'Build/RaphaelMenu'
    release=out/'RELEASE_CLANGPDB'
    fd=(release/'FV/SM8150_EFI.fd').read_bytes()
    report=validate((out/'xiaomi-raphael.img').read_bytes(),fd,(uefi/'BootShim/BootShim.bin').read_bytes())
    fv=expand(fd)
    require(fv==(release/'FV/FVMAIN.Fv').read_bytes(),'compressed FV mismatch')
    report['modules']=verify_modules(fv,release/'AARCH64')
    report['kernel_included']=False
    report['menu_verified_on_device']=False
    Path('report').mkdir(exist_ok=True)
    Path('report/menu.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
