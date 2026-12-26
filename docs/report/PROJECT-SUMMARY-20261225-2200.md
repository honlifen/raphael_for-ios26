# 项目交接摘要（2026-12-25 22:00）——新对话先读这个
项目：Redmi K20 Pro (raphael, SM8150) 的 iOS 26.5.2 移植（XNU 12377.121.6 / 23F84）。
工程根: /sdcard/Music/raphael26 ；构建工作区: /root/rap-build（55G，已清理）。

## 1. 当前状态（最重要）
- 当前服役镜像 = **v101c**（13:45 重新整包刷入，之后只 fastboot boot 过 rocollect，未写分区）：
  - flash/v101c/raphael-v101c-entry.img  11,165,696  sha 9a01d69c…6be87
  - flash/v101c/v101c-userdata.simg      20,324,610,972 sha cf246309…7aa65
  - flash/v101c/v101c-fallback-small.simg 172,113,972  sha c8d7365b…a26be
  - flash/v101c/SHA256SUMS 有以上三条
  - 底层基卷 flash/base/root-v31j.simg (20,152,497,028 = 28GiB HFSX 根卷) ；flash/base/twrp-3.7.1_12-1-raphael.img (67 MB)
  - 重要旧路径已改名: 原 build/* -> flash/*；原 report/* -> docs/report 或 docs/data。
- 已知现象（用户最新描述）：**同一套 v101c，刷完 userdata 的前几次启动要 >10 分钟、甚至进不了桌面；多次启动后同一镜像 2–3 分钟就能进桌面**。
  这是当前主线问题：首次初始化/数据库建库/缓存持久化（lsd LaunchServices DB、IconServices、SystemGroup、MobileInstallation/FrontBoard 等）。
  曾观察：mobileactivationd 的 +0x3219b4 崩溃消失（v101c 修好了）、MadGate 等待消失；某次失败轮 watchdog 报 `lsd[108] thread 4224 caught burning CPU 99% over 91s`（不能预设是死循环）。
  v101c 没有“触摸卡死”问题（用户纠正）。
- 设备当前状态：**在 fastboot/bootloader**（最后一次操作是 `fastboot boot rocollect.img` 失败后回 fastboot，见 §3）；未自动重刷、未改 userdata；nand 上仍是 v101c。
  此前最后一次正常进桌面在更早轮，之后未动。

## 2. v101c 基本信息（已校验）
- SWBLOB v2: payload_hash 002af3fad6c6b5aa, 271 entries, errs 0; blob sha dd5b8898…; blob 172,113,920 B
- boot/root/bootchain: boot sha above; v101c boot 由 xnu-final 0401 patch + UEFI 重新编译而来（过程中 3 个版本: d5504778/03c5fbae 作废，9a01d69c 最终）
- 75/170s 录屏已分析：SMP slide 0x118ac000; v101b 的 MadGate 链 0 命中; 采到 t7..28 无 t0。
- v101c 2 次 host 验证: libsparse @667306064 32 sessions, last session == fallback small (c8d7365b…); metadata precheck 271 rows = 70 catalog 恢复 + 201 new（无 LS/MI/FB），见 docs/report。
- 已删除旧/被取代镜像 (2026-12-25 16:50 大清理 + /root/rap-build 清理)：
  - /sdcard: 删了 release/V101-STABLE/userdata.simg(20.3G) 等 23 个旧 simg/img，共 21.05GB；build→flash 只留 v101c 3件 + base 2件。
  - /root/rap-build 60G→55G: 删 52 个旧 v9..v58img；顶楼 87 个 log/deb/status；保留 v31,v31j,v101cimg,uefi,ios26-offline,gpu-audit,xnu-work,xnu-source,llvm* 等。
  - 明细: docs/report/CLEANUP-AUDIT-20261225.md, docs/report/PROJECT-AUDIT-CLASSIFICATION.md, docs/report/PROJECT-AUDIT-RAPBUILD-REMAIN-20261225.md, docs/report/PROJECT-AUDIT-DSH-ROOT-20261225.md

## 3. 未完成/失败的事（别重复）
- 为解决首次慢，设计并造了 rocollect 只读采集 boot: /sdcard/Music/raphael26/rocollect（src/init.c, out/rocollect.img sha e67331a3…, initramfs 6985B）。用于 fastboot boot，经 USB configfs 2 个只读 LUN(30064771072B + 4096B) 读前28GiB HFS 和 devsha。
- 2026-12-25 16:22 执行：fastboot boot rocollect.img 返回 Booting OKAY，但设备 1–2 分钟后回到 **fastboot 接口（18d1:d00d, interface name="fastboot", class ff/42/03）**；无 UDC、无新 sd 块设备、无 LUN0/LUN1、无 ROCOLLECT 日志。按规则停止、未重试、未刷、未用 TWRP。
  之后设备停在 fastboot。结论：**board 没到我们的 init / ROCOLLECT 未启动**，原因未查。
- 因而“C 态”(多次启动后 HFS) 快照还没拿到；C−B 三方差分未做。A/B 定义: A=root-v31j, B=A+v101c 271 overlay, C=实际多次启动后的 HFS。
- 新对话第一步若要继续该线索：先查 rocollect boot 失败原因（boot header/ramdisk 是否被 bootloader 接受、kernel/init 早期）；不要再目自动重试，不刷机。

## 4. 目录结构（已分类，2026-12-25 16:54 移动）
```
/sdcard/Music/raphael26/
  README.md                          # 旧“K20双手机准备工具”文本，尚未重写
  AGENTS.md .gitignore
  .github/workflows/                 # 4 yml (check/aloha/xnu18/llvm-arm64)
  src/               19 个          # 16 py+2 sh+display.c (原顶层)
  docs/handoff/      21 个          # CODEX/DSH/HANDOFF *.md (原顶层)
  docs/report/       57 个          # 所有报告 md（新加的审计）
  docs/data/         95 个          # report json/tsv/patch/zip
  docs/ci/           1
  flash/v101c/       4 个 (含 SHA256SUMS)
  flash/base/        root-v31j.simg, twrp
  release/           29 files (V101-STABLE, V101B-CANDIDATE, V101-ROLLBACK docs+scripts)
  rocollect/         src/ out/ (out 有 rocollect.img 43M/init/initramfs/…)
```
- 已删垃圾: __pycache__, inputs/ (空), rocollect/report_bad。
- 当前 df: /sdcard 可用 51G (总227G)。
- 关键 report: docs/report/V101C-*.md, V101B-DIAG-A-G.md, GPU-AUDIT/PEF/STATUS, docs/report/V101C-FIRSTBOOT-PERSISTENCE.md 等.

## 5. GitHub 发布：用户做出的选择 + 当前进度（2026-12-25 22:12 更新）
用户的选择：
- 复用 **honlifen/raphael_for-ios26**（已有仓库），**先 Private**，范围=**代码+报告（不带 docs/handoff、docs/data）**，许可证 **MIT**。
- 本轮结束时用户选择：**先不推送，只保留本地提交**。
已完成（本地）：
- 重写 README.md（项目总览/状态/目录/测试/设备安全/CI）、新增 LICENSE (MIT, 2026 honlifen)、重写 .gitignore（锚定 /build/ /report/ /flash/，忽略 docs/handoff、docs/data、rocollect/out、镜像/日志/备份）。
- 脱敏：docs/report 4 个文件（含本摘要、V101C-FIRSTBOOT-PERSISTENCE、V101C-ROCOLLECT-BUILD-AUDIT、V101C-ROCOLLECT-V2-BUILD）与 release/V101B-CANDIDATE/flash.sh 中的设备序列号已去掉（flash.sh 改为 `SERIAL=${SERIAL:?set SERIAL to the target device serial}`）；全量重扫无残留。
- 临时 clone 中基于远端 main(76671ec) 追加本地提交（124 文件，sha 见 `/root/rap-build/publish/repo` 的 `git log -1`），保留远端 2 个工作流，另加本地 4 个工作流；未包含 flash/、docs/handoff/、docs/data/、rocollect/out/。
- 持久化位置：`/root/rap-build/publish/repo`（git 仓库，工作区干净）与 `/root/rap-build/publish/raphael_for-ios26-publish.bundle`（317KB，`git clone <bundle>` 可恢复）。
- 主机测试：10 个用例中 8 个通过；`test_aloha.FirmwareChecks.test_payload` 与 `test_raphael.Checks.test_shim` 因缺未入库的 `build/BootShim.bin` / `build/aloha.dtb` 报 FileNotFoundError（缺 fixture，非代码失败）。
未完成 / 阻塞：
- **未推送**。`honlifen/raphael_for-ios26` 当前是 **Public**；`本机 GitHub 凭据（路径不公开）` 只有内容读写权限，PATCH 仓库设置返回 403（Resource not accessible by personal access token），无法改为 Private。
- 恢复推送前：用户手动把仓库改为 Private，或换带 Administration 权限的 token；然后 `cd /root/rap-build/publish/repo && git push <auth-url> main`（远端 main 有 2 个 workflow 保留不动）。
- 需要 token: 本机 GitHub 凭据（路径不公开） (never commit/publish)。

## 6. 更早的技术结论（简）
- v101b: 单刷 userdata 生效 SWBLOB 但 mobileactivationd 崩 + SpringBoard 等 MadGate; v101c 修好了（0501/v2 overlay）; 曾达到桌面。
- v101c 修改: SWBLOB v2 带 owner/mode flags (ONLY flags 0/4, 无 PRESERVE), 70 catalog entries restored, 201 new explicit.
- 重要文件/工具: /root/rap-build/gpu-audit/xnu-final (xnu源码worktree), v101cimg (boot build), gpu-audit stable bins etc.
- 此前的推论：首次慢 = lsd 建库（LaunchServices DB）+ 缓存从空到有→持久化→多次后快（尚未用 C−B 差分证实）。
- 更早其他线索（不要跑偏）：触摸卡死已否；GPU 延迟发布是次要；不要预设 lsd 死循环/GPU故障；别删数据库/不激活/不改v101c/不刷机（除用户明确授权）。
