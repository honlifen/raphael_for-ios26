import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import inventory
import shim
import stock

class Checks(unittest.TestCase):
    def test_reject_bad_targets(self):
        for rows in ("", "a offline", "a unauthorized", "a device\nb device"):
            with patch("inventory.run",return_value="List of devices attached\n"+rows) as call:
                with self.assertRaises(SystemExit):
                    inventory.collect()
                self.assertEqual(call.call_count,1)
        with patch("inventory.run",side_effect=["header\na device","a","manet"]):
            with self.assertRaises(SystemExit):
                inventory.collect()

    def test_bad_boot(self):
        with self.assertRaises(ValueError):
            list(stock.dtbs(bytes(4096)))

    def test_bad_overlay(self):
        data=struct.pack(">8I",0xd7b7ab1e,64,32,32,1,32,4096,0)+bytes(32)
        with self.assertRaises(ValueError):
            list(stock.overlays(data))

    def test_shim(self):
        shim.verify(Path("build/BootShim.bin").read_bytes(),0x9fc00000,0x300000)
        with self.assertRaises(ValueError):
            shim.verify(bytes(64),0,0)

    def test_backup(self):
        # Replace the transport and private directory before running the script.
        script=Path("phone.sh").read_text()
        script='''set -euo pipefail
umask 077
base="$PWD/private"
adb(){
 case "$*" in
    devices) printf "List of devices attached\\nmock device\\n" ;;
    "-d get-serialno") echo mock ;;
    *ro.product.device) echo raphael ;;
    *soc_id) echo 339 ;;
    *"id -u"*) echo "${TEST_UID}" ;;
    *blockdev*) echo 4 ;;
    *"shell -T"*) printf test ;;
    *sha256sum*) printf "%s" "$SOURCE" | sha256sum ;;
    *fingerprint*|*"ls -l"*) echo metadata ;;
    *) exit 90 ;;
 esac
}
''' + script[script.index('if [[ ${1:-} == fastboot'):]
        for uid,content in (("2000","test"),("0","fail"),("0","test")):
            with tempfile.TemporaryDirectory() as tmp:
                run=subprocess.run(["bash","-c",script,"mock","backup"],cwd=tmp,
                    env=dict(os.environ,TEST_UID=uid,SOURCE=content),capture_output=True)
                manifests=list(Path(tmp).glob("private/*/SHA256SUMS"))
                if uid=="0" and content=="test":
                    self.assertEqual(run.returncode,0,run.stderr)
                    expected = {"modemst1.img", "modemst2.img", "fsg.img", "fsc.img", "persist.img", "persistbak.img"}
                    self.assertEqual({f.name for f in manifests[0].parent.glob("*.img")}, expected)
                    self.assertCountEqual([line.split()[1] for line in manifests[0].read_text().splitlines()], expected)
                else:
                    self.assertNotEqual(run.returncode,0)
                    self.assertFalse(manifests)
