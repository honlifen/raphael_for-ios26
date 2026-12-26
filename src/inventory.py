"""Read-only inventory. Never store serial numbers, Android IDs or full dumps."""
import json
from pathlib import Path
import shutil
import subprocess

ADB = shutil.which("adb") or "/system/bin/tadb"
PARTS = "boot recovery dtbo vbmeta persist modemst1 modemst2 fsg userdata".split()

def run(*args, wait=15):
    return subprocess.check_output([ADB, *args], text=True, timeout=wait).strip()

def collect():
    rows = [s.split() for s in run("devices", "-l").splitlines()[1:] if s.strip()]
    if len(rows) != 1 or rows[0][1] != "device":
        raise SystemExit("请只连接一台已授权的 K20 Pro")
    serial = run("-d", "get-serialno")
    if not serial or serial != rows[0][0]:
        raise SystemExit("USB 设备不匹配")
    def shell(cmd):
        return run("-s", serial, "shell", cmd)
    if shell("getprop ro.product.device") != "raphael":
        raise SystemExit("设备代号不匹配")
    props = shell('for k in ro.product.device ro.product.model ro.board.platform ro.boot.hwc ro.build.fingerprint ro.boot.flash.locked ro.boot.verifiedbootstate ro.boot.slot_suffix; do echo "$k=$(getprop $k)"; done')
    result = dict(line.split("=", 1) for line in props.splitlines())
    result["soc_id"] = shell("cat /sys/devices/soc0/soc_id")
    if result["soc_id"] != "339" or result["ro.product.device"] != "raphael":
        raise SystemExit("目标不是预期的 raphael SM8150")
    result["revision"] = shell("cat /sys/devices/soc0/revision")
    result["memory"] = shell("grep MemTotal /proc/meminfo")
    features = shell("grep '^Features' /proc/cpuinfo").splitlines()
    result["cpu_flags"] = sorted(set(x.partition(':')[2].strip() for x in features))
    result["pac_exposed"] = bool(features) and all({"paca","pacg"} <= set(x.split()) for x in features)
    result["display"] = shell("wm size")
    result["inputs"] = shell("getevent -pl | grep 'name:'").splitlines()
    result["partitions"] = shell("ls /dev/block/by-name").split()
    result["blocks"] = {p:shell("readlink -f /dev/block/by-name/"+p) for p in PARTS if p in result["partitions"]}
    result["shell_uid"] = shell("id -u")
    result["su_visible"] = bool(shell("command -v su || true"))
    result["panel"] = shell("cat /sys/class/drm/card0-DSI-1/panel_info 2>/dev/null | grep -i 'panel_name' | head -1") or None
    result["ios26_status"] = "unverified" if result["pac_exposed"] else "native PAC requirement not demonstrated"
    return result

if __name__ == "__main__":
    data = collect()
    Path("report").mkdir(exist_ok=True)
    Path("report/device.json").write_text(json.dumps(data, indent=2)+"\n")
    print({k:data[k] for k in ("soc_id","revision","su_visible","pac_exposed","display","panel")})
