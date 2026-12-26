# v101d · 2026-12-26 · K20 Pro GPU 内存池调查

## v101c 实机证据

手机仍运行原来的 v101c。通过私有热点 DIAG / KLOG 只读观察约 243 秒，444 份快照，最大采样间隔 695 ms。机主报告矩形缺块多到无法逐次统计。未取得可对时录像或三组各 10 次的独立结果，不将失败次数换算成闪烁次数。

| 实机指标 | 观察开始 | 观察结束 |
| --- | ---: | ---: |
| 开机秒数 | 1187.782 | 1431.094 |
| 内存池失败计数 | 745 | 1293 |
| CPU 送显 | 9746 | 12299 |
| GPU 直接送显 | 0 | 0 |
| GPU 恢复 | 0 | 0 |
| 崩溃计数 | 7 | 8 |

- 548 条失败日志与计数增量一致。申请 25,165,824 字节共 463 次（84.5%），26,263,552 字节 48 次，22,691,840 字节 35 次，23,134,208 字节 2 次。后三类均大于池化阈值 12 MiB，exact 补丁不会直接处理。
- 失败日志已用量为 889–959 MiB，总池为 1008 MiB。按报告的已用量向下取整后保守估计，所有失败时报告的剩余总量都大于申请大小。原版在尝试失败后重新加锁读取用量，存在竞争窗口，且没有最大连续块数据。因此碎片化是优先假设，未确认实机根因。
- 开机 1296.115–1379.932 秒内 CPU 送显增加 727 次，失败计数保持 1254。不能确定这一段的视觉表现。一次失败也不一定导致丢帧。
- 开机 1240.095 秒 iconservicesagent 出现 SIGSEGV，1243.707 秒出现该服务触发合成器保留额度的记录。后者发生在崩溃之后，属于额度拒绝，与连续池分配失败分开统计。没有证据证明这次崩溃由闪烁引起。
- 前一轮已确认 sweetfb_nogpu=1。AppleCLCD::presentGPU 直接返回 false，最终由 CPU 逐行复制，应用和合成器仍使用 GPU。原 diag01 的 GPU staging 采样点不会覆盖这条路径。

## 源码和 GitHub 调查

检索本仓库、IOS-26-Hot 及 fork、UniXNU SM8150、iDroid、metal2vulkan 的仓库、开放及关闭问题、PR 和提交。关键词包括 sweet_gpu_pool、darwin_bo_finish、sweetfb_nogpu、SWEET GPU: pool: no、VK_ERROR_OUT_OF_DEVICE_MEMORY、iconservicesagent、SweetMetal2 24 MB。IOS-26-Hot Discussions API 返回 410，未找到已在 raphael 验证的同症修复。

- [构建流程](https://github.com/honlifen/raphael_for-ios26/blob/f8f4d11c5a5bffc0dd2a7125bb56e42cdb59098c/.github/workflows/raphael-gpu-userland.yml) 固定 [metal2vulkan 720ef1ce](https://github.com/steelbrain/metal2vulkan/blob/720ef1ce9ae2a2068999a8675717418b9416283e/crates/metal2vulkan-runtime/src/memory.rs)，[Hot 的 0100 补丁](https://github.com/saurora37/IOS-26-Hot/blob/35211cb1c8b01a3903a8bba8b005c6a2a7aa506b/phone/metal2/bridge/patches/0100-sweet-8mb-memory-blocks.patch) 将块从 64 改为 24 MiB。仅凭请求大小无法确定调用方或手机实际库版本。
- 当前 place 会遍历候选内存类型，keep_room 的预分配失败会跳过。Turnip 的 BoAlloc 失败返回 VK_ERROR_OUT_OF_DEVICE_MEMORY。内核 v2PoolAllowed 对普通进程有 384 MiB 上限和 160 MiB 合成器保留额，backboardd 和 SpringBoard 豁免。sweet_gpu_pool_try_alloc 在两段 512 和 496 MiB 空间中寻找足以容纳申请的最小连续空闲段，不能拼接。
- [已合并的 #95](https://github.com/steelbrain/metal2vulkan/pull/95/files) 与[提交 c4f54f2](https://github.com/steelbrain/metal2vulkan/commit/c4f54f2f9203cfc9f7d5741361b56d33e5c81b03) 在预留前复查归还的图像内存。旧版没有新版的预留锁、唤醒计数和停止状态，只移植复查思路。两次查询间窗口很小，不能预期与新版等效。
- [#76](https://github.com/steelbrain/metal2vulkan/pull/76/files) 的 Adreno 825 空闲块保留策略可能加剧此处内存压力，未引入。[iDroid #4620 评论](https://github.com/tiann/iDroid/issues/4620#issuecomment-8003185923) 为 KGSL 主机驱动崩溃，本机是 Darwin 后端，不能套用。

## 离线验证和局限

- 在隔离目录对原始与诊断版 sweet_gpu.c 各编译一个 Mach-O arm64 对象，接口符号通过，均有 19 条警告，去掉位置后内容一致。未完整链接内核。
- 主机运行实际分配器，模拟锁和日志。总量用尽与碎片化可区分。四个 16 MiB 空洞不能满足 24 MiB，12 MiB 成功，释放相邻块并合并后 24 MiB 成功。
- 固定版 memory.rs 的 Git blob 为 de3df1e210321ce24b256693e37b0bb4d4f83086，应用 0100 后核对哈希。四个版本各 5 项 Rust 测试通过。首次未命中后模拟归还时，复查版无需新分配。在最大可用 16 MiB 的模拟设备上，按需版将 12 MiB 的图像从失败变成成功。测试替代了 Vulkan 设备和内存池，未编译完整 HotMetal2、未生成设备镜像。
- 只读采集测试 4/4，旧版主机测试 10/10（在隔离目录使用已校验的 BootShim 和 DTB）。原件、手机及 GitHub 均未改动。详细复现步骤见 [实验包](../../src/v101d/README.md)。

建议先单独验证内核 pool.patch，再独立验证 observe.patch 能否区分预热及前台失败。如果只有预热失败，回查 CPU 读取源帧的完成时机和合成层。若图像最终失败与缺块对齐，优先单测 exact，再单测 recheck。禁止将本次主机结果标记为实机修复。
