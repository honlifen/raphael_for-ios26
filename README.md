# Redmi K20 Pro · iOS 26

[English](README.en.md) · [构建与测试](docs/BUILD.md) · [v101c 实验记录](docs/V101C.md) · [参与贡献](CONTRIBUTING.md)

这是 Redmi K20 Pro（raphael，SM8150 / Adreno 640）的实验性移植。v101c 曾在真机进入 SpringBoard。本文记录的是这台设备上的观察，其他设备及日用稳定性未经验证。

> **仅供研究。** 仓库不提供可刷写系统。v101c 菜单允许写入 UFS 和根卷，临时启动也可能改变 userdata。请勿在日用机试启动。

## 运行情况

| 功能 | 观察与限制 |
| --- | --- |
| 启动 | iOS 26.5.2（23F84），XNU 12377.121.6。首次启动有时超过 10 分钟或无法进入桌面 |
| 显示与触摸 | 1080 × 2340 面板，1125 × 2436 合成画布。可操作桌面，部分界面键盘卡顿 |
| GPU | HotMetal2 → metal2vulkan → Turnip。滑动时偶发矩形内容缺失，根因未确定 |
| Wi-Fi | 历史实验曾可用，依赖本机私有数据。公开检查器只验证文件布局及权限 |
| 单帧诊断 | [diag01](src/v101c-flicker-diag01/) 已离线回放，未在手机上采样 |

## 从哪里开始

从 [Linux 主机测试](docs/BUILD.md) 开始，无需连接设备。源码按启动路径组织。

1. [BootShim 与 EFI 检查](src/) → [UEFI 传输卷、设备树与菜单](platform/uefi/)
2. [XNU 和 Turnip 补丁](gpu/patches/) → [SWBLOB v2 元数据](platform/swblob/) → [Wi-Fi 布局检查](platform/wifi/)
3. [首次启动调查](docs/report/V101C-FIRSTBOOT-PERSISTENCE.md) · [GPU 闪烁调查](docs/report/GPU-FLICKER-20261225.md) · [诊断报告](docs/report/V101C-FLICKER-DIAG01-20261226.md)

原始代码按 [MIT](LICENSE) 发布。第三方材料见[来源和许可](NOTICE.md)。提交前请阅读[安全说明](SECURITY.md)。
