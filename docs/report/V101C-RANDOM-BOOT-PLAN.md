# v101c 随机卡 logo：纠偏、GitHub 检索与同镜像多次启动对照实验设计（2026-12-25）

## 0. 纠偏（覆盖之前的方向）
- **v101c 没有触摸卡死问题**。停止「触摸冻结」方向的一切调查。
- 真正的故障描述：**同一套 boot + userdata（v101c）多次启动，随机有时进桌面、有时卡在 logo**。
- 静态产物（v101c blob hash 002af3fad6c6b5aa / 271 / errs0 / boot sha 9a01d69c）均一致，
  说明不是镜像内容错误，而是**运行时序/状态**问题（race 或持久状态）。
- 之前观察到的 `lsd[108] thread 4224 caught burning CPU! 99% over 91s` 只作为一次失败轮的
  数据点，不再当根因结论。

## 1. GitHub 检索（按规则：先调查社区）
工具: GitHub API (search/code, auth) + 克隆 iola1999/hackios-redmi-k90-annibale 本地 grep + nuwa docs 列表(295 篇)。
检索词：SpringBoard boot hang / lsd startup race / _LSCopyServerStore / LaunchServices /
mobileactivationd / launchd daemon startup ordering / lsd database rebuild。

### 1.1 命中的直接相关材料（真实链接）
- edi194/ios-fajita `NOTES-FAJITA.md`
  https://github.com/edi194/ios-fajita/blob/main/NOTES-FAJITA.md
  （2026-10-29: SpringBoard 主线程 `_LSCopyServerStore` 同步 XPC 等 lsd；lsd t0
   `_LSInstallProgressService performJournalRecovery` → dispatch_sync wait；lsd t1
   MIInstallationIdentity → libMobileGestalt dispatch_semaphore_wait；最后用
   "warm-up guard"（前 120s 不给 GPU 设备）绕过——lsd seeding 完成后 SpringBoard 才进 runloop，
   才出现桌面。**同一 port 里是 timing 型、不是死锁**）
- Osilvfe/UniXNU-fairlady docs/history/run86-lsd-diagnostic.md + run85-ui-waits.md
  https://github.com/Osilvfe/UniXNU-fairlady/blob/main/docs/history/run86-lsd-diagnostic.md
  同款等待：SB 主线程 `_LSCopyServerStore`；lsd 主线程在 `+[_LSInstallProgressService beginListening]`
  → `_LSDatabaseGetSeedingGroup` 的 `dispatch_group_wait`（timeout 无限）；还没找到 seeding 的最终依赖。
- kerrinz/uefi-zorn docs/progress-2026-10-27-gui.md：同款 `_LSCopyServerStore`/`LSApplicationRecord` 链。
- lonzzi/UniXNU-houji archive/docs/bringup.md：同款「SpringBoard 主线程停 _LSCopyServerStore，
  同期迁移插件等 DB reseed」。
- ETCHDEV/IOS-LISA CODEX-...-2026-11-04.md：SpringBoard synchronously waited in `_LSCopyServerStore`；
  lsd initially waited in ISIconManager then traversed Info.plist。
- iola1999/hackios-redmi-k90-annibale（本地 clone）
  - `docs/analysis/2026-10-31-every-boot-is-first-boot.md`：**每次开机 = 首次开机**（/private/var 是
    新内存盘）→ LaunchServices 从头建库、iconservicesagent 从头画图标；SpringBoard 主线程等
    LaunchServices 的锁；lsd 逐个读 Info.plist、向 containermanagerd 同步查询。用 var seed 预置
    /private/var 后 lsd CPU 24.5s→0.6s、图标正常。
  - `docs/analysis/2026-11-15-code-and-commit-review.md` R2-03：**lsd 占满单核 CPU，ufs_native_wait_us
    43.2s** → 根因为 UFS 同步读 1s 退避 + kern.maxvnodes=32768；修复后 wave1-r3 正常。
  - `docs/analysis/2026-10-28-ios26-icon-model-and-launchd-cache.md`：launchd 用
    `/System/Library/xpc/launchd.plist` 缓存 + boot-arg launchd_unsecure_cache=1。
- wh1stl3/UniXNU-nuwa（docs 列表）: 有 4 篇 lsd 文档（nuwa-lsd-stack-20261124*, nuwa-lsd-deep-20261124,
  nuwa-lsd-crash-pc-20261125）——他们在给 lsd 做 stackshot 工具（宿主候选，未上机）；
  nuwa-lsd-crash-pc：lsd SIGSEGV PC 在 libobjc objc_retain/objc_storeStrong（候选符号）。
  其它 nuwa: 无 SpringBoard 间歇 hang 的结论文档。

### 1.2 没找到的
- 没有任何仓库有「同一镜像随机 50/50 能否进桌面」的复现/根因文档（代码检索无直接命中）。
- 没有「launchd daemon startup ordering」的明确 issue 命中。
- GitHub issue search API 返回 422，未能做 issue 级搜索（代码/仓库搜索成功）。
=> 目前唯一可借鉴的是上列多个 port 的**同一等待点**（_LSCopyServerStore / lsd seeding）与
   k90 的「每次开机 = 首次开机」「lsd 占 100% CPU」两个旁证。

## 2. 同镜像多次启动对照实验（≥5 次）— V101C-BOOT-MATRIX

前提：不改镜像、不删数据库、不改用户态文件、不刷机（本轮只设计，等用户批准后才做）。
同一次 v101c 刷机后，boot sha 9a01d69c…、userdata sha cf246309… 全程不变；每轮之间不写盘。

### 2.1 每轮步骤（B1..B5，至少 5 轮）
1. 确认上轮已断电/重启，静置 ≥10s。
2. 冷启动 → 菜单 1（GPU console staging），**同一套 boot-args**（与 v101c 一致）。T0 = 按下 Enter/OEM 时刻
   （视频内以 menu 消失/第一行 `SWEET...` 的帧为 0）。
3. 全程录屏 **240 s**（≥180 s；要覆盖 90 s 和 210 s 两个 SMP 采样）
   → `report/matrix/B{i}-{outcome}.mp4`。
4. 结束判定：
   - **SUCCESS** = 出现锁屏（或桌面）→ 记 `T_lock = 首锁屏帧 − T0`；
   - **FAIL** = 240 s 仍停 console/logo → 记 `FAIL@240s`。
5. 不做任何修复；直接重启下一轮。记录顺序 effects（B{i-1} 的结果）。

### 2.2 每轮必记指标（与用户清单一一对应，含来源）
| # | 指标 | 来源/判据 |
|---|---|---|
|1| blob hash | `SWEET BLOB: block 0x800000 size 172113920 entries 271 hash 002af3fad6c6b5aa v2` / `SWEETDIAG: PROBE ... hash=002af3fad6c6b5aa` |
|2| stamp | `SWEET BLOB: stamp up to date`（或缺失 → 记 missing）|
|3| done / errs | `SWEET BLOB: done entries 271 files … errs 0`（末次 `...errs N [path]` 进度行也记）|
|4| mobileactivationd 是否崩 | 全视频数 `CRASH mobileactivation` 行数/首次时间；`exec mobileactivationd` 时间 |
|5| lsd PID/CPU/退出/重启 | `process lsd[<pid>] thread … caught burning CPU! … (% over ~Ns / Thread lifetime cpu …)`；`exec lsd` 次数与先后；不同 PID 的重现 |
|6| SpringBoard PID + 主线程完整栈 | `SMP SpringBoard[<pid>] slide 0x… mh 0x…` 头 + `SMP SpringBoard t0 pc … lr … sp … bt …`（每 90/210 s 次；要记未抓到）|
|7| backboardd 状态 | `SMP backboardd[<pid>]…` 采样是否在；`exec backboardd`；`SWEET SURF: backboardd create…` |
|8| 首次 SpringBoard surface 时间 | 最早 `SWEET SURF: SpringBoard create id …` 帧 − T0（注意 64 条日志全局上限 → 可能丢）|
|9| GPU 提交/完成计数 | `SWEET GPU … 5s: N submits (M missed), GPU busy … ms (..%), longest … us, mean … us; who …` 行，按 5s 段汇总；`a6_fence` 进度 |
|10| 是否进桌面 + 耗时 | 视频画面（锁屏/桌面帧） vs console 到 240s；`T_desktop` |

### 2.3 找「最早分歧」
把每轮归一化到 T0：每行带 `t=秒`。做 event list:
`{t, tag, value}`（blob done / exec lsd / exec SpringBoard / first SB surface / first lsd watchdog / crash 行 / SMP sample ...）。
比较成功轮 vs 失败轮：取每类事件首次出现的时间；找出**最先**出现统计差异的事件。
候选「分叉点」优先级：
1) `exec lsd` 到第一个 `SWEET SURF: SpringBoard create` 的间隔（成功=短/有，失败=无）；
2) lsd 是否发出 watchdog 99% 行（失败轮在约 91s 出现）以及出现前 lsd 的等待栈；
3) 90s SMP 的 SB t0 栈：失败轮是否 `_LSCopyServerStore` / `__NSXPCCONNECTION...`（成功轮可能在 runloop）;
4) `SWEET BLOB done/errs`、mobileactivation 崩溃（若两轮相同→排除）；
5) 启动到 `exec SpringBoard`/`exec lsd` 的先后相对次序；
6) GPU submits/完成计数（是否卡在 GPU 提交）。
产出: `report/v101c-boot-matrix.tsv` + `report/V101C-BOOT-MATRIX-ANALYSIS.md`。

## 3. v101d 纯诊断内核（设计，未编译未刷）
在 v101c（0401）基础上只加诊断，不改行为、不写盘、不改用户态文件、不加 SystemGroup 种子。

1. `bsd/dev/sweet_sample.c`
   - `sweetsample` 默认加 `lsd,mobileactivationd` → `SpringBoard,backboardd,lsd,mobileactivationd`
     （或命令行逐项 `sweetsample=...`，不改默认也行）。
   - 采样节奏：目前 90s 首采样、120s 一次（40 次）。改成 boot-arg `sweetsample_first=30`
     `sweetsample_every=30` 可配（默认保持原值），覆盖 boot 0→240s：30/60/90/120/150/180/210/240。
   - 采样前用一行 `SMPB <uptime_ms>`… 打时间。
2. `osfmk/kern/exception.c: sweet_sample_task()`
   - 把 per-thread 回链 16→32 帧，`line[400]`→`line[1024]`。
   - **主线程栈不被滚屏冲掉**：遍历时 `tn==0` 先单独存下来；在整块 sample 打印完后再额外
     重印 3 次 `SMPM <name> t0 pc … lr … sp … bt …`（单行，≤ ~900B）。
   - 临时把高频控制台日志静音 2 秒：新增 `int sweet_console_quiet_until`（tick），
     在 `sweet_gpu.c` 的 5s a6_log、`SweetSurface.cpp` create/sel 日志、SWEET FB/DSI 高频行前判断
     该变量并跳过；sample 时设置它。→ SMP 行留在屏上不被顶掉。
   - 每进程状态行 `SMPS <name>[pid] threads=%d utime=%llu stime=%llu state=%d`
     （`proc->p_stats` 等），用于 lsd CPU/退出信息。
3. 加一个只读 `sweet_diag` 快照（新 `bsd/dev/sweet_diag.c` 里已有 diag 框架）：
   - `SNAP <ms> SB_pid=… SB_t0_pc=… SB_surfaces=… first_sb_surface_ms=…`
   - `SNAP lsd_pid=… lsd_utime=… lsd_starts=… mobileactivationd_crashes=… backboardd_alive=…`
   - GPU: `gstat_n/gstat_missed/gstat_busy`（已有）→ 输出累计 submits/completed
   - 时间基准 uptime ms。每 10s 打一次（与 SMP 错开），每行 mark `t=+秒`。
4. 不改：`sweet_sample_task` 不写盘；不改 launchd/USER 文件；无 SystemGroup 种子。
5. 若用户批准构建：本地改动 → GitHub Actions 同一 workflow（0402 patch），产物只用于诊断。
   `sweet_sample` 的 SMP 行在 0.5-1 fps 录屏下可靠可见（采样后静音+重印）。
