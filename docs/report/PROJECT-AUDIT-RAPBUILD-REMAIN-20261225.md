# /root/rap-build 剩余项审计（2026-12-25 17:20，未删除）
上一轮删掉了 v9–v58 与 log/deb。这一批是**保留的核心**，不是旧版本。总计 55G。

## 核心构建资产（不可删）
| 项 | 大小 | 用途 |
|---|---:|---|
| v31 | 21.0G | 含 v31/root.hfs 30,064,771,072B（28GiB 原始根卷）+ catalog |
| ios26-offline | 10.0G | iOS 26 离线参考/摘录 |
| gpu-audit | 9.0G | xnu-final、stable.bin、manifest、dyldcache |
| uefi | 7.4G | UEFI 源码+Build |
| llvm-58c46… | 2.2G | LLVM 源码/构建源（clang24 用） |
| xnu-work | 1.9G | xnu git worktree（xnu-final 来源） |
| refs2 | 1.4G | 参考仓库组 |
| community | 1.3G | UniXNU 等参考快照 |
| llvm-out | 1.2G | LLVM 构建产物 |
| xnu-source | 1.1G | 早期 xnu 源码树（参考） |
| host | 378M | host 工具 |
| aea | 318M | AEA 解密工具（含 fcs-key.bin，敏感） |
| llvm-src.tar.gz | 281M | LLVM 源码包（已解压） |
| llvm-local | 175M | 本机 clang-24 |
| reference26 | 138M | 参考头 |
| env | 133M | python venv |
| v101cimg | 118M | 当前 v101c boot 打包目录 |
| v31j | 94M | v31j catalog（A 差分的 catalog） |
| darwin | 64M | darwin toolchain |
| emutest | 53M | unicorn |
| transport | 51M | transport 构建 |
| k90 | 45M | K90 参考克隆 |
| payload | 35M | RAP.BIN 等 |
| unixnu | 22M | unixnu repo |
| zeta-ref 3.1M, unixnu-ios26-ref 4.4M, libsparse-aosp .5M, loader-conf .2M, adt 等 | 小 | 参考/验证 |

## 小脚本/工具（约 top-level 0.3MB，全部零散；别删）
`*.sh *.py *.c *.EFI *.BIN *.adt *.headers *.fat *.o *.host ...` 为早期 phase 构建脚本/产物（chain/loader/macho/platform/probe 阶段），仅文档/复现已极少需要，但小，不影响空间。
`PROGRESS.md`(0.3M), `AGENTS.md`, HANDOFF md 等保留。

## 可删候选（只是候选，未动）
- `llvm-src.tar.gz` 281M（已解压，重复）
- `llvm-checkout` 32M + `llvm-patch-check` 1.3M（旧 LLVM check 中间）
- 其余大件全是正常重建/参考资产，不建议删（要重建 xnu/UEFI 需要）
合计约 0.31G。
