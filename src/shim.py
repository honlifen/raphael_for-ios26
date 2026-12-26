"""Build the unmodified SM8150 Aloha shim for offline verification only."""
from pathlib import Path
import hashlib
import json
import struct
import subprocess
import github_source

REV = "0b79812897177e9fdd1fb8cb02f05f5338322541"

def fetch(path, expected):
    data = github_source.fetch("Project-Aloha/mu_aloha_platforms", REV, path)
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("source changed: "+path)
    return data

def verify(data, base, size):
    if data[56:60]!=b"ARM\x64" or struct.unpack_from("<QQ",data,8)!=(base,size):
        raise ValueError("bad SM8150 shim header")

if __name__=="__main__":
    cfg=json.loads(fetch("build_cfg/sm8150.json","50e6b6b6744a7a9176b1a98fc4f8e1892ae6155e290a6fa19f45b5a8d169b1ba"))
    base,size=[int(cfg["bootshim"][k],0) for k in ("UEFI_BASE","UEFI_SIZE")]
    Path("build").mkdir(exist_ok=True)
    Path("report").mkdir(exist_ok=True)
    Path("build/BootShim.S").write_bytes(fetch("BootShim/BootShim.S","07b63d309a2ab576006d4da239b6264ca1ab2b5ed7ac735aa5b164e8838f9ee7"))
    subprocess.run(["clang","--target=aarch64-linux-gnu","-c","build/BootShim.S","-o","build/BootShim.o",
                    f"-DUEFI_BASE={base:#x}",f"-DUEFI_SIZE={size:#x}"],check=True)
    subprocess.run(["llvm-objcopy","-O","binary","build/BootShim.o","build/BootShim.bin"],check=True)
    data=Path("build/BootShim.bin").read_bytes()
    verify(data,base,size)
    report=dict(cfg["bootshim"],sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),bootable=False)
    Path("report/shim.json").write_text(json.dumps(report,indent=2)+"\n")
    print(report)
