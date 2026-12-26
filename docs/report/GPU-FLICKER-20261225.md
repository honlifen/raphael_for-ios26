# GPU 渲染闪烁/色块 调研与修复方案（2026-12-25 19:50，仅调研+方案，未改设备/镜像）

## 1. 用户视频分析（两段，逐帧读）
- 视频1 `VID_20261225_192933.mp4`（21.77s，653f@30）：设置/通用/关于本机静态页面。
  设置列表图标只剩**纯色圆角底块**（橙飞行、蓝Wi-Fi、灰通用等），白色图形完全没有；
  `Apple账户` 的蓝白 logo 正常。对橙色图标做 48 帧（0.03s 间隔）跟踪：白色图形像素全程 0 → **静态持续缺失，不是闪烁**。
  （与本项目 v97–v100 已记录的 glyph 前景缺失同型：异常 glyph 层 opacity=0，CoreUI 解析 /
  RenderBox 独立 Stencil8 方向；见 report/GITHUB-RESEARCH-ICON-GLYPH.md）
- 视频2 `VID_20261225_193821.mp4`（4.86s，145f@30）：打开/切换 App 的动画期间
  （主屏 → 日历/设置窗口缩放），窗口内出现**成块矩形透明/旧内容空洞**（露出背后的主屏壁纸/图标），
  位置逐帧变化，动画结束后的静止帧完整正确（`v_2.2` 日历页正常）。
  → 不是整屏撕裂/背光闪，是离屏层/合成目标在动画帧上的**部分 tile 缺写或读到旧内容**（色块闪烁）。
  两症状并存，优先修视频2的动画缺块；图标缺图形另列。

## 2. 技术栈版本（本机现状）
- HotMetal2 (`IOS-26-Hot@35211cb`) → metal2vulkan bridge → Turnip `libvulkan_freedreno.dylib`
  （Mesa 26.2.0-devel，sha `85fda3b3`）+ 0110 BO 修复；内核 `sweet_gpu` staging（0332–0334/0338）。
- **关键发现：workflow 里 `M2V_SHA=720ef1ce` 是 2026-10-14 的提交**；
  steelbrain/metal2vulkan 在 **2026-12-19~22 合入了一批渲染/阴影修复**，我们的 pin 全部未包含：
  - #70 runtime: clear sRGB/UNORM twin shadows directly for endpoint colors（12-19 合并，改 shadow.rs/render_encoder.rs）
  - #94 Keep linear attachments within the buffer rows and resolve through compatible views（12-19）
  - #106 Runtime: reuse unchanged shadow mip levels between adjacent render passes（12-20）
  - #112 Runtime: allow swizzled render-target textures（12-20）
  - #120 Runtime: avoid temporary allocations for in-place colour reads and input writes（12-21）
  - #132 Runtime: reuse shadow mip levels across heap-placed pyramid passes
  - #75 (DRAFT) bound sampled and offset fragment shadow reads；#46 Coherent in-place color reads via VK_EXT_shader_tile_image
  - 本地 `phone/metal2/bridge/patches` 0001–0016/0100–0102 已有部分等价 backport
    （0008 padded-rows alias、0015 two-plane shadow、0016 tile-stores-within-rows、0100/0101），
    说明该方向此前已有此 bug 家族；但 12-21 后的上游修复仍未进本机。
- 本地 patch 0101 自己注释了已知风险：CA 1125x2436 用 AliasWrites 原地写、16x4 texel tile store 对
  奇数高度两平面 `_RB4` 控件快照会越界，需降级 shadow；若某些 surface 判定不准 → 逐帧块状错误。

## 3. GitHub 相似案例（已读正文/评论/diff 头）
1. **steelbrain/metal2vulkan#17** "Clear-loaded attachment self-read can reintroduce stale glyph/caret pixels (Spotlight)"
   https://github.com/steelbrain/metal2vulkan/issues/17
   - 现象：打字后旧字母/旧光标“残影”回归（stale pixels），与“该清掉却闪回旧内容”同家族。
   - 根因：读同附件 shadow 发生在 render pass color clear 之前，第一笔 draw 采样同附件时把旧 glyph 带回来。
   - 有 A/B 证据（91→0 组残影；3×40=120 旧像素→0），给了诊断性 patch（默认关的 env 开关，
     上游称应做结构性修复，非最终解）。
2. **tiann/iDroid#4976**（K70/Adreno 740 + Turnip，0.12.0-193/267）
   https://github.com/tiann/iDroid/issues/4976
   - 症状：UI 多处“flickering snow/black blocks”，无 crash；与 -89 对比是回归。
   - 日志计数：`rt-shape-in-place-refused-no-import`、`downloads-refused-no-import`、`unplaced-zeros`
     增长 → **in-place 读/导入被拒后补零**；指向 metal2vulkan 的 in-place/import 路径，
     作者列的候选变更含 #4713、#4631（metal2vulkan 升级）、#4561、#4313。
3. **denialwm/droidloom#172**（Adreno 620, Mesa 26.3 Turnip）
   https://github.com/denialwm/droidloom/issues/172
   - 图标条纹/错乱闪烁；A/B：`noubwc`、`sysmem` 干净；`nocb/nolrz/flushall/syncdraw` 仍错 → GMEM+UBWC 触发。
   - 后续 #184：GL(freedreno) 关 UBWC 也修 → a6xx UBWC 家族问题。
4. **denialwm/droidloom#185**（Adreno 730）
   https://github.com/denialwm/droidloom/issues/185
   - 下载界面元素局部消失/闪烁；`TU_DEBUG=flushall` 后 18/18、100/100、48/48 采样全恢复 → 缺 flush/同步类。
5. **K90 annibale#55**（iOS 移植）
   https://github.com/iola1999/hackios-redmi-k90-annibale/issues/55
   - 抖音视频区偶发白闪，UI/图文正常；日志 `[Metal] nil buffer from memory`（1440×3170 视频帧 18MB 包装失败）。
   - 与本视频2“窗口缺块”不同型，暂列低优先级。
6. **UniXNU-sheng#297**：DPU 多层扫描内屏分区闪烁，`dpu-layers=1` 恢复 → 整块显示合成，不是我们这种窗口内 tile 空洞；仅作 display 层对照。
7. 既有项目调研 `GITHUB-RESEARCH-ICON-GLYPH.md`：mccding/Snapdragon8Elite-Hackintosh#12 + PR#9（独立 Stencil8
   `DEPTH6_NONE` 等三点，实机验过）→ 对应静态图标缺前景，但那是原生 PM4 栈，与我们 m2v+Turnip 不同栈，需查
   m2v 的 standalone stencil/memoryless 路径（前端 `setStencilStoreAction:/setDepthStoreAction:` 是空实现）。

## 4. 推荐修复路线（按优先级；每步只改一个变量，全部可回滚）
### 阶段 A：先分层（只改 userdata `/var/local`，不动 boot/内核；约 2–3 次启动）
HotMetal2 启动时读 `/var/local/mtl2-tu-debug`（单行 TU_DEBUG，自动写 `/var/local/turnip-<proc>.log`）
或 `/var/local/mtl2-env`（KEY=VALUE，`TU_DEBUG=...`）；可同时加 `SWEET_M2V_MESSAGES=/var/local/m2v-msgs.log`。
同一动画重复录屏+抓 console（`SWEET GPU`/`SWEET MTL`/`SWEET SURF`/`SWEET FB`/MESA/Turnip 降级行）：
1) `TU_DEBUG=sysmem`（关 GMEM）→ 若空洞消失：GMEM tile store/resolve/UBWC 方向（droidloom#172）。
2) `TU_DEBUG=noubwc` → 若消失：a6xx UBWC 格式/导入方向（高价值，droidloom#172/#184）。
3) `TU_DEBUG=flushall`（或 `syncdraw`）→ 若消失：缺 flush/同步（droidloom#185）。
4) 看 `m2v-msgs`/console 是否有 `refused`/`unplaced`/`in-place`/`shadow` 降级计数：
   有 → metal2vulkan in-place/shadow 路径（iDroid#4976、m2v#17）。
5) 对照菜单 1 staging 与菜单 2 direct（或 CPU 菜单 4）：
   - 只有 staging 错 → 查内核 0332–0334/0338 的 fence/槽复用/dcache（不过视频2空洞露出主屏，静态帧正确，
     更像渲染层 tile 缺写，不是整屏拷贝；仍需对照确认）。
### 阶段 B：升级 metal2vulkan pin（证据最强的一步；重编 GPU userland）
当前 `M2V_SHA=720ef1ce`（2026-10-14）早于上游 12-19~22 合并的 #70/#94/#106/#112/#120/#132；
把 workflow 的 M2V_SHA 换到包含这些修复的 development/master 头（需核对最终 SHA 与 6 条 patch
对本地 0001–0016/0100–0102 的冲突：部分会被上游覆盖/替代，逐条 `git apply --check` 处理），
重建 `libvulkan_freedreno.dylib`+`libnative_metal_bridge.a`+`HotMetal2.bundle`，SHA 校验后做成 overlay 刷入。
重点预期：in-place colour read/input write（#120）、linear attachments/padded rows（#94）、
swizzled render target（#112）、twin shadow clear（#70）、mips shadow reuse（#106/#132）。
若不能整包升级，则按阶段 A 日志定向 cherry-pick 其中 1–2 个 patch（最小变量）。
### 阶段 C：若 A/B 指向本地 QA 特化路径（AliasWrites / tile_store_fits）
本地 0100/0101/0016 为省 shadow 拷贝把 CA 1125x2436 帧原地写；对奇数高度 `_RB4` 两平面快照的
tile-store 越界判断一旦不成立就会逐帧块错。先做 A/B：把 `PaddedReadsPolicy::AliasWrites` 降回 `Alias`
（或临时对特定 surface 走 shadow），若闪烁消失 → 修 `tile_store_fits` 条件/降级逻辑，而不是关功能。
### 阶段 D：静态图标色块（与闪烁分开）
- 按既有调研核实 m2v 的 standalone Stencil8 / memoryless / 颜色 mask（LA8/R8）处理，
  前端 setStencilStoreAction:/setDepthStoreAction: 空实现是否导致 RenderBox/CoreUI mask 缺失。
- 可先做 `mtl2-clients` 排除 iconservicesagent（走 CPU 路径）的对照，确认是 GPU 路径还是 CoreUI 数据层 opacity=0。

## 5. 先要的数据（下次上机时一并抓）
- 用哪套菜单（1 staging / 2 direct / 4 CPU）、v101c boot；闪烁时 console 的
  `SWEET GPU/MTL/SURF/FB`、`MTL2` 行、MESA/Turnip 日志、是否出现 `CRASH`/`fence wait`/`SMMU`。
- 闪烁发生时涉及哪个进程（backboardd / SpringBoard / Calendar）：录屏里是 App 开起动效时出现。
- 现有 overlay 里 `/var/local/mtl2-clients`、`/var/local/mtl2-env`、`/var/local/inject.conf` 内容。

## 6. 未做/未验证（诚实）
- 本轮未连设备、未刷机、未改镜像/内核/overlay；以上根因均为基于视频+Github 案例+本地 pin 版本的假设。
- 阶段 A 的 TU_DEBUG 变量效果尚未实测；阶段 B 新 M2V_SHA 与 patch 冲突尚未实际构建验证。
