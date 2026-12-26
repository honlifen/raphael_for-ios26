#!/bin/sh
# V101B-CANDIDATE flash script.
# Pins the verified fastboot binary and the verified -S split size so that the
# LAST sparse session is byte-for-byte identical to the proven-good small layer
# (DONT_CARE x 0x800000 + RAW x 42020 blocks, sha256 8910d756...).
#
#   session layout at -S 667306064 (verified with real AOSP libsparse):
#     32 sessions; last one: raw=1 fill=0 dc=1 first_data=0x800000 blob complete
#     transmitted bytes = 172,113,972 == build/v101b-fallback-small.simg (byte-identical)
#
# WITHOUT -S the image splits at max-download-size (0x30000000) into 26 sessions and the
# last session carries 404 HFS chunks + a 4 GiB middle skip + the blob (NOT the proven layout).
set -e

FASTBOOT=${FASTBOOT:-/system/bin/fastboot}
# verified binary: fastboot version 35.0.2-OS4.0.3.0.XNMCNXM
EXPECT_FASTBOOT_SHA=25a65d9b96878f84c01689a637b431b6de02c9fdb94f31348c1c6f5cff8571d9
SPLIT=667306064
BOOT=/sdcard/Music/raphael26/build/raphael-v56-entry.img
UD=/sdcard/Music/raphael26/build/v101b-userdata.simg
SERIAL=${SERIAL:?set SERIAL to the target device serial}

echo "== preflight =="
got=$(sha256sum "$FASTBOOT" | cut -d' ' -f1)
[ "$got" = "$EXPECT_FASTBOOT_SHA" ] || { echo "fastboot sha mismatch: $got (want $EXPECT_FASTBOOT_SHA)"; exit 1; }
echo "fastboot ok: $got"
"$FASTBOOT" --version | head -1
"$FASTBOOT" devices
"$FASTBOOT" -s "$SERIAL" getvar product
"$FASTBOOT" -s "$SERIAL" getvar unlocked
"$FASTBOOT" -s "$SERIAL" getvar max-download-size || true
"$FASTBOOT" -s "$SERIAL" getvar partition-size:userdata || true
[ "$("$FASTBOOT" -s "$SERIAL" getvar product 2>&1 | head -1)" = "product: raphael" ] || { echo "not raphael"; exit 1; }

echo "== flash boot =="
"$FASTBOOT" -s "$SERIAL" flash boot "$BOOT"

echo "== flash userdata with pinned split size (-S $SPLIT) =="
"$FASTBOOT" -s "$SERIAL" -S "$SPLIT" flash userdata "$UD"

echo "== reboot =="
"$FASTBOOT" -s "$SERIAL" reboot
echo "done. First boot must print:"
echo "  SWEET BLOB: block 0x800000 size 172113920 entries 271 hash f611e969cf4b2a44"
echo "  SWEET BLOB: done entries 271 ... errs 0"
