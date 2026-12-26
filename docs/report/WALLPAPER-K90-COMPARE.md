# K90 HackiOS 壁纸方案 ↔ raphael HotMetal2 源码对照（2026-12-23 19:20）

来源：`/root/rap-build/k90/` 三个仓库（main / k90-port，2026-12-22 最新）。
已完整读：`docs/analysis/2026-10-31-mercury-wallpaper.md`（98 行）、`docs/analysis/2026-12-15-rca-g41-photo-wallpaper.md`（62 行）。

## 0. K90 的轮次 ↔ 已实现什么

| 轮次 | 内核 | 改动 | 结果 |
|---|---|---|---|
| bo23 | 12377-cmd44 | 修好合成路径的 baseline（**无壁纸**） | 40 次翻页 30–33 fps（性能基线） |
| bo35 | — | `inject_posterboard.c` 把 `PUIImageOnDiskFormat +defaultATX` / `+atxWithBlockSize:twiddling:` 换成 `+png`（PosterBoard/SpringBoard/扩展） | 快照 `<PNG >`，`CompressedImage port is MACH_PORT_NULL!` serialization error 消失 |
| bo36 | — | 4× MSAA 的 resolve 目标读到的颜色和 alpha 全部 0 | 壁纸仍黑 |
| **bo37** | — | **`ANNIBALE_ONE_SAMPLE=1`**：驱动把多重采样纹理/管线建成单采样，带 resolve 的通道直接画进 resolve 目标 | **主屏+锁屏显示壁纸** |
| **bo38** | — | 单采样 + POSTER_METAL 成为**默认配置** | 开机全程有壁纸；滑帧/温度与 bo23 相当 |
| bo45 | — | 锁屏时钟：`air_ptr_slot.inc` 指针槽等（+ attachment level view、AIR 多附件尺寸） | 时钟显示 |
| wp2 | 12377-g40a | G41 函数反射修正后：编辑器打开，PhotosPosterProvider 不再崩；随后停在「正在准备」(G43) | 部分 |
| wp3 | 12377-g43a | 走完：编辑器出图 → 添加 → 设为墙纸组合 → 主屏显示该照片；无崩溃/SMMU | 照片壁纸成功 |

K90 的 9 个缺口（mercury-wallpaper §4）摘要：无 Metal 设备(POSTER_METAL)、输出丢失(console→say/EXT_ENV)、
AIR 拒绝管线、ASTC/BC 压缩格式、顶点阶段纹理、运行时选纹理可空绑定、blit 缺 selector、dispatchThreads 非整除(group_free)、
bicubic sampler、SpringBoard 壁纸窗口 ATX 快照(→PNG)、MSAA resolve 全 0(→one_sample)。

## 1. 第一阶段：23F84 的壁纸渲染链路（本机 dyld cache 实测字符串）

| 名字 | 23F84 是否存在（所在 cache file） |
|---|---|
| WallpaperMetalView | ✔ dyld_shared_cache_arm64e.29 |
| PRPosterWindow | ✔ .13 |
| _SBWallpaperSecureWindow | ✔ .34.dyldreadonly |
| PBUISnapshotReplicaView | ✔ .34.dyldreadonly |
| com.apple.MercuryPoster | ✔ .21 |
| space.dynamic | ✔ .42 |
| PosterActivated | ✔ .42 |
| PUIImageOnDiskFormat / defaultATX / atxWithBlockSize | ✔ .13 |
| CIKernelReflection / consolidate / initializeStitchableFunctionMetadata / MTLFunctionTypeVisible | ✔ .09/.05/.01 |

- MercuryPosterExtension.appex 在（148 条 catalog 项）：`Space.metallib`、`default.metallib`、`albedo-a.ktx`、
  `normals-a.ktx`、`jurin_*_a-D23.ktx`、`jurin_innerglow_bloom_combined-D23.ktx`、`jurin_unwrap_mask-D23.ktx` 等
  （与 K90 文档列的一致）。
- 还没拿到运行期证据（v68 的 PosterBoard 一启动即 breakpoint，扩展未起）：默认 poster 是否
  `com.apple.MercuryPoster:...:space.dynamic`、MercuryPosterExtension 是否拿到 HotMetal2 device — **下一轮
  watch 时确认**。
- **重要区分**：当前 mtl2-clients = `*\n-chronod\n-cameracaptured\n-WidgetRenderer_Default\n-PosterBoard\n`
  → 只有 **PosterBoard** 被排除；**MercuryPosterExtension 被 `*` 包含**（不在排除表）→ 它应能拿到 Metal。
  不能因为 PosterBoard 走 CPU 就以为扩展也走 CPU。

## 2. 对照表（K90 已实现 → HotMetal2/raphael 对应）

| # | K90 功能 | K90 代码位置 | HotMetal2 对应 | 当前 | 缺失原因 | 要移植 | 验证 |
|---|---|---|---|---|---|---|---|
| 1 | 扩展拿到 Metal device | package.py `POSTER_METAL`（默认） | 本机用 `mtl2-clients` 的 `*`（仅排除表 -名）；HotMetal2.mm `listed()` | 机制在，**未验证** | 扩展没起来过 | 不需要；确认 `SWEET MTL v2` 出现于 Mercury | 看 console `SWEET MTL: v2 ...`/`MTL2[pid MercuryPosterExtension]` |
| 2 | 驱动日志（扩展 stdout=/dev/null 也能看） | `annibalemetal_console.inc`→`kern.annibale.say`；EXT_ENV+re-exec | HotMetal2.mm `sm2_logs`→/var/local/mtl2.log（console需 SWEET_MTL2_CONSOLE 全局） | 未做 | 我们的 env 是全局（会把全机刷爆） | 用已注入的 libhot_wallfs 给 Mercury setenv `SWEET_MTL2_CONSOLE=1`（只该进程） | 录屏见 `MTL2[...]` |
| 3 | AIR 翻译器一堆（group_free、指针槽、image_level_slot、null texture…） | tools/mesa/air/* | **不适用**：HotMetal2=metal2vulkan+Turnip（SPIR-V）非 AIR→NIR | — | 不同翻译栈 | 不移植 | — |
| 4 | 压缩纹理 ASTC LDR/sRGB + ETC2/EAC | air_metal.c | `NativeBridgeMetalFrontend.mm` `sweetBlock()` 有 ASTC(186-200,204-218)+ETC2/EAC | **部分**：无 BC1–7 support | `sweetBlock` 无 BC 分支 | 查我们 assets 的 KTX 格式；如命中 BC1 再补 | 看 KTX header；渲染日志 |
| 5 | `setVertexTexture:` / `setVertexSamplerState:` | air_metal.c | Frontend 已实现 1028–1051 | 有 |  | 无需 | 顶点采样管线能编过 |
| 6 | 运行时选纹理可空绑定 | air_texture_may_be_unbound | metal2vulkan 源码未到手 | 未知 | 无 m2v 源码（之前下载失败） | 需拿到 m2v 源对比 | — |
| 7 | blit `copyFromTexture:...sliceCount:levelCount:` | air_metal.c | Frontend 1226–1275 有 | 有 | | 无需 | |
| 8 | dispatchThreads 非整除(group_free) | air_metal.c | Frontend 991 有 dispatchThreads | 方法有；Turnip 无部分线程组? | 未知 | 待实测 | |
| 9 | constexpr bicubic 采样器→linear | air_metal.c | 未知 | 未知 | | | |
| 10 | **ATX 快照→PNG** | `inject_posterboard.c` 520-565（swizzle PUIImageOnDiskFormat 两方法→`png`） | 对应我方：dyld cache 有 PUIImageOnDiskFormat/defaultATX；**未做** | ❌ 未做 | 我们是 `_FBSSnapshot` 8bit gamut 路线；ATX 路径没试 | 把 K90 的 swizzle 搬来（要注入 PosterBoard+SpringBoard+Mercury） | 快照变 PNG、无 serialization error |
| 11 | **MSAA resolve → 单采样** | `annibalemetal_diag.inc:200 rw_one_sample()`；device.inc 324/773；renderencoder 128-129；texture.inc 955-985 | Frontend render pass 只传 texture/level/slice/depth_plane/load/store（1394-1413）**没有 resolveTexture 字段**；`NmbPassAttachment` 无 resolve 成员（NativeMetalObjects.h:246）；`pass.samples=d.defaultRasterSampleCount`(1409)、`p->samples=d.rasterSampleCount`(1720) | ❌ **结构上无 resolve 通路** | NmbRenderPassDescriptor 无 resolveTexture 概念 → 4× MSAA 结果无处写（K90 bo36 的「resolve 全 0」即此类） | 新增 **HOTMETAL_WALL_ONE_SAMPLE**（仅 Mercury）：纹理/管线 sample→1，带 resolve 的通道直接画进 resolve texture；保留对象 reported sampleCount | 看 wall 是否显示 |
| 12 | 锁屏时钟玻璃管线 | air_ptr_slot.inc 等 | 未查；依赖 AIR t | — | — | 暂缓 | |
| 13 | G41 函数反射（照片编辑器） | `air_function_reflection.c`+`annibalemetal_function_reflection.inc`；改 `initializeStitchableFunctionMetadata`；`CIKernelReflection::consolidate` | dyld 符号都在；Frontend grep **没有 compiler 实现**（等同 K90 的 device.compiler=nil）→ 可能同样 `arguments`=nil → consolidate 写空 | ❌ 未做 | 无 `[device compiler]` 提供 | 依 K90：用 AIR/反射元数据补 arguments/returnType | 编辑器不再崩/能出图 |

## 3. 结论（现状判断）

- K90 的修复顺序：**ATX→PNG (bo35) → MSAA one-sample (bo37) → 默认化 (bo38) → 时钟 (bo45)**，后照片(G41) → 反射 → G43。
- 我们现在 的阻塞点是 **PosterBoard 无 Metal 的 breakpoint**（v68 pc 0x21ff62510, PosterBoard.framework+0x211510）——
  与 K90 bo23 之前的阶段类似: iDroid #1343。**在 PosterBoard 能起来之前，看不到扩展/ATX/MSAA 的效果。**
- 按 K90 经验：不需再纠缠 PosterBoard 的 CPU patch 吗？K90 从没有 No-Metal 的 PosterBoard 问题 (他们一直有
  Metal device)。而我们的架构 = HotMetal2 (Adreno 640) 只 `-PosterBoard` 被排除；K90 的默认 `POSTER_METAL` 是给
  扩展；说明 **应该把 PosterBoard 也放开给 HotMetal2**（我们 diag-v1 曾尝试→当时 SpringBoard 崩，也可能别因）。
  可能是两条：(a) 先试把 PosterBoard 加回 mtl2-clients 再看是否仍崩；(b) 若无解 → 用 iDroid #1343 的 UIKit bitmap 无 Metal fallback。

## 4. 下一步建议（待用户确认）

1. **把 `-PosterBoard` 从 mtl2-clients 拿掉**（回 diag-v1 的行为），再进壁纸页：看看有没有「同样的 breakpoint」
   —— 如果不在崩，就说明 PosterBoard 本可通过 HotMetal2 工作（K90 经验: 有 Metal 是默认应给的）。
2. 同时加 `HOTMETAL_WALL_ONE_SAMPLE`（只 Mercury）和 ATX→PNG 方案作为独立开关，一步一步验：
   `wallpaper-k90-msaa`（改 NativeBridgeMetalFrontend 的 front-end：samples 1、resolve 直接写、`NmbPassAttachment` 加 resolve 字段 或 front-end 直接改 color texture）。
3. 先做第一项最小试：改 mtl2-clients（1 文件，小 blob），看 PosterBoard 是否仍 breakpoint。之后再做 MSAA。
