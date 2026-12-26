#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
repo=${VAYU_REPO:-/root/rap-build/sim105/research/vayu}
git -C "$repo" show 85e79278fd5a47598a3ab3fc67f373d87a5641c0:xnu/files/bsd/sys/vayu_cell_qmap.h > "$tmp/vayu_cell_qmap.h"
echo "057489ed0ccda66a78ce5673edfb38900073853caa7f1f69648f1b39bdcfd306  $tmp/vayu_cell_qmap.h" | sha256sum -c -
clang -std=c11 -O2 -Wall -Wextra -Werror -I"$tmp" "$here/replay.c" -o "$tmp/test"
"$tmp/test"
