#!/usr/bin/env bash
set -euo pipefail
mkdir -p build report
clang --target=aarch64-pc-windows-msvc -std=c11 -Wall -Wextra -Werror -O2 -ffreestanding -fshort-wchar -fno-stack-protector -c display.c -o build/display.obj
lld-link /machine:arm64 /entry:efi_main /subsystem:efi_application /nodefaultlib /timestamp:0 /out:build/raphael-display.efi build/display.obj
llvm-readobj --file-headers build/raphael-display.efi > build/headers.txt
grep -q IMAGE_FILE_MACHINE_ARM64 build/headers.txt
grep -q IMAGE_SUBSYSTEM_EFI_APPLICATION build/headers.txt
sha256sum build/raphael-display.efi | tee report/display.sha256
