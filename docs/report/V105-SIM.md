# v105 SIM 读卡准备记录 · 2026-12-26

基线为 v103 Probe D1 临时内核和 v101c 用户态，机主确认当前空卡槽。实机只读核对启动缓存 635 项，存在 wland，未注册 cellulard 和 cellprobe。两份 MCFG 索引和两个蜂窝日志均返回 ENOENT。设备上的 modem.mdt、wland、cellulard、qmicli 和 launchd.plist 与本地 v101_overlay 一致，启动层标记与 v101c 匹配。当前只能确认软件缺项。

## 调研

- 查阅 [raphael RADIO](https://github.com/saurora37/IOS-26-Hot-raphael/blob/34eb23257b120e06bb723cc3fd88fa85c042d5ab/docs/RADIO.md)、[合并脚本](https://github.com/saurora37/IOS-26-Hot-raphael/blob/34eb23257b120e06bb723cc3fd88fa85c042d5ab/tools/mk_camera_radio_merge.py) 与 cellular 两份补丁。关键词包括 SIM、UIM、mbn_hw.dig、qmicli、cellulard、MCFG。此分支无公开 Issue、PR、fork，未启用 Discussions。对方 shim-340 记录了 slot 2 ready 及 LTE 注册，尚无通话和数据验证。
- [上游 d2de41c](https://github.com/saurora37/IOS-26-Hot/commit/d2de41c98d522c3ea7dcc85e9c0f7f7b23645f8e) 为 qmicli 增加等待 QRTR/UIM 的循环。用 [cellular-userland-1](https://github.com/saurora37/IOS-26-Hot/releases/tag/cellular-userland-1) 发布哈希核对，原 cellulard 匹配，原 qmicli 同尺寸但不同哈希且使用说明没有 --wait。后续 df29943 的仓库补丁未获同等实机验证，未引入。iDroid [PR 4952](https://github.com/tiann/iDroid/pull/4952/files) 依赖 Android 订阅接口，不适用于本机原生 QRTR。
- [原厂版本 V12.5.6.0.RFKCNXM 的固件归档](https://github.com/XiaomiFirmwareUpdaterReleases/firmware_xiaomi_raphael/releases/tag/stable-09.11.2021) 中 NON-HLOS 的 modem.mdt 与实机一致。用 mcopy 取完整 modem_pr，195 文件共 8422575 字节，包含原厂空 oem_hw.txt。与对方 194 文件不同，未自行删减。原厂两个 mbn 列表含通用占位路径，不能按行数断言所有运营商均受支持。

## 实现和边界

本地私有工作目录 /root/rap-build/sim105 保存原始读回、固件、sim.simg、rollback.simg 和 SHA256SUMS，不提交。执行项目 src/v105-sim/build.py 生成两个 SWBLOB v2 稀疏包。适用已确认的 v101c 用户态，起始块 0x800000，前段 DONT_CARE。保留现有文件权限与属主，使用内核父目录创建逻辑，无目录条目。195 份 MCFG 在前，更新 qmicli，最后更新 launchd 缓存。只增加两个任务，原 Wi-Fi、蓝牙和相机配置不改。cellulard 管理无线电，探测仅开机运行 qmicli --wait 120 一次，不强制 --online。未开启数据会话或发起通话。

主机测试使用 python3 -B -m unittest discover -s src/v105-sim -v。另用 merge_userdata.blob_of 和 v2 字段逐个复核，旧 parse_swblob 仅接受 v1。安装包不修改 boot 或 modem 分区。回退包恢复旧工具及启动缓存，保留新增 MCFG 和日志，无删除语义。稀疏写入 userdata 仍有数据风险。

设备安装前核对唯一 raphael、解锁状态、供电及包 SHA256，不擦除。重启后在私有目录运行 verify_live.py HOST --full 检查层标记、文件和有限状态字段。空卡只能测试服务，qrtr_connected 不能独立证明 UIM 可用。插卡后分别核对 sim_present、app_state、reg_state。一次性日志可能是上次启动的，结合本次启动日志与时间核实。

## 插卡安装记录

机主确认已经插卡并授权安装。Fastboot 核对唯一 raphael、已解锁、电池 3926 mV、battery-soc-ok yes。实际刷写的是 sim.simg，控制端读回 SHA256 与 images.log 一致。Sending/Writing/Rebooting 返回 OKAY，Fastboot 提示稀疏包跳过 AVB footer。未刷 boot，未擦除分区。

首次进桌面，机主看到状态栏有信号，Wi-Fi 设置开关呈灰色。热点没有关联客户端，USB 主机模式只枚举到根集线器。未取得设备内部的应用标记和 QMI 状态，不能只凭信号图标判定 SIM ready 或 registered。需检查 wland.log.prev、wland.log 的 WLFW bring-up、radio start 和热点关联阶段，结合本次 cellulard 记录。没有重刷或回退。

## 插卡复验通过

保留 SIM 及同一菜单项重启一次，Wi-Fi 和信号同时恢复。安装标记及 197 个文件全部通过实机回读。开机单次探测时仍在搜网，cellulard 随后记录卡槽 1 ready、LTE registered、4/4。详见 report/v105-sim/hardware.txt。首启 Wi-Fi 灰色原因未定，不把重启恢复视为根因修复。未测移动数据、短信、电话。
