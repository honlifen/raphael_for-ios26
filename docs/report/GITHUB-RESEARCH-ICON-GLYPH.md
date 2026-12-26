# GitHub 调研：App Store / iTunes Store 图标前景 glyph 缺失（2026-12-24）

检索关键词（issue + PR）：`icon glyph missing`、`iconservicesagent`、`iconstack`、`CUINamedIconLayerGroup`、
`CUINamedLayerVectorSVGImage`、`RenderBox icon`、`iconservicesagent RenderBox`、`home screen icon foreground`、`App Store icon missing`

## 最高相关（P1/P2，同症状 + 同厂商 Adreno + 实机验证）
- Issue: https://github.com/mccding/Snapdragon8Elite-Hackintosh/issues/12
  「pm4-a830: standalone Stencil8 sets DEPTH6_NONE on Adreno 830, breaking Liquid Glass icons (Finder/Safari/Mail)」
  现象：图标背景画出、前景被裁切/缺失；这些图标走 **RenderBox 3-pass Even-Odd stencil 路径**，使用
  **独立 MTLPixelFormatStencil8 + memoryless depth/stencil**。
- 修复 PR: https://github.com/mccding/Snapdragon8Elite-Hackintosh/pull/9 （已读完整 diff；实机验证：Xiaomi Pad 8 Pro / macOS 27.3，图标恢复正常）
  根因与改法：
  1. `stencil_present && !depth_present` 时把 `RB_DEPTH_BUFFER_INFO` / `GRAS_SU_DEPTH_BUFFER_INFO` 写成 `DEPTH6_NONE`
     → 整个 Z/S 单元（含 separate stencil）被关闭；应写 `DEPTH6_32` + `TILE6_3`
  2. 独立 `NM_FMT_STENCIL8` 未解 `NM_ATT_FLAG_HAS_STENCIL_ACTIONS`，stencil clear/load/store 被丢弃
  3. memoryless 独立 Stencil8 误绑 `bo` → `nmv2_pm4_plan_gmem_pass` status=-1；`va==0` 的 memoryless separate stencil plane 被拒
  参考实现：Mesa Turnip `tu_util.h:378`、`tu_cmd_buffer.cc:777-835`；`pm4-a740 sysmem_3d.cpp:390,1395-1410`

## 其他相关
- https://github.com/tiann/iDroid/issues/3860 Home Screen 图标错位（Pixel 8a / Mali-G715）
- https://github.com/tiann/iDroid/issues/4620 / https://github.com/tiann/iDroid/issues/4071 iconservicesagent 在 RenderBox "unable to create index buffer"
- https://github.com/iola1999/hackios-redmi-k90-annibale/issues/35 K90 部分图标条纹
- https://github.com/yzddmr6/onepluspad-2pro-macos/issues/198 iconservicesagent 图标缓存堆损坏
- https://github.com/alpersamur3/asoft-ios-android/issues/976 （已读全文）Adreno 810：glyph 与锁屏时钟缺失；
  sysmem 专项版**未**修复；日志特征 `Flattened representation is seemingly a fully transparent image`、
  `Central pixel is still transparent even with retry`、`DynamicStack`、`CacheMissIcon_iOS`；`.isdata` 旧缓存会掩盖修复效果
- https://github.com/tiann/iDroid/pull/4126 app: rebuild persistent iOS icon cache on request in diagnostics

## 与本项目的相同点 / 差异
- 相同：Adreno + RenderBox + 图标背景正常前景缺失；我们的异常图层是 `CUINamedLayerVectorSVGImage`（矢量路径，需要 even-odd stencil）
- 差异：他们用自研 pm4 编码器（NativeAdrenoMetalV2）；我们用 **HotMetal2 → metal2vulkan (steelbrain/metal2vulkan @720ef1ce) → Turnip(mesa 26.2.0-devel)**
- 我们的 v98 基线还发现：异常 App 的 glyph 图层 `opacity=0`，正常 App（Safari/FaceTime）为 1 —— 可能是更早的目录/外观解析问题，也可能是 stencil 路径失效的表象

## 可复用 / 下一步
- Turnip 侧本身按其说明是正确的（他们以 Turnip 为参考），所以若我们缺 stencil，问题更可能在 **HotMetal2/metal2vulkan**：
  已定位源码文件 `crates/metal2vulkan-runtime/src/{depth_stencil.rs,render_target.rs,shadow_stencil.rs,stencil_copy.rs,depth_stand_in.rs,pipeline/attachment_formats.rs,pixel_format_info.rs}`
- 已确认我们前端 `NativeBridgeMetalFrontend.mm` 会把独立 `stencilAttachment` 传给 runtime；
  但 encoder 级 `setStencilStoreAction:` / `setDepthStoreAction:` / `setColorStoreAction:atIndex:` 为空实现（`(void)sa;`）
- 建议后续：读上述 metal2vulkan 文件确认独立 Stencil8 + memoryless 的处理；必要时按 PR #9 的三点做等价修复
