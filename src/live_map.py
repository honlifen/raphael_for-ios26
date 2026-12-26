"""Read only the live hardware map. Keep the raw DTB in anonymous RAM."""
import json
import os
from pathlib import Path
import struct
import subprocess
import inventory

FD = (0x9fc00000, 0x300000)
SPLASH = (0x9c000000, 0x2400000)

def ranges(cells):
    if not cells or len(cells)%4:
        raise ValueError("expected 64-bit address/size pairs")
    for i in range(0,len(cells),4):
        a,b,c,d=cells[i:i+4]
        yield (a<<32|b, c<<32|d)

def overlap(a,b):
    return a[0]<b[0]+b[1] and b[0]<a[0]+a[1]

def check(mem, reserved):
    addr,size=FD
    if not any(start<=addr and addr+size<=start+n for start,n in mem):
        raise ValueError("UEFI outside memory")
    if not any(name.startswith("cont_splash_region@") and region==SPLASH for name,region in reserved):
        raise ValueError("display reservation mismatch")
    for name,region in reserved:
        if overlap(FD,region):
            raise ValueError("UEFI overlaps "+name)

def read_map(blob):
    if len(blob)<40 or struct.unpack_from(">II",blob)!=(0xd00dfeed,len(blob)):
        raise ValueError("truncated DTB")
    with os.fdopen(os.memfd_create("raphael-fdt"),"wb") as f:
        f.write(blob)
        f.flush()
        def get(path,prop=None):
            args=["-t","x"] if prop else ["-l"]
            args.extend([f"/proc/self/fd/{f.fileno()}",path])
            if prop:
                args.append(prop)
            raw=subprocess.check_output(["fdtget",*args],pass_fds=(f.fileno(),),text=True)
            return [int(s,16) for s in raw.split()] if prop else raw.split()
        if get("/","qcom,board-id")!=[40,0] or get("/","qcom,msm-id")!=[339,0x20000]:
            raise ValueError("unexpected board")
        for node in ("/","/reserved-memory"):
            for key in ("#address-cells","#size-cells"):
                if get(node,key)!=[2]:
                    raise ValueError("unexpected address format")
        mem=list(ranges(get("/memory","reg")))
        reserved=[]
        dynamic=[]
        for name in get("/reserved-memory"):
            path="/reserved-memory/"+name
            props=subprocess.check_output(["fdtget","-p",f"/proc/self/fd/{f.fileno()}",path],
                                          pass_fds=(f.fileno(),),text=True).split()
            if "reg" in props:
                reserved.extend((name,reg) for reg in ranges(get(path,"reg")))
            else:
                dynamic.append(name)
        check(mem,reserved)
        return dict(board="0x28",soc="0x153",fd_range=list(map(hex,FD)),display_range=list(map(hex,SPLASH)),
                    fixed_reservations=len(reserved),unresolved_nodes=len(dynamic),
                    fd_in_ram=True,fd_fixed_overlap=False,boot_verified=False)

if __name__=="__main__":
    info=inventory.collect()
    serial=inventory.run("-d","get-serialno")
    if inventory.run("-s",serial,"shell","getprop ro.product.device")!="raphael":
        raise SystemExit("unexpected device")
    raw=subprocess.check_output([inventory.ADB,"-s",serial,"shell","-T","su -c 'cat /sys/firmware/fdt'"],timeout=20)
    data=read_map(raw)
    panel=inventory.run("-s",serial,"shell","su -c 'cat /sys/class/drm/card0-DSI-1/panel_info'")
    data.update(panel=panel.splitlines()[0],resolution=info["display"],pac_exposed=info["pac_exposed"])
    Path("report").mkdir(exist_ok=True)
    Path("report/live-map.json").write_text(json.dumps(data,indent=2)+"\n")
    print(data)
