#!/usr/bin/env bash
set -euo pipefail
umask 077
src=$(cd "$(dirname "$0")" && pwd)
export RAPHAEL_AUDIT=$(cd "${RAPHAEL_AUDIT:?Set RAPHAEL_AUDIT to the trusted XNU build workspace}" && pwd)
base="$RAPHAEL_AUDIT/xnu-final"
work=$(mktemp -d "${TMPDIR:-/tmp}/v101c-flicker-check.XXXXXXXX")
printf 'Offline check directory %s\n' "$work"
cd "$work"
mkdir build report xnu
(cd "$base" && sha256sum -c "$src/baseline.sha256")
cp -a "$base/." xnu/
if [[ -f xnu/.git ]]; then mv xnu/.git build/source-git-pointer.txt; fi
patch --batch --fuzz=0 -p1 -d xnu < "$src/capture.patch"
python3 -B "$src/compile.py" >report/compile.log 2>&1 || { tail -40 report/compile.log; exit 1; }
llvm-readobj --file-headers build/*.o build/*.cpo >report/headers.txt
[[ $(grep -c "^Format: Mach-O arm64$" report/headers.txt) == 3 ]]
llvm-nm build/*.o build/*.cpo >report/symbols.txt
for sym in sweet_gpu_present sweet_cap_arm sweet_cap_disarm sweet_cap_data; do
    grep -q " T _${sym}$" report/symbols.txt
    grep -q " U _${sym}$" report/symbols.txt
done
python3 -B "$src/replay.py"
python3 -B "$src/analyze.py" build/synthetic.rfc report/synthetic
python3 -B -m unittest discover -v -s "$src" 2>&1 | tee report/tests.log
sha256sum build/*.o build/*.cpo build/synthetic.rfc >report/SHA256SUMS
