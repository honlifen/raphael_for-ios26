from pathlib import Path
import shutil,zlib
u=Path('../uefi/Platforms')
p=u/'SurfaceDuo1Pkg'
a=u/'AndromedaPkg'
sec=a/'RaphaelV36PrePi'
shutil.copytree('../payload/prepi/src',sec,dirs_exist_ok=True)
s=sec/'AArch64/ModuleEntryPoint.S'
s.write_text(s.read_text().replace('mov x19, x0','mov x19, x1'))
# Distinct from the FDT entry argument HOB. x1 is the source FD address.
guid='0x3461AE50,0xA537,0x4018,{0x9F,0xF1,0xDB,0x5C,0x31,0x2A,0x3B,0x8E}'
(Path(__file__).resolve().parent/"guid.txt").write_text(guid+"\n")
s=sec/'PrePi.c'
s.write_text(s.read_text().replace('0xDAEE82E6,0x8090,0x4E72,{0xBF,0xB9,0x78,0xC1,0x3C,0xD4,0xE3,0x59}',guid))
def variant(src,dst):
 dst.write_text(src.read_text().replace('RaphaelHandoff','RaphaelV36').replace('AndromedaPkg/PrePi/PeiUniCore.inf','AndromedaPkg/RaphaelV36PrePi/PeiUniCore.inf').replace('AndromedaPkg/Andromeda.dsc.inc','AndromedaPkg/RaphaelV36.dsc.inc'))
variant(a/'Andromeda.dsc.inc',a/'RaphaelV36.dsc.inc')
for ext in ['fdf','dsc']: variant(p/('RaphaelHandoff.'+ext),p/('RaphaelV36.'+ext))
d=p/'RaphaelV36Disk'
d.mkdir(exist_ok=True)
src=p/'RaphaelHandoffDisk'
shutil.copy(src/'UniXNURamDiskDxe.inf',d)
raw=Path('transport.fat').read_bytes()
assert len(raw)==32<<20
fat=Path('fallback.fat').read_bytes()
c=(src/'UniXNURamDiskDxe.c').read_text()
prefix=c[:c.index('// Read-only, sparse')]
init=''
for off in range(0,len(fat),512):
 b=fat[off:off+512].rstrip(b'\0')
 if b:
  prefix+=f'STATIC CONST UINT8 Sector{off}[] = {{'+','.join(map(str,b))+'};\n'
  init+=f'    CopyMem(mRamBase+{off},Sector{off},sizeof(Sector{off}));\n'
prefix+='STATIC EFI_GUID mTransportGuid={'+guid+'};\n'
prefix+='#define FULL_CRC 0x%08xU\n#define HEADER_CRC 0x%08xU\n'%(zlib.crc32(raw),zlib.crc32(raw[:512]))
prefix+=Path('publish.c').read_text().replace('/*fallback*/',init)
tail=c[c.index('  mMedia.MediaId ='):] if '  mMedia.MediaId =' in c else c[c.index('  mMedia.MediaId '):]
tail=tail.replace('if (EFI_ERROR (Status)) {\n    FreePool (mRamBase);','if (EFI_ERROR (Status) && !Valid) {\n    FreePool (mRamBase);')
assert '&& !Valid' in tail
(d/'UniXNURamDiskDxe.c').write_text(prefix+tail)
