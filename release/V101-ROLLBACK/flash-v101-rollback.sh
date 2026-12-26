#!/system/bin/sh
# V101 rollback: boot = V56 entry image, userdata = V101 recovery small layer
# Run from a host with adb root shell or from a terminal that has /system/bin/fastboot.
set -e
FASTBOOT="${FASTBOOT:-/system/bin/fastboot}"
EXPECT_SHA="25a65d9b96878f84c01689a637b431b6de02c9fdb94f31348c1c6f5cff8571d9"
here="$(dirname "$0")"
actual_sha="$(sha256sum "$FASTBOOT" | awk '{print $1}')"
[ "$actual_sha" = "$EXPECT_SHA" ] || { echo "fastboot sha mismatch: $actual_sha"; exit 1; }
"$FASTBOOT" getvar product 2>&1 | grep -q raphael || { echo "not raphael"; exit 1; }
"$FASTBOOT" getvar unlocked 2>&1 | grep -q yes || { echo "not unlocked"; exit 1; }
sha256sum -c "$here/SHA256SUMS"
"$FASTBOOT" flash boot "$here/boot.img"
"$FASTBOOT" flash userdata "$here/v101-fallback-small.simg"
"$FASTBOOT" reboot
