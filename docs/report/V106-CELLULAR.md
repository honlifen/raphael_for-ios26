# v106–108 试拨与蜂窝记录（2026-12-26）

## v106 软重启

v105、D1、插卡 LTE。采集在控制端执行，设备无诊断守护进程。系统日志按 uptime、电话日志按本地时钟分别记录，不保存号码和地址。

- 首轮历史呼叫的结束码为 21，早期内核环已覆盖，无法追溯首次崩溃原因。
- 19:14:16.520 手动呼出，19:14:47.805 结束码 21。22 次 GPU 分配失败，崩溃计数仍为 4。
- 19:15:38.205 手动呼出，uptime 937.989–938.566 内新增 93 次 GPU 分配失败。938.703 backboardd SIGABRT，938.925 输出 reason ns 13 code 4，Metal failed to build render pipeline。GPU recoveries 不变。按崩溃 PID 过滤，最后两项是纹理 OutOfMemory(Device)。本次结束码仍为 21，19:16:12.776。未确认具体失败的着色器、堆碎片或显存泄漏。不能把 21 解释成被叫拒接，见 [QMI 枚举](https://github.com/linux-mobile-broadband/libqmi/blob/main/src/libqmi-glib/qmi-enums-voice.h#L526)。
- [iDroid #472](https://github.com/tiann/iDroid/issues/472) 的 TwoPlaneBlend 未出现在本轮日志。[一加平板 PR 308](https://github.com/yzddmr6/onepluspad-2pro-macos/pull/308/files) 关闭未合并，建议在内存不足时回收再重试。本项目 NativeBridgeMetalFrontend 已在纹理创建失败时清理纹理池并重试一次。
- 使用 [raphael 342ai](https://github.com/saurora37/IOS-26-Hot-raphael/blob/34eb23257b120e06bb723cc3fd88fa85c042d5ab/README.md#L34) 已验证的进程列表机制，按 [HotMetal2 listed](https://github.com/saurora37/IOS-26-Hot/blob/35211cb1c8b01a3903a8bba8b005c6a2a7aa506b/phone/metal2/HotMetal2.mm#L156) 缩小范围，仅新增 -iconservicesagent。之前该服务占用 60080 KiB，未修改其他客户端。实际配置回读 sha256 faebb9b6b3184705afefc9ceb1db44eab7de63bbe5ca19c824ddf42be00e44d7。重启后须确认客户端消失、图标正常、SIM 和 Wi-Fi 可用。未通过试拨验证。
- 原始文件在控制端私有目录 /root/rap-build/cell106/original.clients。回退在工程根执行 python3 -B src/v106/clients.py HOST /root/rap-build/cell106/original.clients --rollback，重启后生效。该回退独立于 v105。采集执行 python3 -B src/v106/monitor.py HOST NEW_PRIVATE_JSONL --seconds 200。只由机主手动试拨，复现一次即停止试拨。

## v107 移动数据

[小米设备树](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/blob/raphael-p-oss/arch/arm64/boot/dts/qcom/sm8150.dtsi#L3562) 和 [IPA 4.1 客户端表](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/blob/raphael-p-oss/drivers/platform/msm/ipa/ipa_v3/ipa_utils.c#L1684) 确认 TX EP2/ch3，RX EP11/ch6，AP 和 uC 流 ID 0x520、0x522。复用 [vayu QMAP](https://github.com/telegdyd/ios-vayu/blob/85e79278fd5a47598a3ab3fc67f373d87a5641c0/xnu/files/bsd/sys/vayu_cell_qmap.h) 提供 IPv4 收发封装，固定依赖提交，bash src/v107/check.sh 测试通过。仅支持协商后的 QMAP v1。尚未接入设备。当前 NON-HLOS 与本地工作树未找到可直接加载的对应 IPA 固件。[同机型 Linux](https://github.com/trcrsired/raphael-logs/commit/1fbd164ef70d41aeca7cad7a11ff40291de963c9) 使用 ipa_fws.mbn 和 ipa_uc.mbn。保留 WDS 关闭，先验证 GSI、SMMU、IPA 固件握手和 DPM/WDA 再绑定 mux、接入 pdp_ip。不能直接照搬 Pixel 地址。

## v108 语音

参考 [libqmi IMSA](https://github.com/linux-mobile-broadband/libqmi/blob/main/data/qmi-service-imsa.json) 及 [Pixel 5 pdcread](https://github.com/DenialOfGravity/ios27-redfin/blob/d38be5eeca76d576cba74ebb2f1a327e188f6122/phone/tools/pdcread.c)。现有 imsv 表示支持。新增工具通过本地 QRTR 查询 IMSA 0x20 和 0x21，仅返回 0x46 时为本客户端绑定主订阅。缺失字段为 -1。未改变无线电模式和配置。编译及解析测试通过，未装机。下一步验证 IMSA 注册和 voice service，确认后再适配 IMS DCM 与双向语音路由。未验证移动数据、语音接通或双向声音。

## v106 重启后复核

机主确认图标正常、有信号。uptime 162.345 秒，D1，v105 标记正确，规则与备份派生值完全匹配。MTL 日志有 3 个 iconservicesagent 排除记录，实时客户端不含它。LTE registered 4/4、Wi-Fi link_up、CallKit providerDidBegin。启动后已有 6 次 analyticsd SIGSEGV。

控制端首段观察 170.746–245.100 秒，第二段 268.957–309.412 秒，期间有采样缺口。两段均未记录新呼叫，也没有 GPU 分配失败。首段最高采样用量 883/1008 MiB。199.667 秒 SWEET GPU v2 fence wait，fence 1901、done 1892、SMMU FSR 2、FSYNR0 0x10003。199.668 秒 soft reset + CP init 返回 0。211.501 秒 SpringBoard SIGSEGV，ns 2 code 0xb 无原因文本。不能从时序断定两者因果。MTL 追加日志中 DeviceLost 匹配行增加 49，不等同于 49 次复位。第二段崩溃总数 7，GPU 恢复总数 1。未验证拨号、IMS 注册或通话。

实机 GET 读回 /System/Library/Extensions/HotMetal2.bundle/libvulkan_freedreno.dylib，与 v101_overlay 逐字节一致。长度 17276784，SHA1 1b31f815e9fe7948be0e07e0ba8280534df9dd79，匹配 [turnip-fix-10](https://github.com/saurora37/IOS-26-Hot-raphael/blob/main/docs/GPU.md#L22)。这是磁盘文件证据。GitHub 按 fence wait、SMMU、SpringBoard SIGSEGV 检索无确证匹配，部分提交检索返回 403。未替换驱动。采集工具修订后记录非地址故障字段及恢复状态，DIAG 超时重试上限两次。IMSA 新增三种模拟传输回放，报告中 registration=2 和 voice=2 为模拟值。

## v106 第四次试拨

机主看到呼叫失败。19:37:47.671 originating 时 LTE 注册 4/4，19:38:15.764 变为 searching、rat=none、0/4。19:38:21.929 基带返回 end_reason=21（QMI VOICE NO_SERVICE），未见 alerting 或 conversation。19:38:22.476 恢复 LTE 注册 4/4。uptime 330.618 至 411.255 秒崩溃计数保持 6，GPU 恢复保持 0，分配失败由 0 增至 3。尚不能由此判断 IMS 注册或 CSFB 是否发起。暂停重复试拨，下一步核对 IMSA。

## v108 分时采样待启动

四分钟记录最终 uptime 570.457 秒，崩溃 6、GPU 分配失败 3、恢复 0。历史 cellprobe.log 部分 servers_seen 同时有 0x21 和 0x12。参考 [redfin imsa_ask](https://github.com/DenialOfGravity/ios27-redfin/blob/d38be5eeca76d576cba74ebb2f1a327e188f6122/xnu/src/bsd/dev/sweet_ims.c#L240)，[OpenWrt PR 248](https://github.com/akbar-npj/msm8916-openwrt/pull/248/files) 和 libqmi IMSA。未移植 DCM 或更改 MCFG。check.sh 的 TLV 和五组模拟测试通过。核对 raphael D1、v105 stamp、唯一 cellprobe job 及原文件后临时替换 qmicli，实机回读 68304 字节，SHA256 15bf39b0258b1911eeb451425606fee1ed2033180e6d90fd543113871c8d2a99。启动后最多十次查询，日志查看新增 IMSA t_ms 行。尚未运行。取证后控制端执行 python3 -B /root/rap-build/cell106/swap108.py HOST restore 恢复并回读。

## v108 实机与回退

首组 3.274 秒注册状态 0，13.727 秒查询失败，无法定位 Wi-Fi 灰色原因。第二组 3.421 至 93.915 秒共 10 次，reg_rc=0 registration=0 voice_rc=0 voice=-1。IMSA 未注册，语音字段缺失。LTE registered 4/4，imsv=1，data=0。当前内核日志 23.514 秒 GLINK/QRTR up，25.075 秒 0x21 和 0x12 出现，31.195 秒 WLFW mission mode，32.957 秒 en0 live。wland.log 和 .prev 均 ERR 2。执行 swap108.py restore 后再次 check，原版 108192 字节与备份完全一致。

[Redfin IMS](https://github.com/DenialOfGravity/ios27-redfin/blob/d38be5eeca76d576cba74ebb2f1a327e188f6122/xnu/src/bsd/dev/sweet_ims.c) 先准备 IPA，后启动 IMS DCM 和 WDS。未验证本机是否发起 DCM 请求。找到 [raphael vendor](https://github.com/TheMuppets/proprietary_vendor_xiaomi_raphael/tree/0eed125c12e74addd2e116d5c7f5ba33295ca293/proprietary/vendor/firmware) 的 ipa_fws.elf 和 ipa_uc.elf，私有目录离线验证所有 8 个分段与对应 ELF 一致。未验证与本机基带版本、签名及加载器兼容性。未写入固件、未启用数据会话。下一步对照 SM8150 PIL 内存保留与认证路径。
