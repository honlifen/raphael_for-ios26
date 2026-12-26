"""Offline Raphael IPA PIL layout check. No device I/O or firmware output."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys

BASE = 0x98f00000
SIZE = 0x10000
PROFILE = ((0x3000, 0x1e08000, 0, 0x5650, 0x6000),
           (0x9000, 0x1e5e000, 0x6000, 0x80, 0x80),
           (0xa000, 0x1e5e080, 0x6080, 0x140, 0x140))
FWS = 'ae647d73c1d60353f27df5967e4c59c6bf4a7ec9aa23aebe6b96219ade15db8d'
MDT = 'c9d41bc5de4a376ffe08bb4a225e885c096750d1038ced32930778c26e7e93fd'


def require(valid, reason):
    if not valid:
        raise ValueError(reason)


def check_tree(dtb):
    def prop(node, name, kind='x'):
        return subprocess.check_output(
            ['fdtget', '-t', kind, str(dtb), node, name], text=True).strip()

    fw = '/soc/qcom,ipa_fws'
    region = '/reserved-memory/pil_ipa_fw_region@98f00000'
    require(prop(fw, 'qcom,firmware-name', 's') == 'ipa_fws' and
            prop(fw, 'compatible', 's') == 'qcom,pil-tz-generic' and
            prop(fw, 'qcom,pas-id') == 'f', 'PIL target')
    handle = prop(region, 'phandle')
    require(handle not in ('', '0', 'ffffffff') and
            handle == prop(fw, 'memory-region'), 'memory reference')
    require(prop(region, 'no-map') == '' and
            prop(region, 'reg').split() == ['0', '98f00000', '0', '10000'],
            'unexpected memory layout')


def layout(image, metadata):
    require(len(image) == 0xa140 and image[:7] == b'\x7fELF\x01\x01\x01',
            'expected full ELF32 LE ipa_fws')
    require(struct.unpack_from('<HHI', image, 16) == (2, 164, 1) and
            struct.unpack_from('<I', image, 28)[0] == 52 and
            struct.unpack_from('<HHH', image, 40) == (52, 32, 5), 'ELF header')
    rows = list(struct.iter_unpack('<8I', image[52:212]))
    require(rows[:2] == [(0, 0, 0, 0, 212, 0, 0x7000000, 0),
                         (0, 4096, 0x7000, 0x7000, 6808, 8192, 0x2200000, 4096)],
            'metadata headers')
    require(metadata == image[:212] + image[4096:4096 + 6808], 'MDT mismatch')
    scratch = bytearray(SIZE)
    end = 0
    for row, expected in zip(rows[2:], PROFILE):
        tag, offset, addr, dest, length, size, flags, align = row
        require(tag == 1 and flags == 0x8000007 and align == 4096,
                'expected relocatable PT_LOAD')
        require(0 < length <= size and offset + length <= len(image) and
                end <= dest and dest + size <= SIZE, 'segment bounds')
        require(row[1:6] == expected, 'unexpected firmware layout')
        scratch[dest:dest + length] = image[offset:offset + length]
        end = dest + size
    return end, scratch


def verify(dtb, directory):
    check_tree(dtb)
    image = (directory / 'ipa_fws.elf').read_bytes()
    metadata = (directory / 'ipa_fws.mdt').read_bytes()
    end, scratch = layout(image, metadata)
    require(hashlib.sha256(image).hexdigest() == FWS and
            hashlib.sha256(metadata).hexdigest() == MDT, 'unknown vendor files')
    return dict(offline_only=True, pas_id=15, base=hex(BASE), reserved=SIZE,
                segment_span=end, rounded_4k=(end + 4095) & ~4095,
                zero_padded_64k_sha256=hashlib.sha256(scratch).hexdigest(),
                elf_sha256=FWS, mdt_sha256=MDT, ipa_uc_included=False)


if __name__ == '__main__':
    print(json.dumps(verify(Path(sys.argv[1]), Path(sys.argv[2])), indent=4))
