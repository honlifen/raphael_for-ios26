"""Verify the v6 test image, including sparse disk data and its menu marker."""
import hashlib, json, re, sys
from pathlib import Path
from verify_menu import validate, expand, verify_modules, require

def verify(uefi):
    out = uefi/'Build/RaphaelPlatform'
    rel = out/'RELEASE_CLANGPDB'
    src = uefi/'Platforms/SurfaceDuo1Pkg/RaphaelPlatformDisk'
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
    require(config in pe and config in disk and b'Platform check' in config,'menu marker')
    app = (uefi.parent/'PLAT.EFI').read_bytes()
    require(b'path = "PLAT.EFI"' in config and b'type = "efi"' in config,'EFI config')
    require(app in disk and len(app)>512,'missing application')
    offset=int.from_bytes(app[60:64],'little')
    require(app[:2]==b'MZ' and app[offset:offset+6]==b'PE\0\0\x64\xaa','ARM64 PE')
    require(app[offset+92:offset+94]==b'\x0a\x00','EFI subsystem')
    require(b'RAPHAEL V6 / ADT OK' in app,'EFI marker')
    tree = (uefi.parent/'probe.adt').read_bytes()
    require(tree in app and b'xiaomi,raphael' in tree,'diagnostic ADT missing')
    report.update(adt_sha256=hashlib.sha256(tree).hexdigest(), adt_diagnostic_only=True, kernel_handoff=False)
    report.update(efi_sha256=hashlib.sha256(app).hexdigest(), efi_started_on_device=None)
    report.update(fat_sha256=hashlib.sha256(disk).hexdigest(), kernel_included=False,
                  fat_verified_on_device=False, config_path='EFI/UniXNU/unixnu.toml')
    return report

if __name__=='__main__':
    result=verify(Path(sys.argv[1]))
    Path('report/platform.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['boot_sha256'])
