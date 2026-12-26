#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
lib=/root/rap-build/community/ios26-hot/hot-upstream/phone/cellular
sdk=/root/rap-sdks/iPhoneOS16.5.sdk
clang -std=c11 -DHOST_TEST -Wall -Wextra -Werror "$here/ims_status.c" -o test_ims
./test_ims
clang -std=gnu11 -Wall -Wextra -Werror -I"$lib" "$here/test_ims_transport.c" -o test_ims_transport
./test_ims_transport
clang -target arm64-apple-ios16.0 -isysroot "$sdk" -fuse-ld=/usr/bin/ld64.lld-18 -O2 \
    -I"$lib" "$here/ims_status.c" "$lib/qmi_cellular.c" -Wl,-platform_version,ios,16.0,16.5,-dead_strip,-adhoc_codesign -o ims_status
llvm-readobj --file-headers ims_status |grep 'Mach-O arm64'
llvm-nm ims_status |grep ' T _qmi_request'
if llvm-nm ims_status |grep -E '_qmi_(voice_dial|wds_test_session|dms_set_operating_mode)'; then exit 1; fi
sha256sum ims_status
