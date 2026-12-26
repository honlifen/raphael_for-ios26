# K20 Pro v101e · CPU 复制路径诊断 · 2026-12-26

## 已有实机对照

v101c 以 sweetfb_nogpu=1 运行，GPU 仍参与合成。下表为此前机主观察和实机计数。本轮重新读取两个完整 KLOG 区间，分别确认 30、18 次滑动及零条新增 pool: no。没有该时段的外部录像或 v101e 记录。

| 顺序 | 调用方式 | 滑动 | CPU 复制增量 | 观察 |
|---|---|---:|---:|---|
| 1 | Direct | 10 | 370 | 未见闪烁 |
| 2 | VSync | 10 | 431 | 严重闪烁 |
| 3 | Direct | 10 | 346 | 未见闪烁 |
| 4 | VSync | 6 | 275 | 闪烁 |
| 5 | Direct | 6 | 222 | 闪烁 |
| 6 | VSync | 6 | 234 | 闪烁 |

六组内存失败计数保持 1457，GPU 直接送显和恢复均为 0。新增内存池失败并非本现象的必要条件。两种复制时机都能复现，顺序效应与画面负载仍未控制。已恢复原 Direct。此次另做只读约 10 秒空闲采样，1 次 swap、0 条 R101E，符合旧内核预期。本轮没有新增触摸指令。

## GitHub 和源码复核

检索了 UniXNU raphael / SM8150、IOS-26-Hot 及 fork、iDroid、metal2vulkan、SweetFramebuffer fence、sweetfb_direct、SwapEnd IOSurface、Turnip flicker 等仓库、提交、问题与 PR。IOS-26-Hot Discussions 返回 410。未发现可直接用于本分支且已在这台设备验证的修复。

- [iDroid #3106](https://github.com/tiann/iDroid/pull/3106/files) 按 IOSurface 的待完成写请求索引队列，完成后定向唤醒读者，并处理断开和超时。[#149](https://github.com/tiann/iDroid/pull/149/files) 在 Android 图像读者达到上限时等待面板释放旧图。这里没有相同的 Android 图像队列，复用的是验证所有权和生产者完成时机的方法。
- [metal2vulkan #98](https://github.com/steelbrain/metal2vulkan/pull/98/files) 为交换链图像获取引入二进制信号量。当前 XNU 的 CPU 复制没有该交换链接口。[K70 #4976](https://github.com/tiann/iDroid/issues/4976) 与 [Adreno 722 #625](https://github.com/tiann/iDroid/issues/625) 的重绘相关异常和驱动对照仅作参考。
- [K20 Pro iOS 18 的 0263](https://github.com/WuLiao-office/k20pro-ios18/commit/be91cbb6d64aa529a0245732f3cf7a5079e5b624) 修改 XNU 11215 的 MDP 快速路径。[vince 扫描补丁](https://github.com/okeyletsgostar/ios-mido/commit/ac1bbcec9d3897c7d9e9179daff3cccad1d56e7d) 面向零复制扫描。本机 XNU 12377 是 CPU 逐行写入面板缓冲区，未照搬。
- [固定版前端](https://github.com/saurora37/IOS-26-Hot/blob/35211cb1c8b01a3903a8bba8b005c6a2a7aa506b/phone/metal2/NativeBridgeMetalFrontend.mm) 的 presentDrawable 注册完成回调。不能单凭内核局部未见等待就认定生产者没有同步。
- 本地 SweetFramebuffer.cpp 的 SwapEnd 适配 0x588 记录后调用 swap，立即路径在 fPresentLock 下执行 present，定时器路径延后取 fPending。两条路径均可能进入 CPU 分支。sweet_surface_copy 按 ID retain 对象，不能据此确定像素内容被冻结。对当前层，CPU 循环前未见与该表面绑定的生产者 fence 检查。copyRow / copyRowScaled 包含亮度、圆角及最近邻缩放，不能直接比较未经变换的源与目标。

## 实现与验收

独立的 [实验包](../../src/v101e/README.md) 只增加采样，未改变同步、回收、刷新与显示策略。主机在 /root/rap-build/v101e/build/run.80N7qX 重放成功。原版和实验版 framebuffer 编译各 140 条警告，去除位置后内容一致；GPU 对象 19 条警告。核验 Mach-O arm64 及 fence 符号，未链接完整内核。主机模拟 8 帧，正常裁剪、缩放、圆角和暗屏无误报，源变化和错误目标各命中预期帧及第 36 格，亮度变化和写锁各标记一次不确定。新测试 10/10，v101d 采集 4/4，原主机 10/10。没有真实 v101e 故障帧，未确认修复。

验收分两层。先同内核、同一设置列表和亮度测采样开销，再用外部录像和时钟标定比较 10 次相同滑动的缺块次数、每秒提交、复制用时及恢复和崩溃增量。每轮只改一个变量。若根因证据不足，保留原版，不作同步或缓存修改。当前 v101c 默认可写挂载与 SWBLOB 仍存在，不能直接试启动。需要单独验证无持久写入启动链及取得机主临时启动确认。
