# wallpaper-k90-crashdiag（v69 黑屏诊断）+ wallpaper-k90-png-v1 · 2026-12-23 19:50

## 0. 先纠正：SMP SpringBoard 线程 dump 不是崩溃

源码 `bsd/dev/sweet_sample.c`：内核线程 `sweet_sample_thread` 按 boot-arg `sweetsample`
（默认 `SpringBoard,backboardd`）**开机 90 秒后第一次采样，之后每 120 秒**，每个线程打
`SMP name[pid] tN pc ... lr ... sp ... bt ...`，并先打 `SMP --- sample N`。
→ v69（和 v65）在 ~91s 出现的 `SMP SpringBoard t1..t35 …` 是 **采样器**，**不能说明 SpringBoard 崩了**。
v69 全片也没有 `CRASH SpringBoard` / `CRASH PosterBoard` 行（只有 MessagesBlastDoor 的一堆老崩溃）。
**「进设置→墙纸 后全黑」的真实原因仍未定**。

## 1. wallpaper-k90-crashdiag.simg（已构建，未上机）

`/sdcard/Music/raphael26/build/wallpaper-k90-crashdiag.simg`（**v2，19:54 重建**）
**147,508 B，sha256 `6af270fd85f4100dfc10ac9c75c62805ec985a1e25edcde60ef0eff922534b35`**
（36 blocks，10 entries）——在 v69 状态上加以下文件（无行为改动，另含 libhot_wallfs 69472B 的 diag-only 版）：

1. `/private/var/local/bin/walldiag` v3（68,688 B）新增：
   - `dump_sweetdiag()`：读 sysctl `kern.sweet.crashes`（总崩溃数）、读 `/dev/sweet-diag` JSON →
     追加写 `/private/var/local/sweetdiag.log`（a 模式，t=时间戳分隔），并打印 `crashes_total`、
     display power_on/swaps_total/backlight、gpu window_5s{submits,busy_pct}/recoveries/faults/fence_submitted 等字段、pids now 行。
     watch 循环里每 30s 也调用一次。
     该 JSON 的 recent_crashes 每条含 seq/uptime_ms/pid/sig/name/code/subcode/**pc/lr/sp/fp/far/slide/mh/bt[]**
     → 即「异常类型/PC/LR/主线程调用栈」的持久化记录。
   - `dump_mtl2log()`：读 `/private/var/local/mtl2.log`，把含 PosterBoard/Mercury/device/listed/pipeline/sample
     的行打回 console → 用来**确认 PosterBoard / Mercury 真的拿到 Metal device**（不只凭 mtl2-clients）。
   - watch 循环新增 pid 监视：SpringBoard / PosterBoard / backboardd 的 pid 变化 →
     `watch pid: X old -> new (gone|appeared|restarted) at ~Ns`（已含 消失/重现 时间）。~90s 起每 2s 一次。
   - 原有 dump（p0/p1/p2 dump_procs/KERN_PROCARGS2）与 TMPDIR 部分照旧。
2. `/private/var/local/inject.conf`：在 libhot_wallfs 那一行末尾加 ` PosterBoard` → 该 dylib 的 constructor 对
   **PosterBoard** 只做 `setenv(SWEET_MTL2_CONSOLE,1)` 后立刻 return（**TMPDIR 不动**，打 diag-only 行）→ 不引入变量。
3. `/usr/local/lib/libhot_wallfs.dylib` 69,472B：PosterBoard 分支只开 console 日志、提前 return。

**回滚**：flash `wallpaper-k90-metal-v1.simg`（a612aed6…）回 v69；或 `wallpaper-k90-metal-v1-rollback.simg`
（82a14650…）回 v68。

## 2. wallpaper-k90-png-v1.simg（已构建离线，独立开关，未上机）

`/sdcard/Music/raphael26/build/wallpaper-k90-png-v1.simg` **73,780 B，sha256
`1c588d35dc0578909f22c25241a499c430a40f32209f3a815232424161dba09e`**（18 blocks，8 entries）
- 新 `/usr/local/lib/libhot_wallpng.dylib` 67,904 B：constructor `objc_getClass("PUIImageOnDiskFormat")` →
  `class_getClassMethod defaultATX → png_format`，`atxWithBlockSize:twiddling: → png_format_sized`
  （K90 bo35 `inject_posterboard.c` 同款），打印 `SWEET WALLPNG: swizzled …`
- inject.conf 增一行：`libhot_wallpng.dylib` + PosterBoard SpringBoard + 24 个 poster appex 名
- 基于 crashdiag 的 inject.conf（两者可先后叠加）
- 注意（还没做）：已有 `.atx` 快照缓存需失效/重生成（K90 的 bo35 也是新快照用 PNG；旧文件由读取方按 bytes 判格式）。

## 3. MSAA 版（wallpaper-k90-msaa-v1）—— 尚未 build，等「Mercury 确实进入渲染」再上

设计已记在 WALLPAPER-K90-COMPARE.md：`NativeBridgeMetalFrontend.mm` render pass attachment
（1394-1413）没有 resolveTexture；`NmbPassAttachment` 无 resolve 字段。
需加 `HOTMETAL_WALL_ONE_SAMPLE=1`（仅 Mercury）→ texture/pipeline sample→1，带 resolve 的通道直接画进
resolve texture + 填 `NmbPassAttachment` resolveTexture/resolveLevel/resolveSlice/resolveDepthPlane。


## v2 附加确认（19:55）
- walldiag.log(a)、sweetdiag.log(a)、mtl2.log(O_APPEND,预建 0B 0666) → 黑屏后持续写、重启不覆盖。
- PNG v1 的 inject.conf 1388B = crashdiag 830B + png 一行（startswith 验证）→ 不覆盖 crashdiag 诊断。

## 21:16 · wallpaper-k90-png-v2（png-v1 + 计数日志 + 快照扫描）

`sdcard/Music/raphael26/build/wallpaper-k90-png-v2.simg` 143,412 B, sha256
0c7373072bddfa2fbc0ff78ea84cdb618cabbd5fde5902657c5abf5a38981065 (35 blocks, 10 entries)
- libhot_wallpng 68208 B (c5cea68d…): init/swizzled 日志 + 每方法调用计数 + 结果类（前 30 次）
  → console + /private/var/local/wallpng.log
- walldiag 68880 B (d9540915…): + scan_snapshots() → `snapscan:` (旧 ATX 快照是否还在/路径)
- inject.conf 1388 B = crashdiag 830 前缀 + 1 行（验证）

## 21:56 · wallpaper-k90-png-v3

`build/wallpaper-k90-png-v3.simg` 163,892 B sha256 b5ffc15bd3a4e9da686bce5877993f800c35fce43093c0814ed816e232086bef,
40 blocks 10 entries. png-v2 的 libhot_wallpng (c5cea68d) + inject.conf 1388 同前；walldiag v4 (86656, 0c55835b)：
BOOTROUND / PREVBOOT 读 wallpng.log / cfgscan / pngstats(解码是否全黑) / watch ext GONE+metal。
回滚: wallpaper-k90-crashdiag.simg (6af270fd) → pre-png v70；wallpaper-k90-png-v2.simg (0c737) → 上一轮。
