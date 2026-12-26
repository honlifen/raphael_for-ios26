# 项目清理审计（2026-12-25 16:50）
用户确认：之前的镜像可以删除。

## 保留（必须，不能删）
| 文件 | 大小 | 说明 |
|---|---:|---|
| build/root-v31j.simg | 20,152,497,028 | A 底卷；所有 v101c 重建的根卷来源 / 三方差分 A |
| build/v101c-userdata.simg | 20,324,610,972 | 当前使用的 v101c userdata（C 参考） |
| build/raphael-v101c-entry.img | 11,165,696 | 当前 v101c boot（sha 9a01d69c…） |
| build/v101c-fallback-small.simg | 172,113,972 | 当前 v101c 配套 fallback（c8d7365b…） |
| build/twrp-3.7.1_12-1-raphael.img | 67,108,864 | 官方 TWRP（只读预检参考，留） |
| rocollect/ | 42M | 新做的采集 boot/源码（本轮成果，留） |
| report/ | 872K | 所有报告/数据，留 |

## 删（旧的被取代镜像；共 21,048,989,572 B ≈ 21.05 GB）
### 旧整包 —— 最大头
- release/V101-STABLE/userdata.simg 20,324,610,984 B  (sha 2055af14…，V101 已被证伪/被 v101b 取代)
### 旧 boot / fallback（重复副本）
- release/V101-STABLE/boot.img 11,161,600 (sha cc18e285…，= v56 boot)
- release/V101-ROLLBACK/boot.img 11,161,600 (同 sha 副本)
- build/raphael-v56-entry.img 11,161,600 (同 sha，v56 旧 boot)
- build/v101-fallback-small.simg 172,113,972 (sha 0bb47cbe…，v101 旧 fallback)
- release/V101-ROLLBACK/v101-fallback-small.simg 172,113,972 (同 sha 副本)
- build/v101b-fallback-small.simg 172,113,972 (v101b 旧 fallback)
- build/wallpaper-union-restore-v2.simg 172,257,332 (v96 旧 wallpaper restore)
### 旧的实验 simg（v96-v100 图标诊断/壁纸，~1.7MB 全部）
- build/v96-restore.simg, v97-icondump.simg, v98-icondump.simg, v99-icondump-fixed.simg, v100-icondump.simg
- build/v97-icon-diag.simg, v98-icon-trace.simg, v100-icon-trace.simg
- build/v99-tuagents-rollback.simg, v99-tuagents-sysmem.simg
- build/wallpaper-final-v1.simg, wallpaper-final-v1-STABLE-v89.simg,
  wallpaper-upstream-baseline-v1-rollback.simg, wallpaper-upstream-baseline-v2-STABLE-v88.simg,
  wallpaper-upstream-baseline-v1-STABLE-v78.simg

## 未删的日志/文档
- report 里 .log/.txt/.json 全为小文件（<40K），保留供 audit。
- `report/v101-userdata-rebuild.log` 305B 留。

## 其他重复确认
sha 证明：v56 entry == STABLE/boot == ROLLBACK/boot (cc18e285…)；build/v101-fallback == ROLLBACK/v101-fallback (0bb47cbe…) → 同文件多份。

## 第二轮：/root/rap-build 构建区审计（用户补充清单）
/root/rap-build 原 60G -> 55G (删掉 ~4.9G)。
- 已删：52 个旧版本目录 v9..v58img（除 v31、v31j、v101cimg）约 4.8G；顶楼 *.log/*.deb/*.status 87 个约 0.1G
- 保留核心：v31 (21G, 含 v31/root.hfs 28GiB 原始+ catalog), v31j 94M (catalog), v101cimg 113M (当前 boot 生成),
  gpu-audit 9.0G (xnu-final/stable.bin/manifest/dyldcache), uefi 7.4G, ios26-offline 10G, xnu-work 1.9G,
  xnu-source 1.1G, llvm-58... 2.2G, llvm-out 1.2G, llvm-local 0.17G, community 1.3G, refs2 1.4G, 等
- 未动：gpu-audit 内旧实验 simg（gpu-fix*.simg/tailfix/overlay 等）、dyldcache（符号化用）——如要可再审
- df: 52G -> 57G free
