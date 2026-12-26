#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
src="$here/ipa_streams.c"
sdk=/root/rap-sdks/iPhoneOS16.5.sdk
clang -DHOST_TEST -std=c11 -Wall -Wextra -Werror "$src" -o test_streams
./test_streams
clang -target arm64-apple-ios16.0 -isysroot "$sdk" -fuse-ld=/usr/bin/ld64.lld-18 -O2 \
    -Wall -Wextra -Werror "$src" -Wl,-platform_version,ios,16.0,16.5,-dead_strip,-adhoc_codesign -o ipa_streams
llvm-readobj --file-headers ipa_streams | grep 'Mach-O arm64'
llvm-nm -u ipa_streams
if llvm-nm -u ipa_streams |grep -E '_(ioctl|pwrite|mmap|write|socket|system|execve)$'; then exit 1; fi
sha256sum ipa_streams
