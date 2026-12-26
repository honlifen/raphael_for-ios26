# V101B 首启无法进桌面 —— A–G 源码/历史/只读诊断结果（2026-12-24 23:15）

前提：当前 v101b 未再刷机、未改镜像。本文件全部为只读分析。
注意：本会话收到的视频副本为 22.23 s / 667 帧（sha256 fcf8b0ad…），与 GPT 的 64.17 s / 1925 帧不一致；
GPT 引用的 00:23 之后内容（SpringBoard ringerstate、mobileactivation 崩溃、17 networks 等）在本副本中无法复核，
以下把 GPT 的观测当作二手证据引用，并标注「(GPT 视频)」。

## A. 历史对照（v96 可进桌面的录屏 vs v101b）

历史录屏（/root/.dsh/attachments）：
- 18:11 录屏 = v99 崩溃态（dlopen libobjc-trampolines 刷屏，大量 CRASH）→ 不作对照
- 18:25 录屏（57.9 s）= v96-restore 后正常工作态，末尾画面 = 锁屏（8:40、12月21日、蓝绿壁纸）✅

OCR（/tmp/ocr_v96a.txt / ocr_v96b.txt）结果：

| 项 | v96 正常（18:25 录屏） | v101b（22 s 录屏 + GPT 64 s 观测） | 结论 |
|---|---|---|---|
| `RMX TOUCH: RMI init attempt 4/5 failed` / `page 0 select failed err=6` | **存在** | 存在 | **历史已有，非根因** |
| `RAPHAEL TOUCH: poll err=22 (total N)` | **存在**（另有 `probe sda=57 scl=58 err=0`、`first event read OK`） | 存在 | **历史已有，非根因** |
| `exec mobileactivationd` | 存在（1 次） | 存在 + 反复 `CRASH mobileactivation … sig 5` | **崩溃是 v101b 新增**（v96 录屏 OCR 0 条 CRASH 行） |
| `EXC_GUARD` / `CRASH configd` | OCR 0 命中 | 22 s 录屏里 configd 反复 EXC_GUARD → killed sig 9 | v101b 新增（不能排除 OCR 漏检） |
| `exec SpringBoard` / ringerstate / iconservicesagent | 存在 | 存在（GPT 视频 00:09/00:23/00:28） | SpringBoard 已起来 |
| `SWEET FB: 5s: N swaps` | 存在（94 swaps 16.8 fps） | 存在（95 swaps 19.0 fps） | 显示在出帧 |
| 锁屏/桌面 | 约 56 s 后出现锁屏 | 未出现 | 待查 |

v96 正常录屏中 `exec mobileactivationd` 后没有 CRASH 行；v101b 在固定位置崩。
→ mobileactivationd 的 SIGTRAP 是本次新增现象；RMX/RAPHAEL TOUCH 报错是历史噪音。

## B. mobileactivationd 崩溃符号化（23F84，来自 v31 root HFS）

- 文件：`/usr/libexec/mobileactivationd`，4,462,048 B，arm64e（cputype 0x0100000c / cpusub 0x80000002），MH_EXECUTE，ncmds 42，含符号表
- `__TEXT` vmaddr 0x100000000，fileoff 0；`__text` = 0x100001780 .. 0x10032358c
- 崩溃相对地址 0x3219b4 → vmaddr **0x1003219b4** → 落在 `_main.cold.8 + 0x68`（`_main.cold.8` 起点 0x10032194c）
- 该地址指令：`brk #0x1`（`0x20 0x00 0x20 0xd4`）——紧跟在 `bl __os_crash` 之后（0x1003219a8 `bl 0x100323b8c __os_crash`，0x1003219b0 `bl _objc_release`，0x1003219b4 `brk #0x1`）
- `_main.cold.8` 之前做的是：
  - `_createAndLogError(…, w1 = 0x1af = 431, …)`，CFString 参数指向 `0x1003c9308` → 解出字符串 **"Failed to perform boot initialization tasks."**
  - `_main.cold.7` 对应 `"Migration failed."`（行 0x1a4 = 420）
- 谁跳到 cold.8：`_main` 内 0x100310498 `tbz w20, #0x0, 0x100310798` → 0x100310798 落到 0x10031079c `bl _main.cold.8`
  - `w20` = `_performMigration` 的返回值（0x100310478 `bl _performMigration` → 0x10031047c `mov x20, x0`）
  - `_performMigration` = 0x1002c6bf0 → `dispatch_once` → `___performMigration_block_invoke`（0x1002c6cd4）
  - 该 block 内部：大量 `data_ark_copy/set/register_set_notification`、`xpc_activity_register`（多次）、`_perform_sydro_data_migration_tasks` 等；0x1002c86a0 `cbz x21, 0x1002c86c0`：错误对象 x21==NULL 时 `strb w9(=1), [x8,#0x9b8]` 并调 `_dealwith_activation`；否则走 0x1002c8604 `_createAndLogError(..., "performMigration_block_invoke", 0x93b)`，结果字节保持 0
- 结论（已证实的静态事实）：**mobileactivationd 的 `main()` 在 `_performMigration` 返回 false 时主动调 `__os_crash()` → SIGTRAP**。不是随机内存错误，是它自己判定「boot 初始化任务失败」后自杀。
  崩溃原因字符串 = **"Failed to perform boot initialization tasks."**，错误行号 431。
- 触发分支条件（_main 0x100310454..0x100310498）：
  1) `w26 != 0`（否则 cold.7 "Migration failed."）
  2) `_data_migration_supported()==0` 或 `_preSydroDataMigrationCompleted()!=0` → 走同步 `_performMigration`；否则走 0x100310668 的 `dispatch_async(^{ DMPerformMigrationReturningAfterPlugin(...); … })` 再跳 0x1003104a0
  3) `_performMigration` 返回 0 → cold.8
- 具体哪一步在 block 里返回了错误对象，需要 maLog 的错误文本（录屏里未出现）；或设备端崩溃报告。

## C. V56 内核/UEFI 已有诊断接口（真实源码位置）

源码：`/root/rap-build/gpu-audit/xnu-final`（= V56 内核源码树）

1. `/dev/sweet-diag`（bsd/dev/sweet_diag.c:739 `sweet_diag_init()`，0444 root:wheel）
   - 字符设备，`.d_read = sd_diag_read`（第 588 行）：**非阻塞**，每次 read 重新生成完整 JSON（≤ 32768 B，`SWEET_DIAG_JSON_CAP`），按 uio offset 切片；到末尾返回 0；**不消费、不清空**
   - 内容：display/FPS/present 路径、Adreno 640 GPU + pool + 每进程 Metal/Turnip client、触摸/按键、Wi-Fi/USB + IP、电池/音频/手电/振动、exec_inject、sandbox 拒绝、**最近 16 个用户态崩溃 backtrace**（`sweet_diag_format_json`）
   - 无 ioctl（`.d_ioctl = eno_ioctl`），无 mmap，无 select
2. `/dev/sweet-log`（同文件 0444）
   - `.d_read = sd_log_read`（第 611 行）：按 **uio offset 当作日志环里的绝对位置**（`sweet_log_position()` / `sweet_log_copy(&pos, …)`）；非阻塞，pos ≥ log_total 时返回 0；每次最多 16384 B
   - 1 MiB 控制台环（XNU console ring）；**不清空**，可任意 offset 重读；`sysctl kern.sweet.log_pos` 给出当前总字节数
3. `sysctl kern.sweet.*`（同文件）：`log_pos`(Q)、`fps_1s_x10`(I)、`gpu_busy_pct`(I)、`crashes`(Q)
4. **TCP 2223 文件服务器**（bsd/dev/sweet_files.c）——关键：不需要 shell
   - 监听 0.0.0.0:2223（`sf_thread` 第 470 行），**随 USB gadget 起来**（sweet_usb.c）；启动日志 `SWEET FILES: listening on tcp 2223`（录屏里已出现）
   - 每连接一条请求，头部行 + 数据：
     - `DIAG` → 同 sweet-diag 的 JSON 快照
     - `KLOG <off> <max>` → 读 console ring（`sf_klog`）
     - `GET <path>` → 读文件；`READ <path> <off> <len>` → 按偏移读
     - `PUT/MKDIR/LINK/RM/CHMOD`、`CMD <cmd>`（`sf_cmd` → `sweet_usb_run_cmd`）
   - 主机侧现成客户端：`/root/rap-build/community/ios26-hot/hot-upstream/tools/flame-files.py`
     （`--host 192.168.7.2:2223`，`diag_json()` 发 `DIAG\n`）
   - 录屏确认设备 USB 网络 IP：`SWEET NET: eth_talk: set address 192.168.7.2`，`SWEET USB: usb 192.168.7.2/24 up (err 0)`
   - 当前控制机 K70：`ip link` 无 usb0、`lsusb` 空 → 现在设备没连着/没起来，暂时连不上
   - K70 内核有 cdc_ether / cdc_ncm / cdc_eem 驱动（`/sys/bus/usb/drivers`）
5. 录屏已确认启动时打印：`SWEET DIAG: /dev/sweet-diag and /dev/sweet-log ready (majors 31, 32)`（OCR 数字可能不准）

## D. SpringBoard 生命周期判断

(GPT 视频) 00:09 `exec SpringBoard`；00:23 `[SpringBoard] hot: … ringerstate -> 1 (+10s)`；00:28 `exec iconservicesagent`；
00:18 `SWEET GPU: pool: peak 73 MB in use` / `SWEET MTL: v2 backboardd peak 73 MB of GPU pool`；
00:23 `SWEET FB: 5s: 95 swaps (19.0 fps)`；00:45 `radio: 17 networks heard (3 scans, 33 frames)`。
→ SpringBoard 已执行并跑到用户态逻辑（ringerstate 是 SpringBoard 自己写的），GPU 在出帧，backboardd 在提交，Wi-Fi 扫描正常。
GPT 未提到 `CRASH SpringBoard`；本副本 22 s 内也无 `CRASH SpringBoard`。

显示/合成：V56 菜单 1 = `GPU console (staging)`，`-v` + `sweetfb_noconsole=0`。
内核 `osfmk/console/serial_console.c:285-296`：只有 `sweet_console_muted` 置 1 时 `_cnputs` 才跳过绘制；
`sweet_console_muted` 只在 `SweetFramebuffer.cpp:9361-9365` 的 present() 里（`sweetfb_noconsole != 0` 时）置 1，
或 `osfmk/arm/arm_init.c:383-388` 在 `sweetfb_noconsole >= 2` 时启动即置 1。
菜单 1 的 noconsole=0 → **控制台文本始终画在屏幕（面板缓冲）上**，不会静音。
v96 正常录屏也是菜单 1，但约 56 s 后画面变成锁屏：说明日志停下来了以后，下一帧 GUI present 覆盖整屏，桌面才露出来。
v101b 在持续产生日志（`SWEET FB: revote` 每 60 帧、`SWEET DB`/`SWEET DSI` 每 60 帧、`SWEET FB: 5s` 每 300 帧，
外加 configd/mobileactivationd 崩溃刷屏）→ **控制台文本持续覆盖 GUI**，看起来就像「进不了系统」。
这是目前最省事、零写入的验证点：**直接选菜单 3「GPU quiet (staging)」**（无 `-v`、`sweetfb_noconsole=1`、`sweetfb_gpustage=1`）：
首次 present 后 `sweet_console_muted=1`，控制台文本只进 ring，不再画屏，桌面应直接可见。
若菜单 3 可见桌面 → 说明系统其实已经起来，只是菜单 1 的控制台覆盖问题（不是 kernel/GPU 故障）。
若菜单 3 仍无桌面 → 再查 SpringBoard 崩溃/XPC 等待。

## E. 菜单 boot-args 差异与周期日志触发条件（来自 report/v56-unixnu.toml + 源码）

| 项 | 1 GPU console (staging) | 2 GPU console (direct) | 3 GPU quiet (staging) | 4 CPU quiet |
|---|---|---|---|---|
| `-v` | 有 | 有 | 无 | 无 |
| `sweetfb_noconsole` | 0 | 0 | **1** | **1** |
| `sweetfb_gpustage` | 1 | – | 1 | – |
| `sweetfb_gpukick` | – | 1 | – | – |
| `sweetgpu` / `hotmtl` | 1 / 2 | 1 / 2 | 1 / 2 | **0 / 0** |
| `sweetfb_revote` | 1 | 1 | 1 | 1 |
| `sweetfb_dsiwatch` | 1 | 1 | 1 | 1 |
| `sweetfb_pixlog` | 1 | 1 | 1 | 1 |
共同：`debug=0xc serial=3 cpus=8 keepsyms=1 rd=ufsroot0 ufsrw=1 rootrw=1 sweet-blob=0x800000 sweetfb_logical_h=2436 raptouch=1 sweetusb=2 sweetusblog=1 wdt=-1 cs_integrity_skip=1 launchd_unsecure_cache=1 unentitled_ios_sim_launch=1 ignition_level=1 sweetrtcoff=1797699360 sweetfb_direct=1 sweetfb_hz=60`

周期日志触发条件（SweetFramebuffer.cpp）：
- `SWEET FB: revote …`：`sweet_fb_revote != 0 && (count % 60) == 0`（第 2982 行）→ 菜单 1/2/3/4 都有
- `SWEET DB: top=…`：`count == 1 || (count % 60) == 0`（第 8648 行）
- `SWEET DSI: ctrl=…`：`sweet_fb_dsiwatch != 0 && (count % 60) == 0`（第 8660 行）
- `SWEET FB: 5s: … swaps … fps …`：`(count % 300) == 0`（第 8678 行）→ 每 5 s
- `SWEET PIX: …`：`sweet_fb_pixlog` 每 120 帧
- `SWEET GPU: pool: peak N MB in use`：sweet_gpu.c:1326；`SWEET MTL: v2 <name> peak N MB of GPU pool`：SweetAccelerator.cpp:1009
- `sweetfb_noconsole=0` 时这些 IOLog 全都进屏幕控制台；`=1` 时首次 present 后 `sweet_console_muted=1` 不再画屏（仍进 ring）
- `osfmk/kern/debug.c:1262-1264`：panic 时把 `sweet_console_muted` 清零（panic 仍会画屏）

## F. v101b blob 最终 done / stamp / errs 检查（源码结论）

`sweet_apply_blob()`（bsd/vfs/vfs_syscalls.c:16139-16277）：
- 进度行只在 `(i % 250) == 0` 打印（第 16266 行）→ 271 条目只会打印 i=0（`0/271`）和 i=250（`250/271`）
  → 录屏里的 `258/271` 应为 `250/271` 的 OCR 误读；**视频里根本没有最终 done 行**
- 最终行格式：`SWEET BLOB: done entries 271 files F dirs D links L errs E bytes B`（第 16271 行）
- 只有 `errs == 0` 才写 stamp：`/private/var/local/.blob-stamp` = `"<payload_hash>\n"`（17 B，0644，第 16275 行）
- 下次启动若 stamp 匹配 → 打印 **`SWEET BLOB: stamp up to date`** 并直接 return（第 16177 行）
→ 结论：**无法从现有 22 s 录屏确认 done/errs/stamp**（GPT 的 64 s 视频也需查是否拍到 done 行或 stamp 行）。
判据：下一次启动若出现 `SWEET BLOB: stamp up to date` → 说明上次 done 且 errs 0、stamp 已写；
若再次出现 `SWEET BLOB: block 0x800000 size …` 重新应用 → 上次未完成或 errs>0。
（另外：初始 HFS 无 `.blob-stamp` 已由独立验收断言。）

## G. fresh HFS 首次应用 overlay vs 先启动再补刷（状态差异）

1. **属主/权限（重要发现）**：SWBLOB 条目头没有 uid/gid 字段（u16 path_len | u16 mode | u8 type | pad | u32 size | pad）。
   `sweet_apply_blob` 对所有条目调用 `sweet_ov_setattr(path, mode, 0, 0)`（16234 / 16131 行），
   而 `sweet_ov_setattr`（15696-15709 行）**无条件 VATTR_SET va_uid=0 / va_gid=0** → 所有 blob 写入/覆盖的文件和目录都变成 **root:wheel**。
   例子：v31 底卷里 `/private/var/mobile/Library/Preferences/com.apple.migration.plist`、`com.apple.springboard.plist`、
   `com.apple.purplebuddy.plist` 原本是 **501:501 0600**（catalog.txt 477348-477350），blob 覆盖后变 **0:0 0600**
   → mobile 用户（501）读不到这些偏好；`/private/var/mobile/Library/Preferences` 目录本身（450024）也是 501:501 0755，
   被 blob 条目（0755）setattr 后变 0:0 0755（目录 0755 仍可穿越，但目录属主变 root）。
   这是 v96 与 v101b **共有**的机制（v96 的 union 也是同一 SWBLOB 格式），但 v96 的 union 是在 HFS 已被启动过之后才补刷的，
   v101b 是**首次启动就整批覆盖**，所以「被改成 root:wheel 的文件」在首次启动时系统还没来得及自己创建/修正。
   是否直接导致 mobileactivationd `_performMigration` 失败：**未证实**，但这是最值得优先验证的差异（可写小层把属主改回 501:501，或用诊断接口读文件确认）。
2. **HFS 状态**：v31j 是 journaled root（`/.journal` 8 MB，JIB flags=5 NeedInit），首次启动要初始化/回放日志；
   v101b 是一次性把 271 个条目（含 /private/var/... 若干目录与 plist）写入全新的 root-v31j，
   而 v96 正常态是 HFS 经过多次启动（caches、db、containers、SpringBoard/LaunchServices 数据库已建立）后再应用小层。
3. **v96 正常态的实际构成**（v96-FULL-RECOVER.md + v96-RESTORE-PASS.md）：
   ① userdata-full-v2-fixed（root-v31j + union）② wallpaper-union-restore-v2（union 276 entries）
   ③ 后来 v96-restore.simg（仅 6 entries：4 个 0755 目录 + inject.conf + walldiag，total_blks 0x800012）
   → 18:25 录屏时 blob 实际是 v96-restore 的 6 条目，union 文件已留在 HFS 中。
4. 之前 v101 小层成功的路径：整包单刷（HFS 写入但 blob 未写）→ 用旧 blob 启动过 → 再补刷 union 小层 → 第 2/3 次重启恢复。
   所以「第 2/3 次重启」这个历史现象可能同样适用于 v101b：**先让系统把首次启动跑完（哪怕这次不好看），
   再重启 1-2 次**，mobileactivationd 的 migration/初始化状态可能变成已完成，桌面也可能出来。
   这与 GPT「先做一次完整自然启动等待 + 两次普通重启」的建议一致。

---

# 第二轮只读调查（2026-12-24 23:25，64 s 完整视频 + 属主表 + _performMigration 深入）

## 0. 现场连接状态
K70 上 `lsusb` 为空、`/sys/bus/usb/devices` 为空、`fastboot devices` 为空 → 设备当前未连到控制机，
**TCP 2223 的 DIAG / KLOG / GET 暂时无法执行**（需要把设备用 USB 连到 K70 并保持开机）。本轮未刷机、未改镜像。

## 1. 完整 64 s 视频（VID_20261224_224451.mp4, sha256 80546900…, 64.18 s / 1925 帧 / 30 fps）新发现
逐帧 OCR（2 fps，/tmp/ocr_v64.txt）与 v96 正常录屏（/tmp/ocr_v96b.txt）对比：

| 项 | v96 正常（57.9 s） | v101b（64 s） |
|---|---|---|
| `SWEET SURF: SpringBoard create …`（SpringBoard 创建 IOSurface） | **296+ 条**（另有 iconservicesagent 14、backboardd 38、chronod 105） | **0 条**（chronod ~80、backboardd ~21、其余 0） |
| `exec SpringBoard` | 有 | 有 |
| `[SpringBoard] hot: … ringerstate -> 1` | 有 | 有（约 9 次） |
| `CRASH …` | 无 | **只有 mobileactivationd**（约 70 行 OCR 命中，多 PID 循环） |
| `SWEET FB: 5s: 95 swaps (19.0 fps), 95 panel copies` | 94 swaps / 94 panel copies | 95 swaps / **95 panel copies** |
| 最终画面 | 锁屏（8:40 + 蓝绿壁纸） | 控制台文本（SWEET FB revote/DB/DSI + exec 行）持续到 64 s |

**关键新结论**：v101b 里 SpringBoard 执行了、写了 ringerstate，但**从未创建任何 IOSurface**（v96 创建 296 个）→ SpringBoard 的 UI 根本没有建立/渲染。
`95 swaps / 95 panel copies` 说明 backboardd 在出帧（主屏 surface id 2 1125x2436 已建），但 SpringBoard 层从未提交 → 面板上只有背景/启动 logo/控制台。
这解释了菜单 3（noconsole=1，控制台静音）仍然「卡 logo」：不是控制台遮挡，而是 SpringBoard 没画出桌面。
v96 正常录屏里 SpringBoard 创建大量 surface（图标、锁屏等），v101b 完全没有 → SpringBoard 在初始化早期就卡住/失败。

（注：64 s 视频前 4 s 是菜单+早期启动，blob header/done/stamp 行在 2–4 s 间滚动太快，5 fps/2 fps OCR 均未捕到；
22 s 视频里已确认 header `size 172113920 entries 271 hash f611e969cf4b2a44`。）

## 2. blob header 与 stamp 判断顺序（源码）
`sweet_apply_blob()`（bsd/vfs/vfs_syscalls.c）：
1. 第 16163 行 **先无条件打印** `SWEET BLOB: block 0x%llx size … entries … hash …`
2. 第 16170 行才 `vnode_open("/private/var/local/.blob-stamp", FREAD, …)`；匹配则第 16177 行打印 `SWEET BLOB: stamp up to date` 并 return
→ **每次启动都会先出现 header 行**，所以「又看到 header」不能说明上次失败；
判据是 header 后是否紧跟 `stamp up to date`（= 上次 errs 0 且 stamp 已写）还是 `0/271 … 250/271 … done …`（重新应用）。
stamp 内容 = `<payload_hash>\n`（17 B），仅 `errs == 0` 才写（第 16275 行）。
当前无设备连接，无法读取 `.blob-stamp` 与 `release-v101b.txt` 实机内容。

## 3. mobileactivationd `_performMigration` 深入（静态）
- `_main` 分支：`w26!=0`（否则 cold.7 "Migration failed."）→ `_data_migration_supported()`（`__os_feature_enabled_impl("UserManagement","LocalUserEnrollment")` + `os_variant_is_darwinos` + `xpc_user_sessions_enabled` + `is_erase_installed_build`）→ 若支持且 `_preSydroDataMigrationCompleted()==0` 走异步 `DMPerformMigrationReturningAfterPlugin`（0x1003107a8）不崩；
  否则同步 `_performMigration`（0x1002c6bf0）→ 返回 0 → cold.8 崩。
- `_performMigration` = `dispatch_once` + `___performMigration_block_invoke`（0x1002c6cd4）。block **第一个子步骤** 0x1002c6fdc `bl _perform_sydro_data_migration_tasks`；`tbz w20,#0 → 0x1002c7104` 走错误路径：
  `_createMobileActivationError(…, "perform_data_migration", w1=0x6ff=1791, …)` → 错误对象 x26/x21 非空 → 0x1002c86a0 `cbz x21` 不成立 → 结果字节 0x1003d09b8 保持 0 → `_main` w20=0 → cold.8。
- `_perform_sydro_data_migration_tasks`（0x1002dbff8）开头：`bl _preSydroDataMigrationCompleted` → 非 0 直接跳到 0x1002dc69c（返回成功）；为 0 才做实际迁移：
  `_copy_ucrt_path` → `_copy_group_container_path("systemgroup.com.apple.mobileactivationd")` + `"Library/ucrt"` → `NSFileManager createDirectoryAtPath:withIntermediateDirectories:attributes:error:` 等。
  该函数内含 482 处 `_createMobileActivationError` 站点（`create_baa_info`、`MobileRecertifyEngine`、`security_valid_security_enclave_reference_key`、`libavp_*`、`copyTokenForActivationLock` 等）。
- `_preSydroDataMigrationCompleted`（0x1002c93b0）：`_data_ark_copy(key)` → 取 NSNumber boolValue；key 字符串 = **`PreSydroDataMigrationCompleted`**（strings 中另有 `SydroDataMigrationCompleted`）。
  data_ark 存储路径（二进制字符串）：`/private/var/mobile/Library/mad/data_ark.plist`、`/private/var/mobile/Library/mad/activation_records`。
  **这两个路径在 v31j 底卷 catalog 与 v101b blob 中都不存在**（底卷 /private/var/mobile 只有 31 个空壳条目）。
- 因此最可能：v101b 首次启动 data_ark 无 `PreSydroDataMigrationCompleted=true` → 执行真实 sydro 迁移任务 → 某一步返回 NSError（需要运行期错误文本/崩溃报告确认具体是哪一步、哪个错误域/码）→ `_perform_sydro_data_migration_tasks` 返回 false → `_performMigration` false → main 主动 `__os_crash` → SIGTRAP @0x3219b4。
- 运行身份：mobileactivationd 由 launchd 以 **mobile (501)** 运行（无 SEP/AVP，安全飞地类调用必失败）；具体 NSError 文本未出现在录屏（`maLog` 走 os_log 不进控制台），需 DIAG/KLOG 或崩溃报告确认。

## 4. 271 条目 原始 vs 应用后 属主/权限（完整表：report/v101b-blob-ownership.txt）
- SWBLOB 条目头无 uid/gid；`sweet_apply_blob` 对 dir/file 一律 `sweet_ov_setattr(path, mode, 0, 0)` → `sweet_ov_setattr` 无条件 `VATTR_SET va_uid=0 va_gid=0`（vfs_syscalls.c:15696-15709, 16131, 16234）。
- 与 v31j 底卷 catalog 比对：**22 个已存在条目属性被改**，其余 249 为新建（root:wheel）。
- **mobile (501) 失去读取/写入的条目**：
  - 文件（原 501:501 0600 → 0:0 0600，mobile 读写全失）：
    `/private/var/mobile/Library/Preferences/com.apple.backboardd.plist`
    `…/com.apple.managedconfiguration.notbackedup.plist`
    `…/com.apple.migration.plist`
    `…/com.apple.purplebuddy.notbackedup.plist`
    `…/com.apple.purplebuddy.plist`
    `…/com.apple.springboard.plist`
  - `.GlobalPreferences.plist`：原 501:501 0644 → 0:0 **0666**（仍可读写，但属主变 root）
  - 目录失去写权限（mobile 不能再在其中创建条目）：
    `/private/var/mobile`（501:501 0711 → 0:0 0755）
    `/private/var/mobile/Library`（501:501 0711 → 0:0 0755）
    `/private/var/mobile/Library/Preferences`（501:501 0755 → 0:0 0755）
    `/private/var/mobile/Library/Keychains`（501:64 0775 → 0:0 0755）
    `/private/var/local`（0:0 0777 → 0:0 0755）
  - 其他被改属主/模式的目录：`/Applications` 0:80 0775→0:0 0755、`/private/var/Keychains` 64:64 0775→0:0 0755、`/private/var/Keychains/Analytics` 同、`/private/var/containers/Bundle` 33:33→0:0、`/private/var/db/timed` 266:266 0750→0:0 0755、`/private/var/protected/sfanalytics` 64:64→0:0、`/private/var/root/Library/Preferences` 0:0 0700→0:0 0755、`/System/Library/xpc/launchd.plist` 0:80→0:0。
  - 符号链接：`/private/var/db/timezone/localtime`、`/private/var/keychains` 由内核 `sweet_vfs_symlink` 创建（root:wheel），原 0755 变 0777（symlink 权限不影响访问）。
  - 新建的 249 个条目（root:wheel）里包含 `/private/var/mobile/Containers`、`…/Library/SpringBoard` 等 **原本不存在于底卷** 的目录 → 全部 root 属主 0755。
- 结论：属主变化是**确定事实**，但 v96 的 union（wallpaper-union-restore-v2，已核对同样含 `/private/var/mobile`、`Library`、`Preferences` 及 `com.apple.migration.plist` 等）应用后同样会变成 0:0，而 v96 在 15:31 恢复后能进桌面 → **属主问题不足以单独解释 v101b 卡死**，但可能影响 mobileactivationd 的 sydro 迁移（它要创建/写入 `/private/var/mobile/Library/...` 或 systemgroup 容器）以及后续稳定性。

## 5. 关于用 SWBLOB 小层恢复 501:501
确认不可行：`sweet_ov_setattr` 硬编码 uid=0/gid=0，SWBLOB 条目头也没有 uid/gid 字段；
任何 SWBLOB 小层只能设 mode，不能设属主。要恢复属主需改内核或改用其它机制（本轮不生成新包）。

## 6. 菜单 3 结果
用户实测：菜单 3（GPU quiet staging，noconsole=1）→ **无法开机，卡 logo**。
结合第 1 节（SpringBoard 0 个 surface）→ 不是控制台覆盖问题，SpringBoard 确实没有渲染 UI。

---

# 第三轮只读调查（2026-12-24 23:35）

## 0. 连接状态
K70 `lsusb`/`/sys/bus/usb/devices`/`fastboot devices` 均空 → 设备仍未连控制机。
TCP 2223（DIAG/KLOG/GET）、运行态目录属主、SpringBoard 线程采样、mobileactivationd NSError 文本 均无法取得。
以下为源码/二进制侧证据。

## 1. SMP 线程采样器（V56 已包含，无需改内核）
源码 `bsd/dev/sweet_sample.c`（88 行）+ `osfmk/kern/exception.c:1150 sweet_sample_task`：
- 由 `bsd/dev/sweet_ufs.c:701 sweet_sample_start()` 在 UFS 根分区就绪时无条件启动一个内核线程
- boot-arg `sweetsample`（逗号分隔进程名，**默认 `SpringBoard,backboardd`**，`-` = 关闭）→ 菜单 boot-args 没设它 → 走默认
- 时序：**启动后 90 s 第一次**，之后**每 120 s** 一次，最多 40 次
- 输出到控制台（IOLog/printf）：`SMP --- sample N`；`SMP <name>[pid] slide 0x.. mh 0x..`；每个线程 `SMP <name> tN pc 0x.. lr 0x.. sp 0x.. bt 0x.. ...`（沿 fp 最多 16 帧）
- 没有发现外部触发接口（无 ioctl / sysctl / 设备节点），只能等定时；要拿 3 次采样需录制 ≥ 330 s（90/210/330 s）或用 KLOG 在 90 s 后读
- 已在 V56 boot.img payload 中验证存在字符串 `sweetsample`、`SMP --- sample`、`SMP %s t%d` → **V56 内核包含该功能**
- 64 s 视频在 90 s 之前结束 → 没看到任何 SMP 行

## 2. SWEET SURF 日志上限（重要：零命中不能证明从未创建）
`iokit/Kernel/arm/SweetSurface.cpp`：
- 第 886 行 `if (ret != kIOReturnSuccess || sweet_surface_creates_logged < 64)` → **全局最多打印 64 条 create 日志**（跨所有进程），之后只有失败（ret != success）才打印
- 另有 `sweet_surf_log_once()`：每个 selector / trap 号只打印一次（< 64 的位图）
- 因此 v101b 录屏里 `SWEET SURF: SpringBoard create` 零命中**不能证明 SpringBoard 从未创建 surface**：可能 64 条配额被 chronod/backboardd 等先消耗，或滚动 OCR 漏掉
- 需要 KLOG 里数 `SWEET SURF: … create id` 前 64 条属于哪些进程才能判断

## 3. SpringBoard 存活线索（仅视频）
- 64 s 视频：`exec SpringBoard` f_0019（≈9.5 s）→ `[SpringBoard] hot: … ringerstate` f_0028（≈14 s）、f_0043-47（≈21.5-23.5 s）→ `exec iconservicesagent` f_0056-57（≈28 s）
- 28 s 之后 OCR 再没有 SpringBoard 相关行；**无 `CRASH SpringBoard`**（OCR 范围）；之后直到 64 s 只有 mobileactivationd 崩溃循环、SWEET FB 周期行、chronod 等
- v96 正常录屏：exec SpringBoard f_009（9 s）、ringerstate f_022-24（22-24 s），之后 SpringBoard 持续创建 surface 直到 56 s 出现锁屏
- 无法确认 PID 变化 / watchdog / Jetsam（需要 KLOG 或 DIAG）

## 4. mobileactivationd 错误信息（静态）
- 第一失败子步骤：`_perform_sydro_data_migration_tasks` 返回 0 → 0x1002c7104 `_createMobileActivationError(func="perform_data_migration", line=1791, code=-1, underlying=x19, fmt="Failed to perform data migration task.")`（CFString 0x1003c09c8 已解码；另有 "Failed to retrieve %@." 0x1003bfb68）
- `_main.cold.8` 再包一层 `_createAndLogError(..., "Failed to perform boot initialization tasks.", line=431, underlying=x19)` → `[error description]` → `__os_crash`
- 具体 NSError domain/code（EACCES/EPERM/ENOENT/EROFS）与底层错误需要运行期 maLog / 崩溃报告 / DIAG；静态无法确定
- `_perform_sydro_data_migration_tasks` 开头 `_preSydroDataMigrationCompleted` → data_ark key `PreSydroDataMigrationCompleted`（data_ark.plist 路径 `/private/var/mobile/Library/mad/data_ark.plist`，底卷与 blob 都没有此目录/文件）

## 5. SWBLOB 属主修复方案（仅设计，未编译、未刷机）
目标：已存在条目默认保留底卷 UID/GID 与 mode；新建条目显式指定 UID/GID/mode；旧格式兼容；不做递归 chown/chmod。

### 5.1 格式（向后兼容）
- v1（现状）：`magic SWBLOB1\0 | u32 version=1 | u32 hdr_size=80 | u64 total_size | u32 entry_count | u32 reserved | u64 payload_hash | 40 B reserved`；条目头 16 B：`u16 path_len | u16 mode | u8 type | 3 B pad | u32 size | 4 B pad`
- 新增 **version=2**（kernel 仍接受 version=1 走旧逻辑）：
  - 头 80 B 不变（version=2，hdr_size=80）
  - 条目头仍 16 B，复用原 7 B 填充：`u16 path_len | u16 mode | u8 type | u8 flags | u16 uid | u16 gid | u32 size | u16 pad`
  - flags 位：bit0=PRESERVE_OWNER（存在则保留现有 uid/gid）、bit1=PRESERVE_MODE（存在则保留现有 mode）、bit2=ALLOW_SPECIAL_OWNER（非 0:0 的系统属主，需显式允许）
  - 旧 v1 blob：kernel 按旧语义（uid=gid=0, 强制 setattr）处理，保持兼容

### 5.2 内核行为（sweet_apply_blob v2 分支）
- 已存在 dir：若 PRESERVE_MODE → 不 chmod；若 PRESERVE_OWNER → 不 chown；否则按条目 uid/gid/mode
- 已存在 file：写入前记录原 uid/gid/mode；写完后：PRESERVE_OWNER → 恢复原 uid/gid；否则用条目 uid/gid；mode 同理
- 新建 dir/file：用条目 uid/gid/mode（builder 必须填对，如 mobile 目录 501:501，/Applications 0:80，Keychains 64:64，timed 266:266）
- symlink：用条目 uid/gid（或保留已有）；不改 mode（symlink 无 mode 意义）
- 保留安全铁律：新目录必须 0755 可穿越（v1 的 0700 事故防线继续生效：v2 若 PRESERVE_MODE 保留现有 mode，但新建目录仍要求 0755 否则拒绝/告警）

### 5.3 builder（mkswblob.py）
- 读入底卷 catalog（v31j/catalog.txt 提供 uid/gid/mode），对每个条目：
  - 底卷存在：uid/gid/mode 取底卷值，flags 置 PRESERVE_OWNER|PRESERVE_MODE（overlay 只覆盖内容，不改属性）
  - 底卷不存在：显式 uid/gid（默认 0:0；mobile 数据路径 501:501 等由规则表给出），mode 用现有值
- 输出 v2 blob；同时可生成 v1 作为兼容回退

### 5.4 备选（不改内核的临时缓解，未采用）
- 用一个 root 权限的 launchd 作业/启动脚本在 blob 应用后修正属主——属权宜，不纳入正式方案

---

# 第四轮：为什么连不上（USB 文件服务器不可用的原因，2026-12-25）

K70 已切 host（`/sys/class/usb_role/a600000.ssusb-role-switch/role = host`，`typec port0 data_role=[host]`、`power_role=[source]`，Type-C partner 存在），
但 `lsusb` 只有 root hub，无任何 USB 设备枚举。

原因在 K20 Pro 侧（22 s 首启录屏 OCR，/tmp/ocr_all.txt 帧 3-10 + /tmp/usb_8.png）：
```
SWEET USB: ue0 192.168.7.2/24 up (err 0)
SWEET USB: SMMU smr4 ... already matches 0x140 (s2cr 3)
SWEET USB: SMMU setup failed; not starting the device
```
源码 bsd/dev/sweet_usb.c:1135 `ud_smmu_setup()`：
- 遍历 SMR 时若发现已有 SMR 匹配 stream 0x140 → 打印 `already matches 0x140 (s2cr %x)` 并 **return -1**
- `sweet_usb_gadget_start()`（1348 行起）在 `ud_smmu_setup(ud.dma_pa) != 0` 时打印
  `SWEET USB: SMMU setup failed; not starting the device` 并 **return**（不启动设备控制器）
→ XNU 的 USB gadget 根本没有启动，所以主机看不到设备，TCP 2223（`sweet_files.c`，随 USB gadget 起来）也不可达。
该失败与 v101b 无关（boot-arg 与 v96 相同），是这台设备在当前 V56 内核下的既有问题（ABL 留下的 SMR4 已匹配 0x140，s2cr 3）。

结论：**TCP 2223 路线在当前内核上不可用**。设备端只读证据只能走：
1. 菜单 1 开机录屏 ≥ 330 s → 90/210/330 s 的 `SMP SpringBoard …` 线程栈（sweet_sample.c，默认 sweetsample="SpringBoard,backboardd"）
2. 录屏开头 0–5 s 看 `SWEET BLOB: … stamp up to date` 或 `done entries 271 … errs 0`
（K70 的 host 模式与 VBUS 已确认正常：dwc3 xhci 已起、typec source 1.5A、partner 存在。）

---

# 第五轮：SMP SpringBoard t0 符号化（2026-12-25 08:20）

来源：VID_20261225_075906.mp4（120.53 s, 25 fps），SMP 第一采样（启动后 90 s）
`SMP SpringBoard[28] slide 0x842c000 mh 0x100d6c000`

## 0. slide 验证
`sharedRegionStart = 0x180000000`（dyld_shared_cache_arm64e header 0xe0）；
runtime = 0x180000000 + 0x842c000 = 0x18842c000 → 各地址减 slide 后全部落在 0x180000000..0x2b2dcc000 的 dyld cache 区间（86 个 subcache 的 mapping 表覆盖），命中 4301 个 image（imagesOffset=0x298, imagesCount=0x10cd）。
→ **0x842c000 是 shared cache slide**，可整段减掉。

## 1. t0 逐帧符号化（用 dyld cache 本地符号表 + export trie）

| 帧 | runtime | unslid | image | symbol + offset |
|---|---:|---:|---|---|
| pc | 0x23a6e9cd4 | 0x2322bdcd4 | libsystem_kernel.dylib | `_mach_msg2_trap + 0x8` |
| lr | 0x23a6ed30c | 0x2322c130c | libsystem_kernel.dylib | `_mach_msg2_internal + 0x4c` |
| bt0 | 0x23a6ed22c | 0x2322c122c | libsystem_kernel.dylib | `_mach_msg_overwrite + 0x1a8` |
| bt1 | 0x23a6ed078 | 0x2322c1078 | libsystem_kernel.dylib | `_mach_msg + 0x18` |
| bt2 | 0x1c5d87984 | 0x1bd95b984 | libdispatch.dylib | `__dispatch_mach_send_and_wait_for_reply + 0x224` |
| bt3 | 0x1c5d87d24 | 0x1bd95bd24 | libdispatch.dylib | `__dispatch_mach_send_and_wait_for_reply + 0x5c4` |
| bt4 | 0x1a0359edc | 0x197f2dedc | libxpc.dylib | nearest `__xpc_connection_set_event_handler_slow + 0x71c`（可能非精确；该 offset 大，符号表无更近 export） |
| bt5 | 0x188be4714 | 0x1807b8714 | Foundation | `___NSXPCCONNECTION_IS_WAITING_FOR_A_SYNCHRONOUS_REPLY__ + 0x10` |
| bt6 | 0x188bcc06c | 0x1807a006c | Foundation | `-[NSXPCConnection _sendInvocation:orArguments:count:methodSignature:selector:withProxy:] + 0x834` |
| bt7 | 0x188c0cb80 | 0x1807e0b80 | Foundation | `-[NSXPCConnection _sendSelector:withProxy:arg1:] + 0x74` |
| bt8 | 0x188c0c9ec | 0x1807e09ec | Foundation | `__NSXPCDistantObjectSimpleMessageSend1 + 0x3c` |
| bt9 | 0x26be6a1bc | 0x263a3e1bc | MobileActivation.framework | `-[MadGate getActivationState:] + 0x168` |
| bt10 | 0x26be69f68 | 0x263a3df68 | MobileActivation.framework | `_getActivationState + 0x2c` |
| bt11 | 0x26be69f2c | 0x263a3df2c | MobileActivation.framework | `_getActivationStateThroughMAD + 0x14` |
| bt12 | 0x22c113318 | 0x223ce7318 | SpringBoard.framework | `-[SBLockdownManager _setupActivationState] + 0x3c` |
| bt13 | 0x22c113490 | 0x223ce7490 | SpringBoard.framework | `-[SBLockdownManager lockdownState] + 0x24` |
| bt14 | 0x22c11345c | 0x223ce745c | SpringBoard.framework | `-[SBLockdownManager brickedDevice] + 0x10` |

其它线程：
- t1: pc 0x23a6f0120 → `___ulock_wait + 0x8` (libsystem_kernel)；lr 0x1c5d6e5d8 → `__dispatch_thread_main_event_wait_slow + 0x4c`（libdispatch，线程在 ulock 等）
- t2/t3: pc/lr 与 t0 完全相同（`_mach_msg2_trap` / `_mach_msg2_internal`）→ 也在 mach_msg 同步等待
- t4/t5: pc 0x23a6e9a80 → `___workq_kernreturn + 0x8`（libdispatch workqueue 线程空闲，正常）；lr 0x1eab3d3fc → libsystem_pthread nearest `__pthread_mutex_firstfit_unlock_slow + 0x43c`（不精确）

## 2. 判读

- t0 是**主线程**（`task->threads` 队列创建顺序第一个；栈是 SpringBoard 启动期 SBLockdownManager 路径）→ 高置信，非 100% 证明（SMP 无线程名）。
- t0 处于**同步 XPC 调用等待回复**：
  `SBLockdownManager brickedDevice → lockdownState → _setupActivationState → getActivationStateThroughMAD → getActivationState → -[MadGate getActivationState:] → NSXPCConnection 同步发送 → __dispatch_mach_send_and_wait_for_reply → mach_msg2_trap`
- `___NSXPCCONNECTION_IS_WAITING_FOR_A_SYNCHRONOUS_REPLY__` 这个符号本身就是 libFoundation 在等待同步回复时用的标记 → **确定是同步 XPC wait**，不是普通 RunLoop。
- MobileActivation.framework 的数据含字符串 `com.apple.mobileactivationd` → `MadGate getActivationState:` 的 XPC 对端就是 **mobileactivationd**。
- mobileactivationd 正在 crash-loop（SIGTRAP @0x3219b4，_main.cold.8）→ 永不回复 → SpringBoard 主线程永久卡在 `_setupActivationState` → 后续 UI 初始化（构造 layer/surface）走不到 → `SWEET SURF: SpringBoard create` 0 条 → 卡 logo。
- 因此**不是死锁**：是「等待一个崩溃循环的服务的同步 XPC 回复」。因果关系现在是直接证据（栈），不是猜测。

## 3. USB SMMU 失败（补充）
- 源码：`bsd/dev/sweet_usb.c:1158-1160` 的 match 判断 → 第 1159 行打印
  `SWEET USB: SMMU smr%u %x already matches 0x140 (s2cr %x)` 并 `return -1`；
  `sweet_usb_gadget_start()` 第 1375-1377 行：`if (ud_smmu_setup(ud.dma_pa) != 0) { printf("… SMMU setup failed; not starting the device\n"); return; }`
- 为什么已有 SMR 就失败：`ud_smmu_setup()` 只实现了「找 free SMR → 自建 stage-1 映射（mode 0: translation off, 同 ABL；mode 1: 页表）」这一条路；
  它遍历 SMR 时只要发现有 SMR 的 ID mask 匹配流 0x140（`((0x140 ^ (m&0x7fff)) & ~((m>>16)&0x7fff) & 0x7fff) == 0`），
  就认为「这个 stream 已经被别人（ABL 或上一次启动）映射过」——代码没有「复用/改写他人映射」的路径（注释明确说 bypass s2cr 会被 hypervisor 拒），
  于是直接 `return -1`。这次日志显示该 SMR 是 smr4, SMR=`0x80000140`（enable + stream 0x140）, s2cr=`3`（bypass 类型）。
- 结果：`sweet_usb_gadget_start()` 提前 return → DWC3 控制器不软复位、不设 event buffer、不设 TRB → **USB gadget 完全没启动**（不是配好了没连上）。
  主机侧（K70）已确认 host/VBUS/Type-C partner 都正常，仍枚举不到 → 一致。
- 与 v101b 无关：boot-arg 一样（sweetusb=2 在 5 个菜单项都有），v96 时期也应同样失败（v96 录屏没有 USB 相关行）。
