#!/bin/bash
set -eo pipefail
root=$(cd .. && pwd)
source "$root/setup"
export WORKSPACE=$PWD
export PACKAGES_PATH="$PWD:$PWD/Platforms:$PWD/MU_BASECORE:$PWD/Common/MU:$PWD/Common/MU_OEM_SAMPLE:$PWD/Features/DFCI:$PWD/Features/CONFIG:$PWD/Binaries:$PWD/Silicon/QC/Sm8150:$root/unixnu/package:$root/unixnu/drivers/DarwinBoot"
export EDK_TOOLS_PATH=$PWD/MU_BASECORE/BaseTools
export EDK_TOOLS_BIN=$EDK_TOOLS_PATH/Bin/Mu-Basetools_extdep/Linux-ARM-64
export PATH="$EDK_TOOLS_PATH/BinWrappers/PosixLike:$EDK_TOOLS_BIN:$PATH"
export CLANG_BIN=/usr/bin/ PYTHON_COMMAND=python3 CONF_PATH=$PWD/Conf
build -p SurfaceDuo1Pkg/RaphaelV36.dsc -b RELEASE -t CLANGPDB -n 2 -a AARCH64 -y "$PWD/Build/RaphaelV36/REPORT.TXT" -Y FLASH -D ONE_CRYPTO_PATH="$PWD/MU_BASECORE/CryptoPkg/Binaries/onecrypto-bin_extdep" -D SHARED_CRYPTO_PATH="$PWD/MU_BASECORE/CryptoPkg/Binaries/edk2-basecrypto-driver-bin_extdep" -D BUILDID_STRING=Unknown -D MEMORY_PROTECTION=TRUE -D SHIP_MODE=FALSE -D TARGET_DEVICE=xiaomi-raphael -D FDT=raphael.dtb
