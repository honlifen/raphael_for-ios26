"""Offline comparison of the CN V12.5.6.0 ROM and Aloha, never writes to USB."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from xml.etree import ElementTree

VERSION = "V12.5.6.0.RFKCNXM"

def require(ok, message):
    if not ok:
        raise ValueError(message)

def dtbs(boot):
    require(boot[:8] == b"ANDROID!", "bad boot magic")
    length, page, version = struct.unpack_from("<I24xII", boot, 8)
    require(version == 1 and page == 4096 and page+length <= len(boot), "unexpected boot layout")
    kernel = boot[page:page+length]
    offset = 0
    while (offset := kernel.find(b"\xd0\x0d\xfe\xed", offset)) >= 0:
        size = struct.unpack_from(">I", kernel, offset+4)[0]
        require(40 <= size <= len(kernel)-offset, "bad DTB length")
        yield kernel[offset:offset+size]
        offset += size

def overlays(data):
    magic, total, header, stride, count, start = struct.unpack_from(">6I", data)
    require(magic == 0xd7b7ab1e and 32 <= header <= start and stride >= 32
            and start+stride*count <= total <= len(data), "bad DTBO header")
    for i in range(count):
        size, pos = struct.unpack_from(">II", data, start+i*stride)
        require(pos >= start+stride*count and 40 <= size <= total-pos
                and struct.unpack_from(">II", data, pos) == (0xd00dfeed, size), "bad DTBO entry")
        yield data[pos:pos+size]

def prop(file, name, fmt="x"):
    return subprocess.check_output(["fdtget","-t",fmt,file,"/",name], text=True).strip()

def choose(folder, blobs, key, value):
    matches = []
    for i, blob in enumerate(blobs):
        path = folder / (key+str(i))
        path.write_bytes(blob)
        if key in subprocess.check_output(["fdtget","-p",path,"/"],text=True).split() and prop(path,key) == value:
            matches.append((i,path))
    require(len(matches)==1, f"expected one match for {key}={value}")
    return matches[0]

def compare(rom):
    info = json.loads(Path("report/device.json").read_text())
    require(info["ro.product.device"]=="raphael" and info["ro.boot.hwc"]=="CN"
            and "/"+VERSION+":" in info["ro.build.fingerprint"]
            and info["soc_id"]=="339" and info["revision"].startswith("2."), "ROM/device mismatch")
    require(VERSION in rom.name and rom.name.startswith("raphael_images_"),"wrong ROM")
    images = rom/"images"
    hashes = {d.get("name"):d.text for d in ElementTree.parse(rom/"md5sum.xml").iter("digest")}
    result = {"version":VERSION, "files":{}, "restore_tested":False, "backup_verified":False}
    for name in ("boot.img","recovery.img","dtbo.img","vbmeta.img"):
        with (images/name).open("rb") as f:
            require(hashlib.file_digest(f,"md5").hexdigest()==hashes[name], name+" MD5 mismatch")
            f.seek(0)
            result["files"][name] = hashlib.file_digest(f,"sha256").hexdigest()
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        a, base = choose(folder,dtbs((images/"boot.img").read_bytes()),"qcom,msm-id","153 20000")
        b, ov = choose(folder,overlays((images/"dtbo.img").read_bytes()),"qcom,board-id","28 0")
        require(prop(ov,"model","s")=="RAPHAEL","unexpected overlay")
        merged = folder/"merged"
        subprocess.run(["fdtoverlay","-i",base,"-o",merged,ov],check=True)
        aloha = Path("build/aloha.dtb")
        require(hashlib.sha256(aloha.read_bytes()).hexdigest()==json.loads(Path("report/check.json").read_text())["sha256"],"changed Aloha DTB")
        require(prop(aloha,"qcom,msm-id")==prop(merged,"qcom,msm-id") and
                prop(aloha,"qcom,board-id")==prop(ov,"qcom,board-id") and
                prop(aloha,"model","s")=="RAPHAEL","DT mismatch")
        result.update(base_index=a, overlay_index=b, soc="0x153 0x20000", overlay_board="0x28 0",
                      merged_root_board=prop(merged,"qcom,board-id"), overlay_applied=True,
                      identical_to_aloha=merged.read_bytes()==aloha.read_bytes())
    return result

if __name__=="__main__":
    if len(sys.argv)>1:
        rom = Path(sys.argv[1])
    else:
        raise SystemExit("Usage: stock.py PATH_TO_EXTRACTED_ROM")
    result = compare(rom)
    Path("report/stock.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
