# 项目完整审计与分类清单（2026-12-25 17:00）

**状态：只出清单，未做任何移动/删除。**

## 0. 总量

- build/ : 5 files, 40727.5 MB
- release/ : 29 files, 0.2 MB
- report/ : 147 files, 0.5 MB
- rocollect/ : 17 files, 43.2 MB
- .github/ : 4 files, 0.0 MB
- ci/ : 1 files, 0.0 MB
- inputs/ : 0 files, 0.0 MB
- __pycache__/ : 10 files, 0.1 MB
- 根目录文件: 43 个

## 1. 源码 → 建议放 `src/`（19 个，~60KB）
```
build-display.sh
check.py
display.c
inventory.py
live_map.py
phone.sh
shim.py
stock.py
test_aloha.py
test_menu.py
test_raphael.py
verify_aloha.py
verify_chain.py
verify_handoff.py
verify_loader.py
verify_macho.py
verify_menu.py
verify_platform.py
verify_probe.py
```
- 说明: inventory.py/check.py/stock.py/shim.py/live_map.py = 设备/镜像基础工具；verify_*.py (8)=校验；test_*.py (3)=单测；build-display.sh, phone.sh, display.c

## 2. 文档 → 建议放 `docs/`
### 2.1 根目录 23 个 md → docs/handoff/
```
AGENTS.md
CHAIN-v3.md
CODEX-HANDOFF-20261221.md
CODEX-HANDOFF-20261222-V40.md
CODEX-HANDOFF-20261222-V41.md
CODEX-HANDOFF-20261222.md
CODEX-HANDOFF-V27.md
CPU-v12.md
DSH-HANDOFF-20261222-V54.md
DSH-HANDOFF-20261223-GPU.md
DSH-HANDOFF.md
ENTRY-v9.md
FLASH-PACKAGE-20261223.md
HANDOFF-v7.md
IOS26-OFFLINE.md
LOADER-v4.md
MACHO-v5.md
MMU-v10.md
PLAT-v6.md
PLATFORM-v11.md
PROBE-v2.md
TRANSPORT-v8.md
```
- README.md 留在根（当前内容是老“K20 Pro 双手机准备工具”说明，需要重写为项目总览）。
### 2.2 report 的 52 个 md → docs/report/
- CLEANUP-AUDIT-20261225.md
- GITHUB-RESEARCH-ICON-GLYPH.md
- GPU-AUDIT-20261223.md
- GPU-PERF-20261223.md
- GPU-STATUS-20261223.md
- HOTFIX-20261223.md
- V101B-DIAG-A-G.md
- V101C-ABC-DIFF-TEMPLATE.md
- V101C-BOOT-RESEARCH-ROUND2.md
- V101C-FIRSTBOOT-PERSISTENCE.md
- V101C-NUWA-SYSTEMGROUP-COMPARE.md
- V101C-OWNERSHIP-DESIGN.md
- V101C-RANDOM-BOOT-PLAN.md
- V101C-READONLY-PREFLIGHT.md
- V101C-ROCOLLECT-BUILD-AUDIT.md
- V101C-ROCOLLECT-FINAL-AUDIT.md
- V101C-SMP-90S.md
- V101C-VALIDATION.md
- WALLPAPER-20261223.md
- WALLPAPER-DIAG-V2.md
- WALLPAPER-FS-V1.md
- WALLPAPER-GITHUB-20261223.md
- WALLPAPER-K90-COMPARE.md
- WALLPAPER-K90-CRASHDIAG.md
- WALLPAPER-K90-METAL-V1.md
- WALLPAPER-REFS2.md
- WALLPAPER-UPSTREAM-AUDIT.md
- WALLPAPER-UPSTREAM-BASELINE-V1.md
- WIFI-EFS-20261223.md
- cleanup-1222.md
- userdata-full-v2.md
- v100-ICON-TRACE.md
- v35-console-video.md
- v36-mcm.md
- v37-hfs.md
- v38-hfs.md
- v39-hfs.md
- v39-rescan-after-desktop.md
- v39-rescan-after-v36.md
- v40-hfs.md
- v40-rescan-after-v36.md
- v42-ro-probe.md
- v43-probe.md
- v88-SUCCESS.md
- v89-FINAL-SUCCESS.md
- v96-FULL-RECOVER.md
- v96-RESTORE-PASS.md
- v97-ICON-DIAG.md
- v98-BASELINE-ANALYSIS.md
- v98-ICON-TRACE.md
- v99-CRASH-ROOTCAUSE.md
- v99-TUAGENTS-SYSMEM.md


## 3. 报告数据 → 建议放 `docs/data/`（report 其余 95 个）

- 85 json + 1 log + 2 patch + 1 sha256 + 1 toml + 1 tsv + 3 txt + 1 zip = 95 个

- 代表: trial-*.json(22), v*-entry.json(40+), v101c-entry.json, v101c-metadata-precheck.tsv, v101b-blob-ownership.txt, gpu-audit-*.patch, ios26-replay.zip, actions-*.json 等

- 全名（本行起）: V101C-ROCOLLECT-SIM-RESULTS.txt actions-50702257261.json actions-kernel-50703567289.json aloha.json chain.json check.json device.json display.sha256 gpu-audit-20261223.patch gpu-audit-latest.patch handoff.json ios26-patch-audit.json ios26-replay.zip ios26-stock-inputs.json ipsw-23F84.json live-map.json loader.json macho.json menu.json platform.json probe.json shim.json stock.json transport-v8.json trial-20261220T054523Z.json trial-chain-v3-20261220T074809Z.json trial-entry-v10-20261220T141302Z.json trial-entry-v11-20261220T142016Z.json trial-entry-v12-20261220T145105Z.json trial-entry-v14-20261221T040203Z.json trial-entry-v15-20261221T041527Z.json trial-entry-v16-20261221T042416Z.json trial-entry-v9-20261220T140323Z.json trial-fat-v2-20261220T073836Z.json trial-handoff-v7-20261220T082913Z.json trial-loader-v4-20261220T075500Z.json trial-macho-v5-20261220T080115Z.json trial-menu-20261220T072949Z.json trial-platform-v6-20261220T081125Z.json trial-transport-v8-20261220T135633Z.json userland-preflight-v14.json v10-entry.json v101-userdata-rebuild.log v101b-blob-ownership.txt v101c-entry.json v101c-metadata-precheck.tsv v11-entry.json v12-entry.json v13-entry.json v14-entry.json v15-entry.json v16-entry.json v16-staging.json v17-appos.json v17-preflight.json v18-inputs.json v18-volumes.json v19-merge.json v19-plan.json v20-hfsx.json v21-assets.json v21-originals.json v22-hfsx.json v23-reader.json v25-desktop.json v26-hfsx.json v27-volumes.json v29-root.json v30-arm64e.json v31-root.json v33-entry.json v34-entry.json v35-entry.json v35-stack.txt v36-entry.json v37-entry.json v38-entry.json v39-entry.json v40-entry.json v44-entry.json v45-entry.json v46-entry.json v47-entry.json v49-entry.json v50-entry.json v51-entry.json v52-entry.json v53-entry.json v54-entry.json v55-entry.json v56-entry.json v56-unixnu.toml v57-entry.json v58-entry.json v9-entry.json


## 4. 刷机 → 建议放 `flash/`
### flash/v101c/（当前，必需）
```
11165696  raphael-v101c-entry.img
20324610972  v101c-userdata.simg
172113972  v101c-fallback-small.simg
```
### flash/base/（底卷 / 工具）
```
20152497028  root-v31j.simg      # A 底卷，不能删
67108864  twrp-3.7.1_12-1-raphael.img
```

## 5. 保持原样的目录
- `release/` 29 files: V101-STABLE(文档+scripts), V101B-CANDIDATE(文档+scripts), V101-ROLLBACK(文档+脚本)；无大镜像
- `rocollect/` 17 files: src/ (init.c sha256.c), *.py, out/(rocollect.img 43M, init, initramfs, SHA256SUMS) — 本轮成果
- `.github/workflows/` 4 yml: 必须留根（GitHub Actions）
- `ci/raphael-preflight.yml.example`: 1 file → 可并入 docs 或保持


## 6. 建议删的垃圾（未删）
- `__pycache__/` (10 files), `rocollect/__pycache__/` (1), `rocollect/report_bad` (空), `inputs/` (空目录)


## 7. 总结: 计划的新树
```
raphael26/
  README.md
  .github/workflows/
  src/
  docs/{handoff/,report/,data/}
  flash/{v101c/,base/}
  release/
  rocollect/
```
