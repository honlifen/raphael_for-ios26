#!/bin/sh
# V101-STABLE boot.img: reuse the verified V56 image (no kernel/GPU changes in this release).
set -e
SRC=/sdcard/Music/raphael26/build/raphael-v56-entry.img
DST=/sdcard/Music/raphael26/release/V101-STABLE/boot.img
WANT=cc18e2856039a35060b4b389c9f55ddb388b0c9a6f9c97cdcbf4509c48e5c87d
GOT=$(sha256sum "$SRC" | cut -d' ' -f1)
[ "$GOT" = "$WANT" ] || { echo "source boot image sha mismatch: $GOT"; exit 1; }
cp "$SRC" "$DST"
sha256sum "$DST"
