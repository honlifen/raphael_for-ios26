# GPU 加速状态报告 · Redmi K20 Pro (raphael) iOS 26 · 2026-12-23

> 只写有源码/构建/设备日志支持的事实。尚未做的硬件测试明确标为「待验证」。

## 0. 2026-12-23 11:15 V56 staging 首次实测（重大进展）

- 菜单1 `GPU console (staging)`（0338+0339 内核，sweetfb_gpustage=1，8-bit CA 偏好 + libhot_sysfix）→ 不再重启，进入 SpringBoard 桌面（用户录屏 69s，`report/v59-v56-staging-ok.mp4`）。
- 成功：gmu 7 firmware blocks → init result babeface BOOTED, hfi_ctrl 1 → zap auth and reset rc 0 → bring-up done in 205 ms → pool peak 73 MB → SWEET MTL v2 method 1/15/2/3/13/5/6/8/14/4/16 → `SWEET FB: 5s: 91 swaps (18.2 fps), 91 panel copies, avg copy 1366 us`（其他 5s 段: 7.8/8.8/6.0/1.2 fps, avg copy 1366–9599 us）。
- 仍未好：部分图标空白（TV/Wallet/Maps 等），顶部 widget "Waiting..."，液态玻璃仅一点效果。0339 抓到 SpringBoard 仍在建 10-bit `b3a8` (0x62336138) 2-plane 448x256 surface（id 64）及 128x128 `0x52476841`(RGhA) bpe8 surface；backboardd 主面 1125x2436 BGRA8 正常。推测剩余黑图标与这些未 remap 的 10-bit 面相关。
- 下一步 V57：V56 + `sweetsurf10=2`（所有进程 10-bit→单 plane BGRA），sha `993ef288…d0e6`，待 fastboot boot。

## 0.1 2026-12-23 11:40 V57（sweetsurf10=2）无改善 → 方向转 Metal 前端诊断

- V57（V56 + sweetsurf10=2，所有 10-bit → BGRA）实测：图标问题不变（FaceTime 绿底缺白图案、TV/Wallet 黑壳、时钟部分指针、Photos/Notes/Games 正常、Settings 列表图标只有彩色底板、widget Waiting），约 15.4 FPS。→ 10-bit remap 不是原因。
- 源码证据（IOS-26-Hot@35211cb phone/metal2）：Wave5 图标修复 (bitCodeHash/libraryId/specializedName/MTLLinkedFunctions)、Wave6 纹理池范围 (canPoolTextureDesc L252) 均在当前 HotMetal2 二进制中存在。
- V58 诊断包（V56 基线 + 只加日志）：gpu-fix2.simg sha bda828b2…（mtl2-env: SWEET_MTL2_LOG_PIPELINES=1；mtl2-telemetry；mtl2.log→/dev/console；m2v-cache/{backboardd,SpringBoard,iconservicesagent}/pipelines.log→/dev/console）＋ V58 镜像 f4bc0229…（内核 1c984e60… = 0338+0339+0340，surface log 1024）。待上机。

## 1. 当前设备状态（最近一次实测）

- 稳定 boot：`raphael-v54-entry.img`（sha256 `fd9d0951…24e82`）→ 桌面 + Wi-Fi 可用（CPU 绘制，`sweetgpu=0 hotmtl=0`）。
- 0x740000 userdata：WiFi overlay（wland/EFS）；0x800000：GPU 测试 overlay `gpu-fix.simg`（待写）。
- **GPU 加速：尚未通过。** 最近一次 GPU 实测是 V51（2026-12-22 20:30）：
  - 已看到：GPU 固件加载、GPU pool 峰值约 73 MB、`SWEET MTL: v2 backboardd peak 73 MB of GPU pool`、v2 method 1/3/15/16 被调用 → HotMetal2 + Turnip 已起。
  - 约 60 s：SpringBoard 创建 `id 4 272x184 fmt 0x42475241`（BGRA8）与 `id 5 312x202 fmt 0x4c413038`（LA08 bpe 2），随后控制台冻结；62 s Apple logo，64 s 回锁屏 → UI/系统重启。
  - 可见日志无 SMMU fault / DeviceLost / panic。上游 raphael 文档记录的 `backboardd ogl-context.cpp:1186 push_surface` 断言就是我们这次可疑触发点；本轮已从 dyld shared cache 反汇编确认该断言为 `found != slist->end()`（CA::OGL::Context::push_surface，0x183f0d3f0，line 1186），即传给 OGL context 的 surface 不在其链表里（不是 SMMU/GPU hang）。
- 之后未再拿到设备（fastboot 未连接），V56 未上机。

## 2. 本轮修改（分支 gpu/raphael-a640）

- `gpu/patches/0338-raphael-gpu-stage-dcache.patch`：staging 拷贝完成后对目标 `fPixels` 做 `clean_dcache64`（上游 raphael 0348 的缺口）。
- `gpu/patches/0339-raphael-surface-keys-diag.patch`：前 64 个 IOSurface 创建时打印属性字典 key/value（诊断）。
- `gpu/patches/0110-bo-finish-clears-under-lock.patch`：raphael Turnip BO 生命周期修复。
- `gpu/tools/make_gpu_overlay.py`、`gpu/tools/apply_kernel_nops.py`、`gpu/tools/install_kernel_artifact.py`、`gpu/tools/summarize_console.py`、`gpu/v56-unixnu.toml`。
- `.github/workflows/raphael-kernel.yml`：checkout、0338/0339 注入、NOP 后处理、RAP.BIN 上传。
- `.github/workflows/raphael-gpu-userland.yml`：Turnip/bridge/HotMetal2/libhot_sysfix 构建（尚未运行）。
- `GPU-AUDIT.md`：完整审计、说明与验证方案。

## 3. 已完成的构建与校验

| 产物 | sha256 | 说明 |
|---|---|---|
| kernel.development.sweet (CI run 51216385302) | 61d6a421…0328 | 含 0338（在 0334 之上） |
| RAP.BIN (v56img) | 7b68f96e…4460 | 0338+0339 CI 内核 + 2 处符号定位 NOP；含 0339 surface key 日志 |
| raphael-v56-entry.img | cc18e285…c87d | 5 项菜单：1 staging console / 2 direct+gpukick / 3 quiet staging / 4 CPU quiet / 5 Restart |
| gpu-fix.simg (0x800000) | bed39c83…d316 | HotMetal2/Turnip + wland + 8-bit CA 全局偏好 + libhot_sysfix/inject.conf |
| raphael-v54-entry.img (boot) | fd9d0951…24e82 | 稳定 CPU 基线 |

Turnip 补丁栈已在本地验证：Mesa 85fda3b3 + UniXNU cd1b9757 的 9 个 patch + 0100 + 0110 全部可 apply，`tu_knl_darwin.cc` 存在。
metal2vulkan bridge 的 patch 未能本地验证（GitHub 拉取超时）。

## 4. 待验证（无硬件时间）

- V56 第 1 项（staging console）的日志：`SWEET GPU` bring-up、`SWEET MTL: v2`、`GPUDIAG gpustage=1`、`SWEET FB: GPU present stage=1`、`stage: … copies`、`SWEET SURF … fmt`。
- 0339 诊断内核 CI run 51224224352 已 success 并装入 V56（RAP.BIN 7b68f96e…）。
- 60 FPS、Liquid Glass live blur、应用兼容性：**无任何测量数据**。

## 5. 缺失项

- 无 fastboot 设备 → 不能写 0x800000、不能 boot V56。
- V51 重启瞬间的完整 kernel console / panic ring 未保存。
- 0338 上机效果未验证。
- 无 `fps` 计数器输出；上游 raphael 数字（GPU staging 18–52 fps）不是本机实测，本轮不引用为结论。
