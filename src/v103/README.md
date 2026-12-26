# v103 · Raphael 显示寄存器分步诊断

基线为 XNU 12377.121.6、v102 03e323c。0404 排在 0338、0402、0403 后面。移除启动时自动翻帧和原来的连续翻帧逻辑。目标是缩小花屏发生范围，不能用该版测连续翻帧性能。

## 证据与适配

[原机现象和 v102 回放](../../docs/report/V102-STRIPES.md)记录了第 2 项进入桌面前花屏、第 3 项恢复。继续检索 sweetfb_holdflush、fbmode、sweet_scanout、scanout tear。GitHub Issues、PR 搜索没有匹配的直接修复，iOS 18 仓库的 Discussions 接口返回 410，另查了 2924000690-bit 的 fork。

- [iOS 18 的单管线检查](https://github.com/WuLiao-office/k20pro-ios18/blob/3717e8d3b09595716ad5008b5257f8b4eb024000/xnu/patches-11215/sweet_scanout.c#L699-L706)先刷新原画面。[保守刷新策略](https://github.com/WuLiao-office/k20pro-ios18/commit/7d8be9662ccd8f41436e30e4e009c32d5669bd05)在请求仍未完成时拒绝覆盖。这里采用 VIG0 和 CTL 的刷新位，只允许 VIG0 已路由且 VIG1 未路由、面板格式和原画面布局都匹配的情况。未迁移 SMMU、混合器或 QSEED 配置。不同机型或布局必须重新核对。
- [TE 对齐试验](https://github.com/WuLiao-office/k20pro-ios18/commit/5761cab7af59d28227336f74270ba886c64283f3)修改面板自刷新，针对滑动中的撕裂。本机启动条纹没有同类证据，本版不动 TE、DSI 或频率。

## 操作与限制

第 1 项 GPU Copy 是对照。第 2 项 GPU Probe 也走复制，仅此项允许探测。第 3、4 项保留 quiet D1 和 CPU。禁用自动选择。试机必须先确认机主同意且唯一解锁目标为 raphael，只临时启动。先由机主确认已到桌面、画面正常且亮屏，再由控制端核对 DIAG 中 sweetfb_gpuflip=3、1080x2340、Direct、GPU 和无异常。内核要求至少 1800 个回调、30 次复制等，不能自动识别桌面。

每次只用已有诊断连接发送一条命令，观察完整 R103 日志和屏幕。收到命令返回 0 仅代表已排队。每步必须看到对应 restored、无 stop、无异常并确认画面正常后才考虑下一步，禁止自动串行执行。

| 命令 | 操作 |
|---|---|
| `CMD fbmode rpcheck` | 刷新原管线，保持地址和 4320 行距 |
| `CMD fbmode rpaddr` | 将静态快照复制到槽 0，保持 4320，仅切地址，随后恢复 |
| `CMD fbmode rppitch` | 对同一槽采用 4352 行距并清零行尾填充，切换后恢复 |

行距测试与地址测试相比增加了行距改变，每步从原始画面开始。检查清零、源地址、行距、路由和格式。恢复后再检查两个回调才释放槽 0。待处理期间新 GPU 提交只用槽 1。控制器若持续忙则保留槽，等空闲后再尝试恢复；路由变动或恢复读回不一致可能需要人工重启。寄存器读回不能证明屏幕像素正确。花屏、黑屏、恢复超时、GPU 恢复或进程崩溃均停止测试，重启回原 D1。临时测试前不修改 boot 或 userdata。

## 本地复验

从空目录执行，编译数据库只使用可信的本地副本。

```bash
RAPHAEL_AUDIT=/root/rap-build/gpu-audit python3 -B /sdcard/Music/raphael26/src/v103/check.py
```

[编译及模拟测试](../../report/v103/host.log)、[补丁顺序](../../report/v103/chain.log)、[菜单](../../report/v103/menu.log)。模拟使用实际 C 状态机及虚拟寄存器，覆盖无命令、乱序、启动门槛、忙、双管线拒绝、未完成 fence、复制边界、行距异常和恢复失败。未模拟真实总线、面板锁存或触摸。最终镜像必须另行完成链接、内核校验、FAT 读回、UEFI 重建、CRC 和损坏用例检查。
