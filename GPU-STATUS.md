# GPU 加速状态报告 · Redmi K20 Pro (raphael) iOS 26 · 2026-12-23

> 只写有源码/构建/设备日志支持的事实。尚未做的硬件测试明确标为「待验证」。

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
| RAP.BIN (v56img) | acebf965…97cf | CI 内核 + 2 处符号定位 NOP；反汇编见 `bl _clean_dcache64` |
| raphael-v56-entry.img | b102d9cd…3bb1 | 5 项菜单：1 staging console / 2 direct+gpukick / 3 quiet staging / 4 CPU quiet / 5 Restart |
| gpu-fix.simg (0x800000) | bed39c83…d316 | HotMetal2/Turnip + wland + 8-bit CA 全局偏好 + libhot_sysfix/inject.conf |
| raphael-v54-entry.img (boot) | fd9d0951…24e82 | 稳定 CPU 基线 |

Turnip 补丁栈已在本地验证：Mesa 85fda3b3 + UniXNU cd1b9757 的 9 个 patch + 0100 + 0110 全部可 apply，`tu_knl_darwin.cc` 存在。
metal2vulkan bridge 的 patch 未能本地验证（GitHub 拉取超时）。

## 4. 待验证（无硬件时间）

- V56 第 1 项（staging console）的日志：`SWEET GPU` bring-up、`SWEET MTL: v2`、`GPUDIAG gpustage=1`、`SWEET FB: GPU present stage=1`、`stage: … copies`、`SWEET SURF … fmt`。
- 0339 诊断内核 CI run 51224224352 已 dispatch（状态 in_progress）→ 若成功装回 V56 可看 surface 属性。
- 60 FPS、Liquid Glass live blur、应用兼容性：**无任何测量数据**。

## 5. 缺失项

- 无 fastboot 设备 → 不能写 0x800000、不能 boot V56。
- V51 重启瞬间的完整 kernel console / panic ring 未保存。
- 0338 上机效果未验证。
- 无 `fps` 计数器输出；上游 raphael 数字（GPU staging 18–52 fps）不是本机实测，本轮不引用为结论。
