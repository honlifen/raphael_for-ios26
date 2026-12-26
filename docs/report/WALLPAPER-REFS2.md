# 四个新参考项目 → 23F84 差异对照（2026-12-23 22:50）

## 0. 四个参考的要点

### A. HeliumStudio-Dev/hackios-xnu-kernel · raphael-bringup（同款 Redmi K20 Pro）
`docs/RAPHAEL.md` 的「第二阶段：壁纸、组件与存储（2026-10-23）」第 1 条：

> 壁纸：`mkjobs.py --rest` 的环境变量循环覆盖了 plist 文件名，导致按需服务反复写入同一个文件。修正后
> PosterBoard 等服务正常注册，用户确认壁纸完整。

- 他们用 `userland/mkjobs.py` 从 iOS 原版 LaunchDaemons/LaunchAngels 生成 launchd job；`--rest` 把
  其余 job 全部转成「按需」（去掉 RunAtLoad/KeepAlive 等，靠 MachServices 被调起）。
- 文档说 bug 是「环境变量循环覆盖了 plist 文件名」——某一轮循环把变量 `name` 重用了，使多个
  job 写到同一个 dest 文件（只剩最后一个）。修好之后 PosterBoard 等按需服务才正常注册 → 壁纸完整。
- 该 branch 的 git 历史是 squash 过的（10-25 的 feat(raphael) 7 连发），没找到这个 fix 的单独 commit；
  HEAD 的 mkjobs.py 就是修好的样子。`git log -- userland/mkjobs.py` 只看到 10-20 前的。
- 现状代码的 `--rest` 段：`for directory, name in rest_jobs:` → `label = name[:-5]` →
  `open(f'{dest}/{name}','wb')` 写入**原文件名**；`if label in oslog: job.setdefault('EnvironmentVariables',{})...`。
- 另见 `docs/ru/notes.md`：mkjobs 会丢弃 KeepAlive 等（按需）。

### B. oosexgang/hakios-xnu-kernel · common · Documentation/darwin26-boot.md（HackiOS 官方静态壁纸）
- 新设备首个 poster 默认 `com.apple.MercuryPoster`（Metal 画，没 GPU 就黑）。两个 product type 用
  `com.apple.WallpaperKit.CollectionsPoster` 的「默认壁纸」（`[[PBFWallpaperKitBridge defaultBridge]
  defaultWallpaperIdentifier]`，他们的 image builder 设为 `Stripe`）。
- `components/wallpaper/inject_poster.c`（687 行）= `libhakios-poster.dylib`，注入 PosterBoard：
  - 在 `+[PBFInitialPosterHelper initialPosterConfigurationsWithModelCoordinatorProvider:role:]` 里设
    `setting_up`；随后 `-[PBFPosterExtensionDataStore pbf_posterExtensionStoreCoordinatorForProviderIdentifier:error:]`
    收到 `com.apple.MercuryPoster` → 改成 `com.apple.WallpaperKit.CollectionsPoster`
    （`PBFWallpaperKitBridge defaultBridge defaultWallpaperIdentifier` 拿默认壁纸 id）；
  - descriptor 三个方法（staticDescriptorStoreCoordinatorForIdentifier:、
    dynamicDescriptorStoreCoordinatorForIdentifier:、createDynamicDescriptorStoreCoordinatorForIdentifier:role:error:）
    把 Mercury 的 descriptor id 换成 default wallpaper id；
  - `+[PBFInitialPosterHelper incomingPosterConfigurationForRole:templatePath:userInfo:]` 里把
    userInfo 的 `PBFWallpaperKitBridgeWallpaperRepresentingIdentifierUserInfoKey` 值也替换；
  - 还带 emulator-only 的 watchdog/snapshot timeout 拉伸（`rwa_software=1`，我们不需要）。
  - 用 `method_of` 逐方法检查 type encoding，不符合就放弃（安全）。
- 对应历史 commit：git log 里 components/wallpaper 只有 merge commit（af2c289 12-19），无单独历史。

### C. none24smu/UniXNU-zeta · GRAPHICS-WALLPAPER-DIAGNOSIS.md + package/NativeMetal-zzzzzzz-render-links.patch
- profile1 hardware boot 黑壁纸但 MercuryPosterExtension(PID334) 活着且有 GPU 提交。
  日志：`render pipeline custom_effect_vertex/custom_effect_fragment: Compile(NeedsInput(LinkedFunction { symbol: "custom_fn" }))`
  54 个 pipeline 试着 6 个失败，全部 label `custom_effect:distanceGradient_v1`，fragment specialization
  `#0:36:65040000820000005e7c01000c000000`。其他 pipeline 成功 → 是「真实的 wallpaper-client
  compiler failure」。
- 根因：**bridge 的 `renderDescriptor` 只拷贝主 vertex/fragment，把 `MTLLinkedFunctions`
  （vertexLinkedFunctions / fragmentLinkedFunctions）丢了**——C descriptor 表示不了；Rust 运行时空。
- patch：加 `NBLinkedStorage`（functions/privateFunctions/binaryFunctions/groups），把两个 stage 的
  MTLLinkedFunctions 完整带进 `NmbRenderPipelineDescriptor` 的 vertex_linked / fragment_linked（含
  `NmbLinkedFunctionGroup`）；journal 记 stage link names/constants；archive population 同转换。
- 字段：`MTLLinkedFunctions` 的 functions / privateFunctions / binaryFunctions / groups。

### D. MakrSas/ios-topaz（Redmi Note 12 4G）
README「What does not work」：
> **Wallpaper and widgets**: LaunchServices registers apps but no app extensions on this root, so
> PosterBoard finds no wallpaper provider (being investigated).
- 即 LS 注册了 App 但**没有注册任何 App Extension** → PosterBoard 找不到 wallpaper provider。
- 没找到他们后续修复（README 仍写 being investigated）。
- 问题化：**要直接枚举本机已注册的 Extension**，看 CollectionsPoster / MercuryPosterExtension /
  PhotosPosterProvider 是否真实存在于注册表（lsd/LaunchServices 的 database）。

## 1. 对照我们（23F84 / raphael）现状的核查结果

### launchd 作业（v74 = store-diag 状态，plist 635 条；v31 build.py 从 iOS 原版 691 条删剩 633，后面+2）
- 我们不是 mkjobs 路线：`/System/Library/xpc/launchd.plist` 是一个大 dict（`LaunchDaemons`，key 是
  原始 plist 路径）。v31/build.py 只做：`_PanicOnCrash`→`_PanicOnCrasX` (重命名)、backboardd env
  CA_DISABLE_FRAMEBUFFER_COMPRESSION、按 SKIP 删 job。**没有「环境变量循环」/ 没有按名写文件的多循环**
  → mkjobs 的「同名覆盖」这种 bug 在结构上不存在（dict key 是完整路径，无重复 key）。
  - 但仍查了重复：**4 个重复 Label**：com.apple.sysmond, com.apple.corerepaird, com.apple.sysdiagnose,
    com.apple.systemstatusd — 疑似来自原 iOS plist（同一 label 在 LaunchDaemons 与 LaunchAngels/别名）。
  - **MachServices 重名 48 个**（如 com.apple.systemstatus 5 个、com.apple.frontboard.workspace 3、
    com.apple.UIKit.KeyboardManagement.hosted 4 …）。`com.apple.posterboardservices.services` 只 1 个
    （PosterBoard），无冲突。这些重名多为 Apple 原样。
  - **按需**：635 中 494 个有 MachServices 且无 RunAtLoad/KeepAlive → 按需。PosterBoard job：
    `RunAtLoad: False, KeepAlive: False, EnablePressuredExit: False, EnableTransactions: False,
     MachServices: {'com.apple.posterboardservices.services': {'_ExperimentalNonLaunching': True}}`
    → 按需、靠 mach service 调起（符合）。
- **ExtensionKit**：launchd.plist 里没有 `com.apple.extensionkitservice` 之类 job —— extensionkitservice
  是 ExtensionFoundation.framework 的 XPCService（`/System/Library/Frameworks/ExtensionFoundation.framework/
  XPCServices/extensionkitservice.xpc`），不是 LaunchDaemon，正常。ExtensionKit/ExtensionPoints/*.appexpt 在。
- **PluginKit**：`com.apple.pluginkit.pkd`、`com.apple.pluginkit.pkreporter` 两个 LaunchDaemon 在
  （pkd 有 mach service com.apple.pluginkit.pkd）。LifecyclePolicy DomainAttributes com.apple.pluginkit /
  com.apple.extensionkit 在。
- **系统应用 / LaunchServices 扩展注册**：无法从主机查（在设备 /private/var 的 ls database）→ 待设备内枚举
  （下一步：walldiag 读 LS db 的 appex 注册表 / plugin registry）。
- **SWBLOB 部署完整性**：本轮刷入时 fastboot flash userdata 完整（sha 核对），但「逐项结果」未在设备上验证过。

### LinkedFunctions（zeta 的 bug 在我们 HotMetal2 的对应）
- 我们的 `NativeBridgeMetalFrontend.mm` **已有** `BuiltLinkedFunctions`（line 1661）：`functions`、
  `privateFunctions`、`binaryFunctions`、`groups` 都转向 `NmbLinkedFunctions`
  （`vertex_linked` / `fragment_linked`），`renderDescriptor` line 1712 调用
  `b->vertexLinked.populate(d.vertexLinkedFunctions,...)` / fragment 同。→ **zeta 描述的「discard」在
  我们这里不成立**（我们版本已带上 linked functions）。
- 待确认：我们的 `NmbLinkedFunctions` 结构在 Rust 侧是否有同样字段（前文查桥 NativeMetalObjects.h
  NmbRenderPipelineDescriptor 是否含 vertex_linked 定义 — 待验）。
- 我们还没有 `custom_effect:distanceGradient_v1` 的成功/失败记录（因为我们连画廊都没打开）→ 列为后置。

## 2. 本轮离线构建：wallpaper-native-collections-v1

根据 B（HackiOS inject_poster.c）做 23F84 的端口 `libhot_poster.dylib`（69,328 B，sha
ba0aa0eb…）：
- swizzle `+[PBFInitialPosterHelper initialPosterConfigurationsWithModelCoordinatorProvider:role:]`、
  `-[PBFPosterExtensionDataStore pbf_posterExtensionStoreCoordinatorForProviderIdentifier:error:]`、
  `-[PBFPosterExtensionStoreCoordinator staticDescriptorStoreCoordinatorForIdentifier:]` /
  `dynamicDescriptorStoreCoordinatorForIdentifier:` / `createDynamicDescriptorStoreCoordinatorForIdentifier:role:error:`、
  `+[PBFInitialPosterHelper incomingPosterConfigurationForRole:templatePath:userInfo:]`
- Mercury → `com.apple.WallpaperKit.CollectionsPoster` + `PBFWallpaperKitBridge`
  `defaultWallpaperIdentifier`；descriptor id 与 userInfo 的 identifier 同换。
- 方法类型不合就放弃并打 `SWEET POSTER: … left alone`；日志 /dev/console + `/private/var/local/poster.log`。
- 上面所有类名/selector 已在 23F84 dyld cache 里查到（PBFInitialPosterHelper / PBFWallpaperKitBridge /
  defaultWallpaperIdentifier / WallpaperKit.CollectionsPoster 等都在）。
- **镜像**：`wallpaper-native-collections-v1.simg` 77,876 B, 19 blocks, 8 entries,
  sha256 `7f34170fafb35afa14d0c0c034e350d0c0cd6150e83e784e44a4ba1e9c31e6bd`
  = v74 之上加 `/usr/local/lib/libhot_poster.dylib` + inject.conf 1435 B（原 1388 + libhot_poster 行，仅 PosterBoard）。
  不删数据库、不改现有配置。

## 3. 其它待做
- 尚未 flash/验证 store-diag-v1 的输出（v74 刚刷，录屏未到）。
- 0341 HFS 诊断内核 CI 51355313776 in_progress。
- topaz 的「LaunchServices 没注册 app extension」→ 下一诊断读 LS 注册表（walldiag 加 LS db 扫描）。
