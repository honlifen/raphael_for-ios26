"""Verify the v7 test image, including sparse disk data and its menu marker."""
import hashlib, json, re, sys
from pathlib import Path
from verify_menu import validate, expand, verify_modules, require

def verify(uefi):
    out = uefi/'Build/RaphaelHandoff'
    rel = out/'RELEASE_CLANGPDB'
    src = uefi/'Platforms/SurfaceDuo1Pkg/RaphaelHandoffDisk'
    fd = (rel/'FV/SM8150_EFI.fd').read_bytes()
    image = (out/'xiaomi-raphael.img').read_bytes()
    report = validate(image, fd, (uefi/'BootShim/BootShim.bin').read_bytes())
    fv = expand(fd)
    require(fv == (rel/'FV/FVMAIN.Fv').read_bytes(), 'FV mismatch')
    report['modules'] = verify_modules(fv, rel/'AARCH64')
    pe = (rel/'AARCH64/UniXNURamDiskDxe.efi').read_bytes()
    disk = (src/'probe.fat').read_bytes()
    code = (src/'UniXNURamDiskDxe.c').read_text()
    restored = bytearray(1474560)
    for addr, values in re.findall(r'Sector(\d+)\[\] = \{([\d,]+)\}',code):
        data = bytes(map(int,values.split(',')))
        offset = int(addr)
        require(offset%512==0 and len(data)<=512 and offset<len(restored),'sector bounds')
        require(f'CopyMem (mRamBase + {addr}, Sector{addr}, sizeof (Sector{addr}));' in code, 'missing copy')
        restored[offset:offset+len(data)] = data
    require(restored==disk,'sparse volume mismatch')
    config = (src/'unixnu.toml').read_bytes()
    import tomllib
    cfg=tomllib.loads(config.decode())
    require(config in pe and config in disk and cfg['boot']['timeout']==12,'config')
    require(cfg['entry'][0]==dict(id='handoff',title='ARM64 handoff test',type='xnu',path='HAND.BIN',args='window-auto=0',initrd='TEST.RD'),'entry')
    for sample in ('HAND.BIN','HAND.BIN.adt','TEST.RD'):
        data=(uefi.parent/sample).read_bytes()
        require(data in disk, sample+' not in FAT')
        report[sample]=hashlib.sha256(data).hexdigest()
    app=(uefi.parent/'HAND.BIN').read_bytes()
    require(app[:8]==bytes.fromhex('cffaedfe0c000001') and app[12:16]==bytes.fromhex('02000000'),'ARM64 MH_EXECUTE')
    report.update(diagnostic_only=True,exits_boot_services=True,returns_to_menu_on_success=False,entry_observed=None)
    report.update(fat_sha256=hashlib.sha256(disk).hexdigest(), kernel_included=False,
                  fat_verified_on_device=False, config_path='EFI/UniXNU/unixnu.toml')
    return report

if __name__=='__main__':
    result=verify(Path(sys.argv[1]))
    Path('report/handoff.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['boot_sha256'])
