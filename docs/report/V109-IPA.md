# v109 · Raphael IPA 固件布局检查

基线为 v101e-d1，v105 蜂窝环境，v108 已恢复原 qmicli。本轮只在控制端运行。手机未加载 IPA 固件。

## 上游对照

在 GitHub 的仓库、提交、Issues、PR、分支中搜索 sm8150、ipa_fws、ipa_uc、PIL。ios-vayu 的 Discussions 返回 410。未找到可直接验证此 iOS 内核的同机加载补丁。

- [小米 SM8150 设备树](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/blob/raphael-p-oss/arch/arm64/boot/dts/qcom/sm8150.dtsi#L3660) 选择 PAS 15。D1 源树附带的 Android DTB 中 memory-region 指向 no-map 的 0x98f00000 起始 64 KiB。UEFI 的 PIL_REGION 包含该段。Android DTB 与运行时 XNU 内存图须分开验证。
- [小米 IPA 驱动](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/blob/raphael-p-oss/drivers/platform/msm/ipa/ipa_v3/ipa.c#L5042) 先连接 SMMU、持有 active client，再由 ipa3_pil_load_ipa_fws 获取 ipa_fws 子系统，成功后进入 ipa3_post_init。[PIL](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/blob/raphael-p-oss/drivers/soc/qcom/peripheral-loader.c#L677) 使用 bit 27 和物理偏移重定位。
- [一加 SM8150 的修改](https://github.com/paranoidsp/linux-sm8150-oneplus/commit/27fbeeade0414a36de4fcc2e04ce3bd538166335) 记录了基带等待 AP 认证 GSI 固件的现象。可参考启动顺序，不能复制 0x98b00000 地址。未据此推定本机已验证。
- [Raphael vendor](https://github.com/TheMuppets/proprietary_vendor_xiaomi_raphael/tree/0eed125c12e74addd2e116d5c7f5ba33295ca293/proprietary/vendor/firmware) 两份 ELF 的 MDT 均与头表和元数据段拼接结果一致。架构为 [Hexagon 164](https://github.com/llvm/llvm-project/blob/8dab03d70045b30b04619e89fdccbbf20a734eee/llvm/include/llvm/BinaryFormat/ELF.def)。初始测试错误采用 ARM64，已修正并加反例。

## 复验

在 raphael26 执行以下命令，固件保留在私有目录。

    python3 -B -m unittest discover -s src/v109 -v
    python3 -B src/v109/ipa_layout.py /root/rap-build/v101e-d1/uefi/Platforms/SurfaceDuo1Pkg/Device/xiaomi-raphael/DeviceTreeBlob/Android/android-raphael.dtb /root/rap-build/sim105/research

4 个测试通过。report/v109/ipa-layout.json 记录 3 段的占用范围 0x61c0，按 4 KiB 上取整为 0x7000。64 KiB 哈希只用于离线复验。未发现给 ipa_uc 单独指定的加载节点，禁止在本实验中把它叠加到相同地址。工具不生成刷机文件。

下一步核实运行时保留区、IPA SMMU 和电源状态。只有在原生 PAS 认证、GSI 及基带握手完成后才考虑 IMS DCM 与数据会话。签名接受情况、VoLTE、移动数据均未实机验证。
