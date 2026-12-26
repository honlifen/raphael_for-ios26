"""Validate the stock Aloha SM8150 image layout without booting it."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import zlib
from shim import verify

DTB_HASH = "5cc6d2f1b7fcd10ab8e36a31659be09cf349c1fdf6e6122d25f6eee243d334ae"
SHIM_HASH = "e735c65c6661888662823040e1b69e5293a7555e45932c401e7ad1ce7ae71ff0"

def digest(data):
    return hashlib.sha256(data).hexdigest()

def validate(image, fd, shim):
    if digest(shim) != SHIM_HASH:
        raise ValueError("Unexpected SM8150 BootShim")
    verify(shim, 0x9fc00000, 0x300000)
    if len(fd) != 0x300000 or b"_FVH" not in fd:
        raise ValueError("Invalid SM8150 FD")
    if len(image)<4096 or image[:8]!=b"ANDROID!":
        raise ValueError("Invalid Android boot header")
    size, _, ramdisk, _, second, _, _, page, version = struct.unpack_from("<9I", image, 8)
    # Aloha SM8150 emptyramdisk=true packs PythonLibs/emptyramdisk as one page.
    dummy = b"dummy\n"
    if (page, version, second) != (4096, 0, 0) or ramdisk not in (0, len(dummy)):
        raise ValueError("Unexpected boot layout")
    ramdisk_at = page + ((size + page - 1) // page) * page
    if len(image) != ramdisk_at + (page if ramdisk else 0):
        raise ValueError("Unexpected image length")
    if ramdisk and image[ramdisk_at:] != dummy.ljust(page, b"\0"):
        raise ValueError("Unexpected ramdisk or nonzero padding")
    gz=zlib.decompressobj(31)
    payload=gz.decompress(image[page:page+size], len(shim)+len(fd)+1)
    if not gz.eof or payload!=shim+fd:
        raise ValueError("BootShim or firmware mismatch")
    if digest(gz.unused_data)!=DTB_HASH:
        raise ValueError("raphael DTB missing or changed")
    return dict(boot_sha256=digest(image), image_bytes=len(image), fd_sha256=digest(fd),
                shim_sha256=SHIM_HASH, dtb_sha256=DTB_HASH, device="xiaomi-raphael",
                ramdisk_bytes=ramdisk, layout_verified=True, ios_included=False, boot_verified=False)

if __name__=="__main__":
    if len(sys.argv)!=4:
        sys.exit("Usage: python3 verify_aloha.py IMAGE FD SHIM")
    result=validate(*(Path(p).read_bytes() for p in sys.argv[1:]))
    Path("report").mkdir(exist_ok=True)
    Path("report/aloha.json").write_text(json.dumps(result,indent=2)+"\n")
    print(result)
