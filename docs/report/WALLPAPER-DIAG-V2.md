# wallpaper-diag-v2（2026-12-23 17:39，已构建，未上机）

按用户的新顺序：**先把 diag-v1 的改动还原回去（PosterBoard 重新排除 GPU），再加 TMPDIR / 服务状态诊断。**

## 内容（SWBLOB1 @ userdata block 0x800000，300 blocks，10 entries）

| 文件 | 内容 |
|---|---|
| `/private/var/local/mtl2-clients` | **还原为原样**（64B，含 `-PosterBoard`）→ PosterBoard 回到无 Metal 的 CPU 路（diag-v1 之前） |
| `/System/Library/xpc/launchd.plist` | hotfix 的 634 作业版本（**去掉** diag-v1 给 PosterBoard 加的 SWEET_MTL2_CONSOLE env）+ 新 job `com.sweet.walldiag` → 635 |
| `/private/var/local/bin/walldiag` | 新编译的 C 诊断程序（arm64 iOS，ldid -S，68,080B） |

`/sdcard/Music/raphael26/build/wallpaper-diag-v2.simg`
**1,228,852 B，sha256 `96e15aa002700497e901bd4036f37a1984ae97f698cda95967927e469ce3904e`**（FNV `442e61fb4977cccf`）
生成脚本：`gpu-audit/make_wallpaper_diag_v2.py`；源码 `gpu-audit/wallpaper/walldiag.c`。
**回滚**：重 flash `tailfix.simg`（c1478790…）→ 已知好状态；或 flash `wallpaper-diag-v1.simg` 回到 diag-v1。

## walldiag 输出（/dev/console，前缀 `SWEET WALL DIAG pN:`；3 次：t≈25/55/85s）

每次 dump：
- 自身 `getenv("TMPDIR")`、`confstr(_CS_DARWIN_USER_TEMP_DIR)`
- `stat`/`ls`: `/var/mobile/tmp`（最多 40 项）、`PFTemporaryDirectory`、`/private/var/mobile/tmp`
- `PRBPosterExtensionDataStore` 是否存在
- `KERN_PROC_ALL`：全部进程（comm pid ppid uid），并汇总
  `seen SpringBoard/PosterBoard/CollectionsPoster/PhotosPosterProvider/MercuryPosterExtension/duetexpertd/mobileassetd/dasd/pkd/backboardd/chronod/iconservicesagent/WallpaperSettingsIntents` 的计数
- 对每个命中进程 `KERN_PROCARGS2`：`argc argv0 TMPDIR=[…] HOME=[…]`
  → 直接回答「PosterBoard、SpringBoard、CollectionsPoster、PhotosPosterProvider 是否共用 /var/mobile/tmp」
- `PluginKitPlugin` 数据容器数 + 其中有不少有 `tmp/`

（`KERN_PROCARGS2` 从环境区读 TMPDIR；如无权限会印 errno。）

## 源码侧要知道的

- xnu 源码里没有 TMPDIR 设置点（它是 launchd / posix_spawn 的 env）；我们没法从主机进一步确认，得靠上面 dump。
- 我们已有一个 `libhot_appfix.dylib`（inject_appfix.m 522-550 行）会把 **app 进程** HOME/CFFIXED_USER_HOME/TMPDIR 重定向到
  `/private/var/mobile/Containers/Data/Application/<bundleid>/tmp`；但它覆盖的是 `inject.conf` 里列的
  backboardd/SpringBoard/containermanagerd/akd/cdpd 等，**不包括壁纸扩展** → 扩展很可能就是 iDroid 说的
  `TMPDIR=/var/mobile/tmp` 共享。
- iDroid #4537 的对照：共享 → SpringBoard 4 次 abort / PosterBoard 2 次（21 次 respring）；独立 → 0。
- iDroid #4387/#4512（PosterBoard contentsURL nil abort）的修补是 24B156 地址，我们 23F84 需要另外定位；
  先看 v2 的 dump 能证实哪一条。

## 上机步骤（待用户确认）

`fastboot flash userdata wallpaper-diag-v2.simg` → reboot → V56 菜单 1 → 录 ≥180s。
到桌面后（不用进设置）：等 90 秒（让 3 次 dump 走完），再进 Settings→Wallpaper 看同一套现象是否还复现
（现在应 ≥ 回到 diag-v1 之前的「进新墙纸页」行为）。
看 console 里的 `SWEET WALL DIAG` 行。

## v66 上机结果（18:32）

- 81.2s 录屏；walldiag p0（t≈33s）捕到，p1/p2 被 UI 盖住。
- TMPDIR 共享确认：SpringBoard(28)、PosterBoard(106)、duetexpertd(109)、chronod(100)、dasd(67)、backboardd(58)
  都是 `TMPDIR=/var/mobile/tmp`、`HOME=/var/mobile`；mobileassetd(115)/pkd(192) TMPDIR 空。
- seen：PosterBoard 1、duetexpertd 1、mobileassetd 1、dasd 1、pkd 1、backboardd 1、chronod 1；
  CollectionsPoster 0、PhotosPosterProvider 0、MercuryPosterExtension 0、iconservicesagent 0（未进壁纸页）。
- proc total=198；/var/mobile/tmp 有大量 `NSIRD_tsd_*`；PRBPosterExtensionDataStore 存在；PluginKitPlugin 容器多。
- → iDroid #4537 的「共享 TMPDIR」假设成立，进入 wallpaper-fs-v1。
