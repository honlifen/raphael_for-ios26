# v102 GPU Flip 启动花屏调查

## 设备证据

机主反馈，临时启动第 2 项后、桌面出现前大面积规则条纹。重启选原第 3 项 D1 后可以进入桌面。故障当次没有取得 DIAG 或 KLOG，无法证明实际写过哪些寄存器，也无法判定是否崩溃。暂停第 2 项，保留 D1。设备照片未复制到仓库。

第 1 项 GPU Copy 与第 2 项 GPU Flip 共用低地址双缓冲和 D1 延迟。第 1 项两段有效记录每秒完成 40.45 和 38.25 次复制，应用侧交换计数和 GPU 提交增量分别为 407/407 与 341/341。首轮末批每次复制平均 2.092 ms。60 Hz 回调不代表有 60 个新画面。卡顿与启动花屏分开处理。

## GitHub 对照

在[前期检索](V101E-GITHUB-PACING.md)基础上补查 raphael、GPUFLIP、VIG0、4352、4320、stride、DPU stripes、holdflush 及 scanout。saurora37/IOS-26-Hot-raphael 的 Issues、PR 和 Forks 接口本次为空，Discussions 返回 410，部分搜索返回 422。没有确认到适用于此版的现成花屏修复。

- [同机 iOS 26 的 0361](https://github.com/saurora37/IOS-26-Hot-raphael/blob/main/docs/GPU-0361.md) 报告 300 次提交、14 次丢弃，使用 4352 字节行距。没有同场景滑动长测。该记录不足以判断我们的面板显示。
- [同机 iOS 18 源码](https://github.com/WuLiao-office/k20pro-ios18/blob/3717e8d3b09595716ad5008b5257f8b4eb024000/xnu/patches-11215/sweet_scanout.c#L699-L706) 使用原管线先试一次刷新，检查清零和 SMMU 故障。单管线时请求 VIG0 和 CTL；[多管线时按实际路由选择](https://github.com/WuLiao-office/k20pro-ios18/blob/3717e8d3b09595716ad5008b5257f8b4eb024000/xnu/patches-11215/sweet_scanout.c#L899-L946)。[忙时拒绝覆盖](https://github.com/WuLiao-office/k20pro-ios18/commit/7d8be9662ccd8f41436e30e4e009c32d5669bd05)与[拒绝计数](https://github.com/WuLiao-office/k20pro-ios18/commit/181f1aaa912dd9dc46020f684b452e0d4b258db8)可参考。该实现有独立 SMMU、缩放及混合器配置，不能直接移植寄存器常量。

## 原版驱动回放

在空目录运行以下命令，输入为修正版 03e323c 的打补丁结果。

```bash
python3 -B /sdcard/Music/raphael26/src/v102-audit/replay.py /root/rap-build/v102/check.5hY060/bsd/dev/sweet_gpu.c
```

[六项回放结果](../../report/v102/stripe-replay.log)使用实际函数和模拟寄存器。断言用于复现旧行为，测试通过仅代表复现成功。

- copy 不触碰显示寄存器。idle 单 VIG0 模式下，panel_flip_set_locked 固定提交 0x3，连同 VIG1 一起请求刷新。未证实该掩码必然导致异常。
- busy 在首次提交前注入 VIG0 忙，panel_busy_locked 因软件尚无 pending 而跳过读取，随后写入行距、地址和刷新命令。cancel 和 timeout 则在未确认完成时再次写这三项，回退是否生效无法确认。
- stale 模拟控制器清零但保留 4320 行距。驱动记为完成一次，而软件期望 4352。若以 4320 步进读取 4352 的图像，每行偏差 32 字节，即 8 个 BGRA 像素。该注入用于验证观测盲区，不能据照片认定发生了此故障。
- SweetFramebuffer.cpp 的 case 15 确有 4320 写入，但受 sweetfb_kick 非零门控，当前菜单为 0，没有证据支持它每帧覆盖行距。

## 下一步

保留正常 Copy 启动。诊断从桌面后显式启用，先记录活动管线路由、原地址、行距和 FLUSH；只在空闲时测试原画面刷新，不切换源。异常立即保持 Copy。后续独立实验先用原行距的已知缓冲区仅切地址，再单独验证行距改变。提交、刷新清零、寄存器读回和用户看到的图像分别记账。回退完成前禁止重用可能在扫描的槽。未验证前不把原第 2 项用作启动默认项。
