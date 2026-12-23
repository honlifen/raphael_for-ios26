# Redmi K20 Pro (raphael) iOS 26 GPU 审计与分阶段修复

状态：**进行中**。稳定基线仍是 boot 分区的 V54（`sweetgpu=0 hotmtl=0`，CPU 桌面 + Wi-Fi 可用）。GPU 路径只在独立测试镜像 V56 中验证，不修改 boot 分区。本文只记录已经被源码、构建结果或设备日志支持的事实；尚未做的硬件验证明确标为“待验证”。

## 1. 稳定基线与 GPU 分支

- 稳定 boot：`raphael-v54-entry.img`（sha256 `fd9d0951…24e82`），ADT 含 `/arm-io/wlan`，GPU 关闭。
- GPU 测试 boot：`raphael-v56-entry.img`（sha256 `db01e3fb…33db`），RAM `fastboot boot`，不写 boot。
- 内核基线：`kernel-263.rap.noapps`（sha256 `6b3bf689…a615`），已包含 0003–0331 与 0332/0333/0334；**不含** 0338（待 CI 重建）。
- ADT：93500B，含 `/arm-io/wlan`、`gpufw,a640_gmu.bin`、`gpufw,a630_sqe.fw`、`gpufw,a640_zap.mdt`、`gpufw,a640_zap.b02`；面板 1080×2340，逻辑画布 1125×2436。
- GPU overlay：`gpu-fix.simg`（sha256 `bed39c83…d316`，userdata `0x800000`），含 HotMetal2/Turnip、wland 修复、8-bit CA 偏好、`libhot_sysfix` 注入配置；不覆盖 `0x740000` 的 WiFi overlay 或 EFS。

## 2. 已复现的 V51 失败

V51 的 `prepare.sh` 实际保留了 `-v`/`sweetfb_noconsole=0`，录屏 `VID_20261222_202856.mp4` 显示：

- GPU bring-up 成功（`SWEET GPU: …`、`SWEET MTL: v2 backboardd`，GPU pool 峰值约 73 MB）。
- 约 60 s：`SWEET SURF: SpringBoard create id 4 272x184 fmt 0x42475241`（BGRA8）与 `id 5 312x202 fmt 0x4c413038`（LA08，bpe 2），随后 `sel 20/35`，控制台冻结。
- 62 s：Apple logo；64 s：锁屏（12:58）。这是 **UI/系统重启**，不是单纯的黑屏。
- 可见控制台里没有 SMMU fault、DeviceLost、panic 文本；与上游 raphael 记录的 `backboardd ogl-context.cpp:1186 push_surface` 断言/重启一致。缺失：V51 的 kernel panic/ring 日志，以及重启瞬间的完整 console。

V51 没有启用 `sweetfb_gpustage=1` 或 `sweetfb_gpukick=1`：它走的是 direct GPU present，会改 DPU scanout stride。

## 3. 0332/0333/0334 审计

完整上游补丁 + 0332/0333/0334 已应用到 xnu-12377.121.6 的工作树（`/root/rap-build/gpu-audit/xnu-final`；0134 firehose 头文件因本地依赖未 stage 而失败，与 GPU 无关）。

- 0332：`sweetfb_gpustage=1` 把 GPU blit 写入 pool 内 staging image，present 后 CPU 同步拷贝到 panel；direct 模式可选 `sweetfb_gpukick=1` 写 `CTL0_START`。`sweet_gpu_panel_stride()` 在 direct 模式切换 VIG0/VIG1 的 YSTRIDE0。
- 0333：`A6_POOL_SIZE` 16→32 MiB；两个 staging 槽（0x600000 / 0x1000000，各 0xA00000）；`sweet_gpu_stage_flush()` 在 vsync 异步拷贝 fence 已完成的槽；`sweet_gpu_present()` 在复用槽时只等待两帧前提交的 fence。
- 0334：GPU reset 时取消 pending staging 帧；flush 在 `memcpy` 期间释放 `sweet_gpu_lock`；CPU fallback 取消 pending；`presentGPU()` 入队前先 flush 已完成的 staging 帧。
- **缺口 1（已写补丁 0338）**：`stage_copy_one()` 只对 GPU 写入的 staging 源做 `flush_dcache64(..., FALSE)`（clean+invalidate），`memcpy` 到 `fPixels` 后没有对目标做 dcache clean。上游 raphael 0348 用“staging memcpy 后目标 dcache clean”修白噪点带。0338 在 memcpy 后对目标行范围调用 `clean_dcache64`，需重建内核后验证。
- **诊断 0339**：`SweetSurface.cpp` 在创建前 64 个 surface 时打印 IOSurface 属性字典的 key/value，用于判断触发 `push_surface` 的 surface 是否 memoryless、像素格式/属性是否异常；只增加日志，不改变行为。
- **风险 2（未改）**：`DISPLAY_STAGE_STRIDE=0xA00000` 对 1080×2340、4352 pitch 足够（10,183,680B < 10,485,760B），但如果 `sweetpanelh` 变成 2436，单个槽会溢出到下一槽；后续可把 stride 改 0xB00000 并保持总池 < 32 MiB。

## 4. GPU 上电/GMU/HFI/SQE/SMMU/命令环/fence 审计（源码 + V51 日志）

- 固件：从原厂 raphael `vendor.img` 抽出 `a640_gmu.bin`、`a630_sqe.fw`、`a640_zap.mdt/.b00/.b01/.b02`，由 `mkpayload.add_gpufw_to_adt()` 写入 ADT 的 `/chosen` `gpufw,*` 属性；V51 日志显示 GPU 固件加载和 bring-up 成功，无“no firmware a640_gmu.bin”错误。
- 地址：raphael 的 `pil_gpu_region` / `modem_region` / `pil_wlan_fw_region` 与 RMX1931 不同；内核补丁 0127/0128 的 GPU/ZAP 地址按 SM8150/Adreno 640 适配。V51 已运行到 `gmu: init result babeface BOOTED`、`MHz perf vote`、`zap: auth and reset rc 0`（见上游 raphael HANDOFF/GPU.md 的历史日志；本机当前 V56 还需重新采集）。
- ABI：`/dev/sweet_gpu` 的 v2 user client 实现 NativeAdreno ABI v1（`NativeAdrenoABI.h`）：Query/GetDeviceInfo/BoAlloc/BoMap/BoFree/BoCpuMap/BoCpuUnmap/Submit/WaitFence/BoImport/GetTimestamp/CreateQueue 等；`/dev/pmem` 用于固件/GPU 池映射。需要在本轮 V56 日志中确认 `HotMetal2` 打开 `/dev/sweet_gpu`、提交 IB、看到 fence 完成且无 SMMU fault。
- SMMU/fence：V51 录屏可见部分无 `smmu fsr`、`DeviceLost`、`fence wait` 报错；但控制台只覆盖启动后一段，且 V51 使用 v0.8.1 HotMetal2 + `turnip-fix-10`（含 BO-finish 0110 修复）而非早期会 SMMU fault 的 Turnip。V56 会重新验证。
- 命令环/present：0332-0334 的 staging 是当前 raphael 推荐路径（上游 raphael 文档记录 GPU staging 18–52 fps，0348 后白噪点消失）。direct 模式会改变 DPU stride，仅作为对照项保留。

## 5. 10-bit framebuffer / 8-bit BGRA / QuartzCore / backboardd

- V31 root 实测：
  - `/private/var/mobile/Library/Preferences/com.apple.backboardd.plist` 已有 `CAEnableDeepFramebuffer=false`、`CAEnableFramebufferCompression=false`、`CAEnableIOSurfaceCompression=false`（143B bplist）。
  - `/System/Library/xpc/launchd.plist` 的 backboardd job 已有 `CA_DISABLE_FRAMEBUFFER_COMPRESSION=1`。
  - `/private/var/mobile/Library/Preferences/.GlobalPreferences.plist`（原文件 89B）只有 `AppleLocale`/`AppleLanguages`，**缺 3 个 CA key**；`/private/var/preferences/.GlobalPreferences.plist` 不存在。
  - 没有 `/private/var/local/inject.conf`，也没有 `/usr/local/lib/libhot_sysfix.dylib`。
- 因此 V51 的 overlay-gpu 只放了 HotMetal2.bundle 和 mtl2 配置，没有在 backboardd `main()` 之前把全局/进程级 8-bit 设置落地，也没有 `libhot_sysfix` 构造器注入；这符合上游 WAVE 6 “Boot #1 上 backboardd 先开 IOMFB、后加载 SweetMetal2 导致 10-bit b3a8 swapchain” 的已知问题。
- 新 overlay（`gpu-fix.simg`）将：
  - 在 mobile `.GlobalPreferences.plist` 合并 3 个 CA key（保留 AppleLocale/AppleLanguages），并创建 `/private/var/preferences/.GlobalPreferences.plist`；
  - 创建 root/preferences 的 `com.apple.backboardd.plist`；
  - 放入 `/usr/local/lib/libhot_sysfix.dylib` 和 `/private/var/local/inject.conf`（backboardd、SpringBoard、containermanagerd、akd、cdpfd），内核 `exec_inject` 会在 `sweet_apply_overlay()` 之后、`load_init_program()` 之前读取它；
  - 保留 v54 launchd.plist 的 backboardd env 与 wland job。
- 注意：SWBLOB 写入器固定把文件 uid/gid 设为 0；mobile 全局 prefs 因此设为 0666，供 mobile 读取/写入；现有 mobile `com.apple.backboardd.plist` 不被覆盖（保持 501:501/0600）。
- 8-bit 目标：swapchain 应为 `0x42475241`（BGRA8）；若日志仍出现 `0x62336138`（b3a8）或 `0x4c413038`（LA08）相关 push_surface 断言，需继续检查 QuartzCore/IOSurface ABI 与 HotMetal2 版本。

## 6. 用户态/版本

- 当前 V51/V56 测试使用：`HotMetal2.bundle`（v0.8.1 构建，HotMetal2 21,691,168B） + `libvulkan_freedreno.dylib`（raphael `turnip-fix-10`，17,276,784B，sha1 `1b31f815…`，含 0110 BO-finish 锁修复）。
- `mtl2-clients`：`*` 排除 `chronod`、`cameracaptured`、`WidgetRenderer_Default`、`PosterBoard`；`mtl2-primelist` 含 QuartzCore/RenderBox/CoreUI/MediaCoreUI 的 default.metallib。
- `libhot_sysfix` v0.8.1 提供 backboardd 8-bit 构造器、SpringBoard/backboardd 的 `CABackdropLayer` 旁路（默认旁路；`/var/local/live-glass` 可恢复 live blur）、containermanagerd/akd/cdpd 修复。
- 仍待核对：HotMetal2 二进制的实际 `CAEnable*` 写入路径、`mtl2-clients` 是否应包含 `iconservicesagent`（上游最新保留 GPU）、Turnip 版本与内核 v2 ABI 是否完全匹配。V56 控制台日志会给出 `MTL2`/`SWEET MTL` 证据。

## 7. 复现与 CI

### 本地
```bash
# 生成 GPU overlay 目录（需要本地 raphael build 产物）
python3 gpu/tools/make_gpu_overlay.py --build-root /root/rap-build --out /root/rap-build/gpu-audit/overlayroot
# SWBLOB + Android sparse 镜像（0x800000）
python3 /root/rap-build/v32/mkswblob.py /root/rap-build/gpu-audit/overlayroot gpu-fix.bin --prefix ''
# sparse 头：0xED26FF3A，块 4096，写起点 0x800000，见 PROGRESS
```
V56 镜像构建树在 `/root/rap-build/v56img`（`bash local.sh`，约 3–4 分钟），产物 `raphael-v56-entry.img` 由 `pack.py`/`verify_image.py` 校验。该树依赖本地 UEFI 构建目录 `/root/rap-build/uefi` 与 raphael ADT 工具，不在本仓库内。

### GitHub Actions
- `.github/workflows/raphael-kernel.yml`：新增 `actions/checkout@v4`，固定 `saurora37/IOS-26-Hot@35211cb`，恢复 0288/0332/0333/0334/0335，并复制 `gpu/patches/0338-raphael-gpu-stage-dcache.patch`（sha256 校验）。构建后用 `gpu/tools/apply_kernel_nops.py` 按符号定位去掉帧转储与 `_sweet_apps_layout` 两个运行期调用，产物同时含 `kernel.development.sweet` 和可直接用作 RAP.BIN 的 `RAP.BIN`。
- 本地更新内核：`python3 gpu/tools/install_kernel_artifact.py <raphael-xnu.zip> --dir /root/rap-build/v56img`（校验 artifact SHA256S，按符号 NOP，更新 V56 的 device.py/verify_image.py 内核哈希）。
- `.github/workflows/raphael-gpu-userland.yml`（新增，未在本机运行）：固定 IOS-26-Hot@35211cb、UniXNU@cd1b9757、Mesa@85fda3b3、metal2vulkan@720ef1ce，应用 raphael `0110` Turnip 修复，构建 `libvulkan_freedreno.dylib`、metal2vulkan bridge、`HotMetal2.bundle`、`libhot_sysfix.dylib` 并上传 `raphael-gpu-userland` artifact。该工作流需要使用 `macos-15` runner；尚未实际触发验证。

## 8. 分阶段硬件验证方案

| 阶段 | 验证内容 | 通过判据 | 当前状态 |
|---|---|---|---|
| 0 稳定回退 | V54 boot（CPU 桌面 + Wi-Fi） | 能进桌面、Wi-Fi 开关可用 | 已验证 |
| 1 GPU 上电 | V56 项 1（staging console） | 日志出现 `SWEET GPU` bring-up、`SWEET MTL: v2`、无 SMMU fault | 待测 |
| 2 GMU/HFI/SQE | 同上，查 `gmu: init result babeface`、`hfi`、`perf vote`、`zap: auth and reset` | 645 MHz/675 MHz 投票成功，HFI 无超时 | 待测（V51 历史已过） |
| 3 命令执行/显存 | `SWEET MTL` 提交计数、fence 完成、`stage: … copies` | fence 增长、无 `fence wait`/`DeviceLost` | 待测 |
| 4 Vulkan | `Turnip Adreno (TM) 640`、`v2_turnip`、`VK_KHR_*` | 设备注册、pipeline 创建成功 | 待测 |
| 5 Metal | `SWEET MTL: v2 backboardd/SpringBoard`、`m2v` pipeline | HotMetal2 设备注册且提交非零 | 待测 |
| 6 CoreAnimation | 锁屏/桌面 surface `fmt 0x42475241`、无 `b3a8`/`push_surface` 重启 | 稳定进锁屏 >120s，动画可操作 | 待测 |
| 7 SpringBoard/应用 | 设置、滑动、打开应用 | 无重启/崩溃，FPS 与 GPU busy 记录 | 待测 |

V56 菜单：
1. `GPU console (staging)` — 首选，日志可见；
2. `GPU console (direct)` — `sweetfb_gpukick=1` 对照；
3. `GPU quiet (staging)` — 通过后静默验证；
4. `CPU quiet` — 回退；
5. `Restart`。

## 9. 缺失项（不得伪造）

- V51 的完整 kernel console/panic ring（重启瞬间）未保存；V56 需要重新采集。
- 0338 内核尚未在 Actions 重建/实机验证。
- 尚未看到 V56 的硬件日志；不能声称 push_surface 已解决。
- `raphael-gpu-userland.yml` 尚未实际运行；其产物哈希未验证。
- 60 FPS 性能、Liquid Glass live blur、应用兼容性尚无本轮实测数据。
- 固件/设备分区与 EFS 备份按用户要求不进入仓库、不上传。
