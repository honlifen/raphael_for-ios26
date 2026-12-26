# K20 Pro D1 滑动性能 · GitHub 调研（2026-12-26）

## 结论与实机基线

优先比较同机 iOS 26 上的 GPU 暂存后翻转，先验证 GPU 暂存复制，再单独验证翻转。没有找到能直接应用于 D1 且经同一设置列表长测证明稳定 60 FPS 的补丁。没有修改内核、启动参数或设备。

[本地对照](V101E-D1-PACING.md)显示 D1 直接模式每秒 29.73 次 CPU 复制，VSync 37.10 次，两者中位间隔约 32 ms。手动滑动的 96 条记录中，复制中位约 6 ms，两次采样开始间隔中位 33.386 ms。其余时间包含渲染、等待、调度等，不能都归给 CPU 或 GPU。

## 同机 iOS 26 的首选参考

- [0361 实测](https://github.com/saurora37/IOS-26-Hot-raphael/commit/8e6df9271561d68aa1ae04fa653b7d36509b4ba0)和[实际差异](https://github.com/saurora37/IOS-26-Hot-raphael/commit/73fb7eb60195e81a5e1b00e759efd59cf92718ab)。作者在 SM8150-AC 上报告 300 次翻转、14 次丢弃、零失败，约 18.24 次/秒，未做交互长测。其收益是避免 GPU 暂存图到面板的约 10 MB/帧 CPU 搬运。D1 当前是另一条 CPU 直接复制路径。
- 检查[固定分支源码及构建脚本](https://github.com/saurora37/IOS-26-Hot/tree/6d9aec5a88c28aa3130f34f6477242571c156cb1/xnu/patches-26)。按脚本元数据核对外部补丁大小和 MD5，未执行外部脚本。0357 改 sweet_gpu_stage_flush 接口，仅在 VSync 选取 GPU 完成的整屏槽并调用 panel_flip_set_locked。0358 处理未启用的 VIG1 与正在扫描的槽。0359 加低地址槽位及映射。0360a-fetch 实际下载 0361 内容，和公开差异摘要相符，改用 ml_io_map_unmappable 映射两块预留内存，避免低地址分配失败。
- 已从本机 D1 实际 boot 解出 DTB，cont_splash_region 起点 0x9c000000，长度 0x02400000。raphael 的 UEFI uefiplat.cfg 和 PlatformMemoryMapLib.c 均声明相同的 36 MiB 保留区。上游两个槽在范围内，仍须核实运行时所有权、映射属性、显示通路和其他占用。
- D1 第 3 项有 sweetfb_gpustage=1，但 sweetfb_nogpu=1 令 AppleCLCD::presentGPU 提前返回。sweet_gpu.c 的 sweet_gpu_stage_flush 目前只有两个参数，完成后走 stage_copy_one。直接对本地 XNU 基线做 git apply --check，0357 在 sweet_gpu.c:810 失败，0361 在 :70 失败。单测补丁失败不代表完整依赖链不可移植。0351 和 0356 通过文本检查，前者要求跨度相同，后者调节 CPU 唤醒响应，均未证明能解决持续滑动问题。
- [同机后台性能报告](https://github.com/saurora37/IOS-26-Hot-raphael/blob/main/docs/PERFORMANCE.md)明确撤回了禁用相机服务的方向。可参考其进程采样法，不能据其整体 CPU 降幅推断本机帧率收益。

## 同机其他系统与跨设备验证

- iOS 16 的 [0120](https://github.com/marnov999/raphael-ios-gpu/commit/a5f7d72cd70ced17df6c1b8de9cb32b2402198ab) 用 sweet_mdp_iova 映射离散表面，交给显示引擎直接扫描。[实机记录](https://github.com/marnov999/raphael-ios-gpu/commit/c0e007c71bba431745fc96bd5e74eab39d33e3bc)报告桌面滑动从 25–29 到 54–60 FPS。之后 [0124](https://github.com/marnov999/raphael-ios-gpu/commit/2982514cdce0d63277f5ad7a3a65f81dca7cab56) 移除每帧连续页搜索与重复清零，结合 EAGL 修改，[后续结果](https://github.com/marnov999/raphael-ios-gpu/commit/d3e03fd49fcf9b272f32bfa5dc32d4c5d5d74cb5)为帧间隔中位 16.7 ms、漏刷新 2.5%。[0125](https://github.com/marnov999/raphael-ios-gpu/commit/25716dcfafa2a4e74fa6b39fdcb6d0880ca0209a) 按实际有表面的图层选择路径，避免交替闪烁。EAGL 与本机 HotMetal/Turnip 有别，D1 的采样还包含源裁剪，不能直接复用旧驱动。
- iOS 18 的 [0275](https://github.com/WuLiao-office/k20pro-ios18/commit/b7908b3da4f6626f05ce5c8d087fea25ed48e653) 提交前先 zcPoll，再保护表面并映射；[0277](https://github.com/WuLiao-office/k20pro-ios18/commit/3ca6b55d5fd7893d46a2d1039bfaa93f036b2250) 单独统计扫描和锁存。[实测](https://github.com/WuLiao-office/k20pro-ios18/commit/60f897bfc8a8cafddca0d06336e4226de7a28ce5) 活跃时每秒提交 55–60 次，[后续反馈](https://github.com/WuLiao-office/k20pro-ios18/commit/4aaaf6916305f2d196016b1282862a39fb5c407a)仍卡且有 GPU 等待超时。应复用分段计时和缓冲区生命周期检查。
- 另核对 Scion [#77](https://github.com/Scion-Project/xnu/pull/77)、[#80](https://github.com/Scion-Project/xnu/pull/80)、[#103](https://github.com/Scion-Project/xnu/pull/103) 的差异与实测评论。S9 平台不同，#80 测试未显示稳定收益。iDroid [#3711](https://github.com/tiann/iDroid/issues/3711) 使用 Android 宿主和不同 Adreno，不能直接迁移。
- 检索含 raphael / SM8150、SweetFramebuffer、sweetfb_hz、sweetfb_direct、frame pacing、SwapEnd、scanout、GPUFLIP、30/60 FPS，覆盖仓库、提交、问题、PR、分支和 fork。核对 marnov999/ios26-sweet、saurora37/IOS-26-Hot 与 liu666999 fork 的目录。两个 saurora37 仓库的 Discussions 接口返回 410，部分搜索请求失败，不能说明没有其他方案。

## 建议的试验顺序

1. 保留 D1。先比对 GPU 暂存与 CPU 直接复制的实际源裁剪、触控、亮度、圆角、同步与回退，标明每帧生产者、提交、复制、显示锁存的时间。仅在支持条件成立时评估 0357–0361。
2. 在同一候选内核比较 GPU 暂存复制与 GPU 暂存翻转，保证唯一变量是翻转开关。记录实际显示帧、间隔 P95、超过 50 ms 的停顿、丢弃、恢复、黑块及重启，不能只看交换次数。无稳定收益或出现闪烁即保留 D1。
3. 若提交端已慢，先定位合成、等待及分配耗时，再决定是否值得重做 MDP SMMU 直扫。此次没有申请或触发构建、刷机。
