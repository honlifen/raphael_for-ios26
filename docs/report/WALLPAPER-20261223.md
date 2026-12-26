# 壁纸黑屏专项 · 源码调查 + wallpaper-diag-v1 · 2026-12-23 16:50

基线：V56 / 菜单 1 GPU console (staging)，userdata = userdata-full + hotfix + efsfix + tailfix
（0x800000 现在是 tailfix.simg，sha c1478790…）。
状态：图标、渲染、Wi-Fi 正常；**壁纸全黑**。

## 1. 壁纸组件盘点（root 目录 catalog `v31j/catalog.txt`，实际镜像为 v31j 底卷）

| 组件 | 条目数 |
|---|---:|
| `/Applications/PosterBoard.app/` | 183 |
| `/System/Library/PrivateFrameworks/PosterBoard.framework` | 67 |
| PosterKit / PosterFoundation / WallpaperKit | 64 / 4 / 59 |
| ExtensionKit Extensions: PhotosPosterProvider.appex / CollectionsPoster.appex / MercuryPosterExtension.appex / ClockPosterExtension.appex | 74 / 60 / 147 / 61 |
| `/Library/Wallpaper`（含 Collections） | 1494 文件 |

- launchd.plist（我们现用的 634 作业版本）里：`/System/Library/LaunchAngels/com.apple.PosterBoard.plist`（程序
  `/Applications/PosterBoard.app/PosterBoard`，UserName mobile，RunAtLoad false，Mach service
  `com.apple.posterboardservices.services`）在；`com.apple.contacts.postersyncd.plist` 也在。
- `AppExtensions` 表 728 项里含 15 个 poster/wallpaper 相关 appex：
  WallpaperDiagnosticExtension、AmbientPhotoFramePosterProvider、AvatarPosterExtension、ClockPosterExtension(×2)、
  CollectionsPoster、DynamicBackgroundPosterExtension、GradientBackgroundPosterExtension、LegacyPoster、LoadingPoster、
  MercuryPosterExtension、PhotosPosterProvider、WallpaperSettingsIntents、MonogramPosterExtension、InfographPoster。
- `com.apple.dasd` / `com.apple.duetexpertd` / `com.apple.mobileassetd` 都在 634 作业里、没有 Disabled 标记
  （v64 录屏里能见到 `exec dasd`）。`chronod` 出现过 7 次。
- `v31j` 的 /private/var/mobile 只有 31 个空壳条目（fresh Data volume，没有 poster store/壁纸配置）。
- 全量 xnu 补丁里没有发现任何 disable/skip wallpaper 的改动（仅 0103 SweetAMFI 注释里提到 poster provider）。
- 最近录屏 OCR（v62/v63/v64）里 **没有任何 PosterBoard 行**（`exec PosterBoard` 也没有）。

## 2. 直接命中的一条硬证据：mtl2-clients 把 PosterBoard 排除在 HotMetal2 之外

当前 `/private/var/local/mtl2-clients`（64B）内容：

```
*
-chronod
-cameracaptured
-WidgetRenderer_Default
-PosterBoard
```

`HotMetal2.mm` 的 `listed()`（`phone/metal2/HotMetal2.mm` L157）：`*` = all，`-NAME` = never；
`HotMTL2Device initWithAcceleratorPort:` 里 `!listed()` → `sm2_log("not listed (/var/local/mtl2-clients): no Metal device")` → 返回 nil。
即 **PosterBoard 被显式拒绝 Metal device**（SpringBoard 不在 exclusion 里，所以有 GPU）。

上游 IOS-26-Hot HANDOFF 原话（“Still Open”）：
> RenderBox `_RB4` (`MTLPixelFormatRGB8_444_2P`) render-target attachment lowering in `metal2vulkan`
> (`WidgetRenderer_Default` and `PosterBoard` currently take their CPU paths via `/var/local/mtl2-clients`).

→ 与用户提示的「壁纸进程可能没拿到 HotMetal2」完全对上。这是目前唯一有源码＋数据双重支撑的怀疑。
（其他假设：poster store 没建立 / extension 没注册 / HEIC 解码 — 目前没有证据，且 v64 未见异常日志。）

## 3. GitHub 参考（已读源码/提交，不是只看 README）

- **iDroid #1343**（title: "Wallpaper previews and gallery thumbnails stay empty … PosterBoard ends on a breakpoint"）→
  PR **1626** 的 commit `22b3d8b` "fwprep, kernel: keep PosterBoard previews from aborting without Metal":
  - PosterBoard `_imageForView:` 用 `CARenderer` options 带 Metal command queue，无 device → NSDictionary 抛异常
    → 把该函数替换成 **UIKit 位图路径**（`UIGraphicsBeginImageContextWithOptions` → layer renderInContext →
    UIGraphicsGetImageFromCurrentImageContext）。
  - `PRSCodableImage` 新 bitmap 用 `UTTypePNG` 代替 `UTTypeHEIC`（HEVC 编码 -12782 失败）。
  - 两个补丁只对 CPU-only 启动生效（cpuSubcache `.36`/`.17`），不适用于有 GPU 的我们。
- **iDroid #1435**（v0.7 regression: wallpaper black + SpringBoard reload loop；PosterBoard
  descriptorIdentifiers 断言）。`duetexpertd`/`mobileassetd`/`dasd` 被 prune 的后果（launchd.go 注释）：
  `dasd` 不跑 → 新 Data volume 永远没有 poster store（壁纸）；`duetexpertd` 没了 → 设置里的壁纸画廊永远转圈；
  `mobileassetd` 没了 → duetexpertd 启动就 breakpoint。→ 已核对：我们 634 作业里这些都在。
- **PR 1064** (`a079b55`) / **PR 1050** (`072069f`)：压缩 IOSurface（`&8v0`,`&w3r` 等 0x26… 格式）
  在 `iosurface::method()` 中未映射时先 `compress_normalize()` → 拒绝返回 `kIOReturnUnsupported`，
  让上层改走 linear 重试；先做 layout 校验会 BadArgument。属于「壁纸纹理压缩格式不支持」方向。
- **PR 1662** (`675b56c`) "Retain the CPU performance notice with wallpaper-only acceleration"：
  只给壁纸开 GPU 时的 CPU 提示处理（iDroid 侧）。
- Placard（frs0n）未展开：它是 iOS 26–27 PosterBoard 壁纸管理独立工具，仅当参考。

## 4. wallpaper-diag-v1（已构建/离线校验，**未上机，等确认**）

`/sdcard/Music/raphael26/build/wallpaper-diag-v1.simg`
- 大小 **1,159,220 B**，sha256 **0ee4113ce842ff7c0231a638d81814108a89c0a557439d5f6804125586b1ee41**
- sparse: DONT_CARE 0→0x800000 + RAW 283 blocks（8 entries：6 dirs + 2 files），FNV `b9aaa720267b810d`
- 写 **0x800000**（同 tailfix 位置，**不改 boot 分区、不动 userdata 根卷**）

只改一个变量（单变量定位）：
1. `private/var/local/mtl2-clients` → 删掉 `-PosterBoard` 一行（64B → 51B）：
   `*\n-chronod\n-cameracaptured\n-WidgetRenderer_Default\n`
   → PosterBoard 按 `*` 覆盖，拿到 HotMetal2 设备。
2. `System/Library/xpc/launchd.plist` → **只**在 PosterBoard 的 LaunchAngel job 加
   `EnvironmentVariables = {SWEET_MTL2_CONSOLE: 1}`（1,154,477 → 1,154,515 B），
   让 PosterBoard 的 `MTL2[pid PosterBoard]: ...` 行打到 console（只这一个进程，不学 gpu-fix2/3 的全局日志）。
   - 校验：634 作业不变、除该 job 外所有 job 逐键相等；mtl2-clients 回读无 -PosterBoard。
- 生成脚本 `gpu-audit/make_wallpaper_diag_v1.py`。
- **回滚**：重新 flash `tailfix.simg`（sha c1478790…）即回到本轮的已知好状态（会把 mtl2-clients/launchd.plist 恢复原样）。

上机验收（等用户确认后）：
1. `fastboot flash userdata wallpaper-diag-v1.simg` → `fastboot reboot` → V56 菜单选 1 → 录 ≥180s。
2. 到桌面后：看壁纸是否出现（主屏/锁屏）；Settings → Wallpaper 看预览与能不能选；顺便截一张。
3. console 里找：`MTL2[... PosterBoard]: ...`（有没有拿到 device / 抛了什么）、`CRASH PosterBoard`、
   `PosterBoard` 的 assert/EXC 行。
4. 判定：壁纸出来 → 根因确认即 mtl2-clients 排除；记下 `MTL2` 行，下一步做永久 static 版。
   若 PosterBoard crash：看崩溃栈/最后一行，落回 `_RB4` 或 PostBoard 断言方向。
