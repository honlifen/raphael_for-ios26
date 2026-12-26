# v101c 随机卡 logo — 第二轮源码调查与实验修订（2026-12-25 15:30）

## 1. Boot SHA 纠错：d5504778 → 03c5fbae → 9a01d69c
v101c 的 boot 在 10:20–11:05 之间先后打了 3 次；**只有 9a01d69c 是最终刷入并工作的那个**。
- `d5504778…a10c`（10:20 第一版）: 换了 v101c 内核（kernel sha c2c09f9c…），但没重编 UEFI 固件 ->
  固件内嵌的 transport.fat FULL_CRC 还是旧 v56 的 → 校验失败，掉进 `Raphael V56 NO PAYLOAD` fallback 菜单。
  11:00 用户首次刷它 → 看到 NO PAYLOAD。
- `03c5fbae…e936`（10:55 第二版）: 重编了 UEFI（fd_sha f495c473…）→ 但在之后又跑了一次 `prepare.sh`，
  mcopy 改时间戳 → transport.fat 字节变 → CRC 又和固件里的不匹配 → 仍是 NO PAYLOAD（11:05 诊断）。
- `9a01d69c…9e87`（11:05 第三版）: 不再跑 prepare，直接按当前 transport.fat（crc a39b4887 == FULL_CRC）
  重跑 UEFI build（fd_sha fca5e818…）→ pack → verify PASS。**11:30 起刷入并一直沿用**。
  `report/v101c-entry.json`、`report/V101C-VALIDATION.md`、PROGRESS 11:05 条目都有记。
→ 结论：之前计划写的 9a01d69c 是对的；d5504778 是弃用第一版（其 hash 只应视为历史中间产物）。
  需要更正的是 `V101C-VALIDATION.md` 的表里还残留 d5504778 一行（当时表中未回填更正），下文附更正注。

## 2. 观察时间修订
- 每轮观察：**≥600 s**（不是 240 s；实机成功启动也可能要 5–6 分钟）。
- 至少一轮未成功时 **延长到 1800 s** 才判 FAIL。
- 依据见 §3（nuwa 实机：t=964 s 还在等；t=1292 s 才发生变化）。

## 3. nuwa seed-ownerfix 20261214 的四个时间点（已读原文）
文件: wh1stl3/UniXNU-nuwa docs/nuwa-seed-ownerfix-20261214.md（2026-12-14 实机）
- **t=264 s**: SpringBoard 全线程等 `_LSCopyServerStore→_LSContextInitCommon→_LSApplicationRecord`，
  SBW wait age=145839 ms；lsd 在 `MIFilesystemScanner _scanAppsDirectory → MIPluginKitBundle validateBundleMetadata → MIMachOFileIterate…`
  逐目录扫 App/Mach-O（未卡锁）。
- **t=420–480 s**: lsd 到 per-bundle 的 `MIInstalledInfoGatherer/MIInstallationIdentity`：
  栈 = `_semaphore_wait_trap → __dispatch_semaphore_wait_slow → libMobileGestalt → __GenerateBuiltInAppInstallSessionID → MIInstallationIdentity → …populatePlaceholderRecordValues`
  (t=434 还切到 MG 的同步 XPC 分支 `xpc_connection_send_message_with_reply_sync → __MGSSetLazyFuncs`).
  SBW wait age 302→362 s，未完成。
- **t=912–964 s**: lsd 在 ICL 的 `__GetEligiblePersonaForBundle → MIContainer containerWithIdentifier` XPC
  与 MobileGestalt semaphore 间来回；SB 仍然全部线程等；`SBW last RECV age=598288 ms`。
  到 964 s 仍未完成。
- **t=1292–1352 s**: SpringBoard 终于离开等待、随后 **t=1294 首个 CRASH p25 SpringBoard sig6**：
  `NSInvalidArgumentException: -[__NSSetM removeObject:]: object cannot be nil`，
  `-[SBApplicationController _loadApplications:remove:]+0x70`（`_systemAppInfo == nil` 未判空，nvwa sb_fixup 就是 NOP 这里）；
  之后 p25/p313/p322 SpringBoard 连续 sig6，`p310/p323 mobileactivationd sig5` 是连带…
- 判读：这条链是「lsd 建库极慢（>21 分钟）+ SpringBoard 等 LS 锁」；**不是死锁——lsd 一直在推进/换阶段**
  (t=264 目录扫描 → t=420 身份生成 → t=912 容器/MG)，只是极慢。到 1292 s 后 SB 启动又遇 nil 竞态。
  → 观察需要 ≥600 s，1 轮 ≥1800 s。

## 4A. K90 every-boot-is-first-boot — 原文档/commit/修复代码
- 原文档: iola1999/hackios-redmi-k90-annibale `docs/analysis/2026-10-31-every-boot-is-first-boot.md`
  - 引入 commit `902fbb8454`（2026-10-30 21:13 UTC，“开机图标的根因与开机种子：每次开机 /private/var 都是空的”）
  - 后续 `c1737b5efc`（10-30 22:16 “图标缓存保留、REST 默认打开…”）；11-14/11-15 仅文字润色。
- 根因: `userland/src/init.c` 的 `mount_writable`: **每次开机新建一个 ramfs 挂 /private/var**，
  只有 `etc/var.skel` 列的空的目录。真机 /private/var 跨重启保留，这里每次都像刷机后第一次开机：
  LaunchServices 要从头建 database，iconservicesagent 从头画图标缓存。是设计导致，不是 bug。
- 修复 (代码):
  - `userland/src/var_store.c`（+ `var_store_acl.inc`、`var_store_stamp.inc`）: `save/load/watch/show/erase`；
    `/private/var` 打包成归档存到 darwin 分区/DSU store 两槽（各 2GiB，后改 `/dev/rufs_dsu_store`），
    load 先验 CRC 再展开；boot-arg `var_store=1`；init 里在挂 /private/var 之后 load。
  - 也支持 `etc/var.seed`（在根镜像里、由一次稳定启动的 `var_store save FILE` 打的包）→ init load 时不带文件就用它；
    `tools/k90auto/package.py SEED=` 把种子放 `etc/var.seed`；`cycle.py --seed FILE` 加 `var_store=1`。
  - 权限: var_store 保存/恢复 uid/gid/mode + xattr；`var_store_acl.inc` 去掉「继承来的访问控制表」
    (containermanagerd 把系统容器目录建为 mode 0、uid -2、ACL `com.apple.system.Security` 放行)；
    目录权限和 xattr 在加 seed 之后才正常。
  - 相关 userland commits: 70a71588 (10-30 21:12Z 初始种子导入), 682abf1d (22:16 ACL), 6313d6ab (11-05 dsu_store),
    601e0feb (11-05 var.skel 重复), 后续 fcaf0f55 等。
- **与 raphael 对比**: raphael 的 userdata/根是磁盘上的 HFS 卷（root-v31j.simg，`rd=ufsroot0 ufsrw=1 rootrw=1`），
  不是每次 new 的 ramfs → **没有 K90 的 every-boot-is-first-boot**。我们的 /private/var 树 18562 条在 catalog 里，
  有 `.../mobile/Library`（14 个子向）、`private/var/db/lsd` 等现成目录；blob 的 .blob-stamp 也持久
  （重编/重启不会每次重 apply），可佐证写入能持久。故不能照搬 K90 的 var_store seed 方案。
- 相同点: **lsd 的数据库目录现在是空的**（见 §6）；第一次 boot 仍要做一次「首建」。
  但只有一次，不是每 boot。

## 4B. ios-fajita GPU warm-up guard
- 文档: edi194/ios-fajita NOTES-FAJITA.md（2026-10-30 各段；`grep warm-up`）
- 现象链: SpringBoard t0 `_LSContextInitCommon→_LSCopyServerStore`(等 lsd)；
  lsd t0 `_LSInstallProgressService performJournalRecovery → dispatch_sync_f_slow`；
  lsd t1 `MIInstallationIdentity → libMobileGestalt → dispatch_semaphore_wait_slow` →
  「**GPU 设备一旦在 boot 出现，lsd 首建 seeding 就完不成**；没有该 service 时 UI 能起来」。
- 已提交的 kernel 版: `xnu/patches/0177-fajita-metal-plugin-delay.patch`
  commit `bc6ad73769`（2026-11-02 12:02Z "metal: publish the accelerator service after a delay (metalplugindelay)"）。
  实现: `iokit/Kernel/arm/SweetFramebuffer.cpp` AppleCLCD 加 `IOTimerEventSource *fAccelTimer`/`IOAcceleratorES *fAccelPending`；
  boot-arg `metalplugindelay=N` → 不在 start() 里立刻 `sweet_publish_accel()`，而 `fAccelTimer->setTimeoutMS(N*1000)` 后再 `sweet_publish_accel`
  （之后 clients 仍能拿到）； N=0 保持原行为。
- 用户态 warm-up guard: 只在 NOTES 里记载（把 SweetBGMTL.bundle 的 `src/bgmtl.m`：
  `clock_gettime(CLOCK_MONOTONIC) < 120s → 从 -initWithAcceleratorPort: 返回 nil`，日志
  `"declining: system is %ld s old (warm-up guard)"`，否则 lazy device）；**仓库里没有可查的 commit/源码**
  （Chlorophyll upstream 也被 archive，没此改动）。对照证据: 有 guard 的 boot（console125-guard / next8）
  到 UI；无 guard(console124-lazymetal/next7) 黑屏，同栈同 lsd seeding stall；t=16s backboardd declining→UI 起，
  之后 847s 拿到 device。后来 (11-14?) 有个无 guard 的慢 boot (t=162s CA 才问) 也能过 → 说明 **timing race**。
- 对 raphael HotMetal2 的适用性（评估，不盲搬）:
  - 同一个“boot 早期就注册 accelerator → 可能抢 lsd seeding 时序”的模式，在我们这里是 `sweetgpu=1 hotmtl=2`（SweetAccelerator + HotMetal2）
    + `sweetfb_gpustage=1`。可通过 **菜单 4（CPU quiet, sweetgpu=0 hotmtl=0） vs 菜单 3（GPU quiet, sweetgpu=1 hotmtl=2）** 直接对照检验。
  - 若菜单3 比菜单4 更常卡 → 支持 GPU 时序假说；之后可照 fajita 做「延迟 accelerator publication」的参数（我们等价机制是
    `sweetfb_gpustage`/`sweetfb_gpukick` 等，没有现成 metalplugindelay 参数），需要新 patch（v101d 或改动）——但本轮不做。
  - 若菜单4 也卡/一样 → 否掉 GPU 这个变量，转 LS/lsd 线。
  - 不能直接搬 fajita 的 SweetFramebuffer 补丁：架构不同（我们是 SweetAccelerator 发布,不是 AppleCLCD 里 registerService）。

## 5. 菜单 1/2/3/4 对照实验（现有菜单，不改）
读取 v101c unixnu.toml 的 args 逐 token diff（全部 60/60/59/57 token，其余完全相同，含 sweet-blob=0x800000）：
| 菜单 | 与上一行不同 |
|---|---|
| 1 gpu_console_stage | 基准: -v, sweetfb_noconsole=0, sweetgpu=1, hotmtl=2, sweetgpufreq=6, sweetfb_gpustage=1 |
| 2 gpu_console_direct | 1 换成: sweetfb_gpustage=1 → sweetfb_gpukick=1 (仅 1 token) |
| 3 gpu_quiet_stage | 1 去掉 `-v`；sweetfb_noconsole 0→1（仅这两处） |
| 4 cpu_quiet | 3 去掉: sweetgpu 1→0, hotmtl 2→0, 无 sweetgpufreq, 无 sweetfb_gpustage |
- 混杂因素: 
  - 1 vs 3: 同时变 `-v` 与 `sweetfb_noconsole`（都属 console 噪音；不可拆开，记作「console 组」一个因素）。
  - 3 vs 4: 同时变 4 个 token（sweetgpu/hotmtl/sweetgpufreq/gpustage）= 整个 GPU 栈一个组因素。
  - 1 vs 2: 1 token 干净（gpustage vs gpukick，两种 GPU 展示路径），可作为 GPU 路径对照。
  - 4 的 CPU 渲染路径**不是**无 GPU 的原生路径? 4 只是 sweetgpu=0 hotmtl=0，GPU 驱动不载。
- 建议实验（同一 v101c 镜像、每轮 ≥600s，≥5 轮/格；随机顺序）：
  - 优先: 菜单3 vs 菜单4 各 ≥5 次 → 主要对比量「GPU 栈有/无」（单组因素）。
  - 辅: 菜单1 已有一次成功/多次结果 → 作 console基线; 菜单2 1–2 次看 gpukick 路径(不是主对比)。
  - 判定: 每轮 outcome（锁屏时间/FAIL）；key 时间点: exec lsd、lsd 停等栈(SMP)、SB t0、watchdog、first SB surface、GPU 5s 行。
  - 其他都相同（同镜像/同 blob/同启动 args 除上述）。不能把「菜单1历次记录」与「菜单3/4新记录」直接比较（console 噪声/时间不同）；要同批随机。
  - 另: 菜单4 CPU quiet 没有 -v，只能靠 final UI 判定；建议 600s 到 1800s。

## 6. v101c 271 条复核：LS/MobileInstallation/FrontBoard/缓存目录的创建者与可写性
- 271 = 70 catalog(旧有, 还原 v31j 原 uid/gid/mode) + 201 explicit(新).
- 70 catalog: 主要是 v101b 被一律 chown 0:0/chmod 755 的路径；v101c 恢复原值:
  /private/var/mobile 501:501 0711、mobile/Library 501:501 0711、mobile/Library/Preferences 501:501 0755、
  Keychains 501:64 0775 等; /Applications 0:80 0775; /private/var/db/timed 266:266 0750;
  /private/var/local 0:0 0777; /System/Library/xpc/launchd.plist 0:80 0644. 其余 0:0 0755。**无 PRESERVE, flags 仅 0/4**。
- 201 new: 120 /private/var/local(各类 bin/log/fw), 21 /private/var/mobile(...SpringBoard壁纸等),
  3 SystemGroup(只 installcoordinationd 子树: systemgroup.com.apple.installcoordinationd + Library +
  Library/InstallCoordination), 6 /private/var/db(timed 等), 6 /private/var/preferences, 其他 系统目录...
  **没有**任何 LaunchServices / MobileInstallation / FrontBoard 的条目/目录。
- 现状 (v31j catalog):
  - /private/var/mobile/Library/Caches 存在 501:501 mode 448(0700) 空(0子); /private/var/db/lsd 存在 501:501 493(0755) 空;
    /private/var/containers/Shared/SystemGroup 0:0 0755 空; 无 systemgroup.com.apple.lsd.iconscache / mobilegestaltcache;
  - /private/var/mobile/Library/MobileInstallation: 不存在；/private/var/mobile/Library/FrontBoard: 不存在；
  - launchd/cache 相关: `/System/Library/xpc/launchd.plist` (v101c 改成 0:80 0644) 存在；launchd_unsecure_cache=1。
  - 谁创建: lsd → /private/var/db/lsd 的 LS db（501:501 可写）; containermanagerd → SystemGroup 容器（需 root）;
    iconservicesagent → systemgroup.com.apple.lsd.iconscache (root SystemGroup 内; 现在缺失);
    MobileInstallation/FrontBoard 目录（若需要）本应由各自 daemon 在 mobile:501 的 Library 下建 →
    v101b 时 Library 是 0:0 0755 不可写；v101c 已恢复 501:501 0711 可写（但有没有真建需实机）。
  - 结论: 可写性 v101c 已恢复；目录缺失/空 = 首次 boot 需创建，不是权限 deny 的已知证据。
- 待验证: 实机观察文件是否被创建（不从设计猜）。

## 7. 不预设结论（待验）
不能预设 lsd 死循环/GPU 故障。必须区分：
(a) 正常慢建库（lsd 逐目录推进，栈总在变 → 只要等就成功）;
(b) 重复建库（每 boot 从空/空 cache —— 若是，检查 DB 是否留存）;
(c) 时序竞争（同镜像随机成功；看成功/失败最早分歧）;
(d) 同步等待（SB _LSCopyServerStore 是正常机制，不=死锁）;
(e) 真死锁（同线程栈数分钟完全不变 + dispatch_group_wait 无限 + 无 I/O 推进）。
本轮的实验设计以「先分叉时间点」判断，不提前归因。
