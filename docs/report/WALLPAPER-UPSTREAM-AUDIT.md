# 上游 IOS-26-Hot 0144 壁纸实现 vs 我们（23F84）—— 差异审计（2026-12-23 23:35）

来源：/root/rap-build/gpu-audit/refs/IOS-26-Hot-nithin（同版本：SM8150/Adreno640/iOS26.5.2 23F84/xnu-12377.121.6）
关键原文（HANDOFF.md line 61，0144）：
> Full-bleed 20:9 aspect ratio, wallpaper & IST clock (0144, tools/mkadt.py, tools/make-ios26-overlay.py):
> Set logical display canvas to 1125x2499 (375x833 pt @ 3x) with a 2 px aspect snap (fit_rect = [0,0,1080,2400])
> and 1:1 edge-to-edge touch mapping; staged 1125x2499 LockBackground.cpbitmap / HomeBackground.cpbitmap with
> Autobahn disabled so PaperBoardUI renders in-process; configured Asia/Kolkata...

## 1. 上游 0144 的壁纸机制（读 tools/make-ios26-overlay.py）

`--wallpaper PNG` + `--wallpaper-size 1125x2499`（默认）时（make-ios26-overlay.py 730-790, 940-990, 1159-1166）：

1. 在 `Library/Wallpaper/Collections/iOS_17~iphone.wallpaperCollection/Wallpapers/
   7565.iOS_17-375w-812h@3x~iphone.wallpaper/` 加 `Wallpaper.png`、`Thumbnail.png`、`Wallpaper.plist`
   （identifier=7565, type=Still, logicalScreenClass=375w-812h@3x~iphone）。
2. **Autobahn 关掉**（FeatureFlags）：
   - `System/Library/FeatureFlags/Domain/SpringBoard.plist`：`Autobahn:Enabled=False`、
     `AutobahnLegacyMigration:False`、`AutobahnLegacyMigrationSupportingDistinctHome:False`（合并进原 plist）
   - `private/var/preferences/FeatureFlags/Domain/SpringBoard.plist`：同 3 项
   - 注释：「Disable SpringBoard's Autobahn feature flag before launchd builds com.apple.featureflags.shm
     so SBWallpaperController renders Lock & Home backdrops in-process via PaperBoardUI + SweetMetal2
     instead of waiting on PosterBoard ExtensionKit scene hosting.」
3. **cpbitmap**（CPBitmap v2: PNG + trailer `<7I: 0,0,w,h,4(PNG),1,0xdcb543a2>`，即 `_encode_cpbitmap_png`）：
   `/private/var/mobile/Library/SpringBoard/`（uid/gid 501）下：
   `LockBackground.cpbitmap`、`HomeBackground.cpbitmap`、`LockBackgroundThumbnail.cpbitmap`、
   `HomeBackgroundThumbnail.cpbitmap`、`LockBackgroundThumbnail.jpg`、`HomeBackgroundThumbnail.jpg`
   并 rm `SpringBoard/Original{Lock,Home}Background.cpbitmap`
4. `private/var/mobile/Library/Preferences/com.apple.PaperBoard.plist`（wp_defaults：parallax 0、portrait True、
   zoom 1.0、kSBProceduralWallpaper*UserSet False 等）
5. mkadt.py：`canvas_height=2499`（1125x2499 logical，fit_rect [0,0,1080,2400]）。他们的设备 1080x2400。
6. 同轮 mtl2-clients 仍带 **`-PosterBoard`**（HANDOFF line 10 的 `--mtl2-clients "*\n-chronod\n-cameracaptured\n-WidgetRenderer_Default\n-PosterBoard"`）
   → 上游这套根本不用 PosterBoard/MercuryPosterExtension，是 SpringBoard 内 PaperBoardUI 直接画 cpbitmap。

## 2. 我们 raphael 的审计结果（逐条）

| 上游 0144 需要 | 我们 v31j root（=userdata-full 的根） | 结论 |
|---|---|---|
| LockBackground.cpbitmap / HomeBackground.cpbitmap 等 6 文件 | **0 个 cpbitmap**（catalog grep cpbitmap=0） | ❌ 没做 |
| SpringBoard 的墙纸目录 /private/var/mobile/Library/SpringBoard | catalog 0 条（该目录不存在） | ❌ |
| SpringBoard FeatureFlags Domain 的 Autobahn=False | 只有 Apple 原的 `System/Library/FeatureFlags/Domain/SpringBoard.plist`（1 条，没被我们改）; `private/var/preferences/FeatureFlags/Domain/SpringBoard.plist` 0 条 | ❌ 没 override |
| com.apple.PaperBoard.plist | catalog 0 | ❌ |
| 7565 collection 的 375w-812h@3x bundle | **在（25 条原始 iOS 资产）**；还另有 393w-852h 版 | 有原装（未加 Wallpaper.png） |
| dedup: `--wallpaper` 处理 code | `community/raphael_for-ios26/tools/make-ios26-overlay.py` 有同代码(15 处)，但 **v31/build.py（我们 v31j root 实际用的）完全不引用 wallpaper/Autobahn/cpbitmap**（grep 0）→ 没执行 | ❌ |
| merged SWBLOB entry 154 截断 | merged.bin 247 entries 里壁纸相关只有 TelephonyUtilities 的 2 个 FeatureFlags 文件；**无 cpbitmap/autobahn**；tailfix(110) 同样无 | ❌ 补 tail 也没带 |
| 上游 mtl2-clients 含 -PosterBoard | 我们 v69 起把 -PosterBoard 去掉了（为给 PosterBoard Metal） | ⚠️ 差异（按上游基线应回 -PosterBoard） |
| 画布尺寸 | 我们 device.py: canvas 1125x2436（=1080x2340 panel）；上游 1125x2499（=1080x2400） | 不能用 2499，按 1125x2436 生成 cpbitmap |
| 触摸 1:1 / fit_rect | 我们的 display_fix/device.py 已有（另查） | 待核 |

## 3. 结论（离线）

- 0144 的整套「Autobahn=False → SpringBoard 内 PaperBoardUI 渲染 Lock/Home cpbitmap」**我们一条都没有继承**：
  cpbitmap 0、Autobahn override 0、PaperBoard.plist 0。→ 这很可能就是「黑壁纸」的直接原因：
  我们现在走的是 Apple 默认的 Autobahn=true → PosterBoard ExtensionKit → 我们还没打通的一条长链。
- 与 K90 的路线（MercuryPosterExtension+Metal）不同；0144 是不依赖扩展的原生 fallback，正好绕开现在 卡住的地方。
- 上游同配置里 `-PosterBoard` 是排除的 → 建议 baseline 验证时把我们 v69 的「放开 PosterBoard Metal」改回 `-PosterBoard`
  （恢复原上游 mtl2-clients）。

## 4. 拟做：wallpaper-upstream-baseline-v1（独立开关、可回滚）

- 新 overlay（在 v76 之上，只加墙纸）：按 1125x2436 生成 Wallpaper.png/Thumbnail.png + CPBitmap 容器 →
  SpringBoard 六个文件 + com.apple.PaperBoard.plist；写两份 SpringBoard FeatureFlags 的 Autobahn=False；
  改 mtl2-clients 回带 -PosterBoard（同上游 0144）。
- 用 PNG 源（可自画/或从现有 iOS 素材转换），大小 1125x2436。
- 保留 Wi-Fi/图标/GPU/触控；不改 DB；不刷 userdata-full。
- 验证：锁屏壁纸、主屏壁纸、画廊、切换、重启持久。
- 还需设备上确认的：FeatureFlags 两个 plist 实际值、SpringBoard 是否有该目录、cpbitmap 权限（501）、
  以及 PaperBoardUI 是否真的 in-process 渲染（日志里看 SpringBoard 的 PBUI 行）。
