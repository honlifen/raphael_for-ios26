# 壁纸黑屏 · GitHub 解决方案调查（2026-12-23 17:25）

数据来源：`tiann/iDroid` 仓库 main（git 拉到 600 个 commit，最新 `26814b3` = PR #4512，2026-12-23 17:09），
以及 issue/PR：1343、1435、1615、1903、255、4537、4387、4512、PR 1626/1662/1064/1050；
`UniXNU/UniXNU` issue #121（Surface Pro X 的 iPadOS GPU 移植，提到 portrait does not 直接相关）。
另：`zh` 无相关——本机（raphael、HotMetal2）没有公开的同款修复。

## A. iDroid 对「无 Metal 的 CPU boot」壁纸修复（PR1626 / #1343 为主）

iDroid 的 CPU-only 启动里 PosterBoard 没有 Metal device；症状和我们现在很像：
Settings→Wallpaper 两个预览卡空白（转圈）、Add New Wallpaper 的分类缩略图全黑、PosterBoard 每次 breakpoint。
修复在 `tools/fwprep/cache.go` 的 codePatches 表（有的是 cpuSubcache→只在没有 GPU 的启动加载）：

| 修什么 | 机制（源码注释原话/摘要） |
|---|---|
| PosterBoard `_imageForView:` | CARenderer options 带 Metal command queue，无 device 时 nil → NSDictionary 抛异常 → 改成 **UIKit 位图**（UIGraphicsBeginImageContextWithOptions + layer renderInContext） |
| `PRSCodableImage` | 新 bitmap 的 UTType **HEIC→PNG**（HEVC 编码 -12782 失败，Settings 无图可解） |
| `PFParallaxAssetResource saveImage` | 存图 HEIC→PNG |
| `PFFigEncodeCVPixelBufferToData/URL` | 'hvc1'→'jpeg' codec（“Failed to write layer stack”） |
| NeutrinoCore `-[NUDevice_iOS _newRendererWithOptions:error:]` | 无 Metal 断言「Software renderer is unsupported」→ 改走 `NUSoftwareRenderer`（SBRendererService: black wallpaper） |
| CoreImage `CIContext initWithOptions` | 无 Metal 走 GL→ 改走 CPU `CI::SWContext` |
| QuartzCore `CA::OGL::Context::push_surface` | software context 的 surface 不进 list 断言 → 补 add_surface |
| **`_FBSSnapshot` 标准 gamut**（phone:true）| 显示 P3 时请求 wide-gamut → 两平面 `b3a8` 面透明 → **PosterBoard 把它当 wallpaper 的 preview**。改成 `mov w2,#0` |
| `PUIImageOnDiskFormat defaultFormat` | 用 png（软件合成器显示不了 ASTC snapshot）|
| QuartzCore/WebCore 的 wide-color→8bit 系列 | 软件合成器下 RGBAh/RGBA10XR/RGBAh 图层降为 8-bit |
| WeatherUI 动画背景 | 无 Metal 时改走静态 gradient |

**但是**：这些补丁的地址都是 iPhone 24B156（iOS 27.2.1）dyld cache 的；我们的是 23F84（iOS 26.5.2）→ 要自己逆向找地址。
且它们的前提是「PosterBoard 没有 Metal device」——即我们 **diag-v1 之前**的状态。

## B. 与 Metal 无关、我们可能直接对症的

- **#4387 → PR #4512 (26814b3，今天 17:09 刚合)**: PosterBoard
  `_accessQueue_configureFileSystemForNewContents:atPath:error:` 的临时 contentsURL 可为 nil，传给
  `pf_posterPathInstanceURLForVersionsURL:version:` 直接 abort 整个进程 → 改走「目录创建失败」路径（error -3328）。
  **phone:true，24B156 iPhone cache 地址**（0x222CE8D14 等）。「PosterBoard 一启动就死」那一类。
- **#4537**（12-23 09:19）：respring 时 SpringBoard 拍壁纸快照时 abort（signal 5）：
  `/var/mobile/tmp/PFTemporaryDirectory` 是 wallpaper/widget 扩展共享的，CollectionsPoster 用
  `renameatx_np` 把目录换掉 → SpringBoard 再找 ENOENT → abort。实验：给每个扩展自己的 TMPDIR → 0 abort。
  （未合入，待 maintainer 决定 posix_spawn 改法。）
- **#4292**（fd705aa）：`PhotosPosterProvider` 早期被 jetsam 杀 → proc 白名单豁免。
- **#1615**（Pixel 10a / Mali-G715，iOS 27.2.1）：Home Screen 壁纸整块黑 + Liquid Glass 卡——open，9 条评论（未读）。
- **#1903**：PosterBoard crash loop 报 **`descriptors must have descriptorIdentifiers`**
  （`com.apple.ClockPoster.ClockPosterExtension ... PRPosterRoleAmbient`）。
  iDroid 的 `tools/fwprep/posters.go` 有 `quarantineBrokenPosters`：把没有 descriptor identifier 的
  StandBy ambient Clock configuration 挪走 → PosterBoard 可以起来。
- **#255**（Adreno 840）：`MercuryPosterExtension` 每次 boot 崩 34 次（同 pc SIGSEGV）。
- iDroid 的 daemon 坑（`launchd.go` 注释）：`dasd` 不跑 → 新 Data volume 永远无 poster store；
  `duetexpertd` 没了 → 壁纸画廊永久转圈；`mobileassetd` 没了 → duetexpertd breakpoint。**我们的 634 作业里这三个都在**。
- `--gpu-only MercuryPosterExtension --gpu-only CollectionsPoster`：iDroid 的 GPU host 可以只给内置壁纸扩展开 GPU。

## C. 上游 IOS-26-Hot / raphael 侧（我们自己仓库的 HANDOFF）

- 「Still Open」原文：RenderBox `_RB4`（`MTLPixelFormatRGB8_444_2P`）render-target attachment lowering in
  `metal2vulkan`——`WidgetRenderer_Default` 和 `PosterBoard` 目前靠 `/var/local/mtl2-clients` 走 CPU path。
  → 即上游 N 未做 GPU 的 PosterBoard：把 `-PosterBoard` 从 mtl2-clients 删掉 = 我们 diag-v1 做的事，
  可能就撞的是这条没做 `_RB4` 的路径。
- 早期 iOS 16 经验（HANDOFF）：extensions 注册（0103 SweetAMFI + ADT MACs）后 wallpapers work；
  lock-screen black block = HEIC 解码缺（需要软件 HEVC 解码器）。

## D. 对我们下一步的启示

1. **diag-v1 撞出来的 SpringBoard 崩**最像 #4537/#4387 之类「wallpaper snapshot / poster staging」的 abort——
   但我们的崩是 SpringBoard 不是 PosterBoard；而且之前没进过该页面 → 需对照（tailfix 是否也崩）。
2. 真正对症 iDroid 的「no-Metal PosterBoard」路线 = 把 **`-PosterBoard` 保留（回 tailfix）**，
   然后应用 A 表里的 no-Metal 补丁（按我们 23F84 cache 的地址重定位）：
   最关键的顺序 = `_FBSSnapshot` standard gamut → PosterBoard `_imageForView:` UIKit bitmap → PRSCodableImage PNG → NeutrinoCore software renderer → CoreImage CPU context。
3. PR#4512 今天刚合（针对 24B156）说明问题还在活跃变化；#4387 类「PosterBoard 启动即 abort」也值得查我们的 PosterBoard 有没有同样断言。

报告更新到 PROGRESS.md。
