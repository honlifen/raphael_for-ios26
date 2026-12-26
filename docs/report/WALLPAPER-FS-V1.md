# wallpaper-fs-v1（v67）· 2026-12-23 18:43 · 已构建，未上机

## 根据 v66（wallpaper-diag-v2）确认的事实

- walldiag p0 (t≈33s): SpringBoard(28) / PosterBoard(106) / duetexpertd(109) / chronod(100) / dasd(67) /
  backboardd(58) 全部 `TMPDIR=/var/mobile/tmp`、`HOME=/var/mobile`；mobileassetd(115)、pkd(192) TMPDIR 空
- seen：PosterBoard 1、duetexpertd 1、mobileassetd 1、dasd 1、pkd 1、backboardd 1、chronod 1；
  CollectionsPoster 0、PhotosPosterProvider 0、MercuryPosterExtension 0、iconservicesagent 0
  → p0 时壁纸扩展还没起（未验证扩展间竞争，只证明了"共享"）。
- /var/mobile/tmp 下大量 `NSIRD_tsd_*`；PRBPosterExtensionDataStore 存在；PluginKitPlugin 容器很多。
- v66 = A 组基线（共享 TMPDIR）。

## 这次改了什么（wallpaper-fs-v1 的三个文件，全在 0x800000 的 35-block blob）

`/sdcard/Music/raphael26/build/wallpaper-fs-v1.simg`
**143,412 B，sha256 `6bb423eac587152807aca2af800c9fe2b21512558198f3af878566a8eadb19a4`**（FNV `d65e3f50613625e6`）

1. **`/usr/local/lib/libhot_wallfs.dylib`**（69,424 B，Objective-C，clang+iPhoneOS16.5.sdk+ldid -S）
   constructor：
   - 仅当自身 `getenv("TMPDIR")` 是 `/var/mobile/tmp`（共享）才动作；
   - bundle id = NSBundle mainBundle.bundleIdentifier；
   - 在 `/private/var/mobile/Containers/Data/PluginKitPlugin/*/.com.apple.mobile_container_manager.metadata.plist`
     的 `MCMMetadataIdentifier` 里查自己的容器（**不凭 HOME 推导**）；
   - `mkdir(<container>/tmp,0700)` + chmod；`setenv("TMPDIR", <container>/tmp,1)`；
   - 打日志：`SWEET WALLFS: start pid=… TMPDIR=… bid=…`、`before: NSTemporaryDirectory=… confstr=… NSHomeDirectory=…`、
     `container match …`、`set TMPDIR -> … (NSTemporaryDirectory now …)`（验 Foundation 实际取值有没有被缓存）；
   - 自测（同一 tmp）：create → write → rename → unlink 各步返回 errno（`selftest create_fd=… rename=… unlink=…`）。
2. **`/private/var/local/inject.conf`**（818 B）：原 285 B 的 6 行不动，**追加一行**：
   `/usr/local/lib/libhot_wallfs.dylib` + 24 个海报 appex 可执行名（CollectionsPoster、PhotosPosterProvider、
   MercuryPosterExtension、ClockPosterExtension、DynamicBackgroundPosterExtension、GradientBackgroundPosterExtension、
   AvatarPosterExtension、LegacyPoster、LoadingPoster、AmbientPhotoFramePosterProvider、MonogramPosterExtension、
   InfographPoster、EmojiPosterExtension、GradientPosterExtension、AegirPoster、ExtragalacticPoster、KaleidoscopePoster、
   PridePosterExtension、RhizomePoster、Unity2025Poster、UnityPoster、WeatherPoster、
   WallpaperDiagnosticExtension、WallpaperSettingsIntents）。
   kernel `exec_inject_env`（kern_exec.c）按可执行名匹配 → 只这些扩展进程拿到 DYLD_INSERT_LIBRARIES；其他进程不变。
3. **`/private/var/local/bin/walldiag`**（68,192 B）v2：
   - wd() 现在同时写 `/private/var/local/walldiag.log`（append）→ p0/p1/p2 日志持久化，不怕 UI 覆盖；
   - 原 3 次 pass（25/55/85s）不变；
   - 之后 `watch_extensions()`：每 2s 查一次进程表，等 **CollectionsPoster / PhotosPosterProvider /
     MercuryPosterExtension / ClockPosterExtension** 出现 → 立刻再 `dump_procs()`（含它们的 KERN_PROCARGS2
     → 真实 TMPDIR/HOME）并打 `watch: <name> appeared ~Ns after start`；最长等 900s。

**未动**：kernel、mtl2-clients（仍是 tailfix 的 -PosterBoard 状态）、launchd.plist（仍是 diag-v2 的 635 作业），
GPU、HEIC、RenderBox 均未碰；Wi-Fi/EFS/图标修复保持。

## 上机（v67）步骤（等确认）

1. `fastboot flash userdata wallpaper-fs-v1.simg` → reboot → V56 菜单 1 → 录 ≥180s。
2. 到桌面后 → **Settings → Wallpaper** → 等几秒（触发扩展）→ 再退。
3. 看 console /（录屏）：`SWEET WALLFS: …`（扩展被注入时）、`SWEET WALL DIAG p2: watch: CollectionsPoster appeared …`
   后续 procargs 看它们的 TMPDIR 是否变成各自的 PluginKitPlugin 容器 tmp。
4. A/B 对照：A = v66（共享 TMPDIR，进新墙纸页→SpringBoard 崩）  vs  B = v67（独立 TMPDIR）。
   对照：预览、桌面/锁屏、PosterBoard 崩溃次数、respring 稳定性。

**回滚**：重 flash `wallpaper-diag-v2.simg`（sha 96e15aa0…，回到 v66 基线）；再早的 `tailfix.simg` 亦可。

## v67 上机（18:49）+ 发现的 diag bug → wallpaper-fs-v1b

- 录屏 91.6s：进了 Settings→Wallpaper 的「新墙纸」页（两张空卡）；到片尾 92s 仍在页面，**未再出现 SpringBoard 崩溃**
  （v65 是 diag-v1；本 baseline 没在 v66 进过该页，不能归因）。
- 全片找不到 `SWEET WALLFS` 行。
- **bug**：XNU p_comm 只有 MAXCOMLEN=16 字节（CollectionsPoster 17、PhotosPosterProvider 20、
  MercuryPosterExtension 22、ClockPosterExtension 20 全被截断），walldiag 的 name_match 用 full-length 比较 → 永不命中，
  watch_extensions 从未触发，v66/v67 的 seen 0 不可信。已改按 strlen(comm) 前缀比较。
- 增加日志回读：walldiag 启动时把上一轮 /var/local/walldiag.log、/var/local/wallfs.log 的 WALLFS/watch 行打到 console；
  dylib wl() 也 append /private/var/local/wallfs.log。
- 新镜像 wallpaper-fs-v1b.simg：143,412 B，sha256 00f0733c7dec107b743af8048bfe34d370ef62d64ae5999e5a41c83e5725d1af。
