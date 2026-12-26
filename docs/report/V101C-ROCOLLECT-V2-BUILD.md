# rocollect v2：换 RAPHAEL DTB + boot v0（2026-12-25 19:05，仅主机侧）

## 0. 本次起因（16:30 实机结果回顾）
`fastboot boot rocollect.img`（v1）→ Sending/Booting OKAY 后 USB 断开，60s 内为 18d1:4ee7，
之后变 18d1:d00d（fastboot），无 UDC/LUN；v101c/userdata 未改，设备当时留在 fastboot。
之后（18:49 起）K70 主机 USB 总线上已完全看不到 K20（`/sys/bus/usb/devices` 空、fastboot 无设备），
本轮截至 19:05 **未再次连接设备、未刷机、未 fastboot boot、未改 dtbo**。

## 1. GitHub 调研（按铁律先查社区）
关键词：`raphael fastboot boot twrp ramdisk`、`"fastboot boot" returns to fastboot xiaomi`、
`custom initramfs "fastboot boot" qualcomm`、`raphael ios fastboot boot image`；
另用网页抓取核对。
命中且高度相关：
- **oosexgang/hakios-xnu-kernel#26** — "raphael-uefi.img fails on a stock dtbo partition:
  ABL aborts with ApplyOverlay: ufdt apply overlay failed (empty-dtbo workaround works)"
  https://github.com/oosexgang/hakios-xnu-kernel/issues/26
  - 症状：`fastboot boot` Booting OKAY → 约 3s 回 stock fastboot、黑屏、product 仍是 raphael；
    另有 Load Error（硬件键/崩溃重启后的 dirty ABL，先 `fastboot reboot-bootloader` 可恢复）。
  - 根因（读 `logfs` 分区）：ABL `ApplyOverlay: ufdt apply overlay failed / Error: Dtb overlay failed`，
    即 ABL 把 **stock dtbo 分区的 overlay** 合并到 boot 镜像内 DTB 失败，kernel 根本没起。
  - 绕法（对方实机验证）：`fastboot flash dtbo` 空镜像后 `fastboot boot` 成功进 UEFI/iOS；
    恢复 stock dtbo 才能回 Android；空 dtbo 会丢面板配置（对方 UEFI 用镜像内 DTB 自己配屏）。
- 其余命中（Magisk 冲突、其他机型 mainline initramfs、UniXNU-sheng 设备回 fastboot 的 issue 185/158、
  raphael 其他 fastboot 话题）与本次现象无直接可复用结论；未找到其他仓库有 rocollect 同类实现。

## 2. 本地对照证据（关键差异）
| 镜像 | header | kernel 段 | DTB | 结果 |
|---|---|---|---|---|
| v1 `rocollect.img`（16:30） | v1，带 recovery_dtbo 206,962B | TWRP gzip kernel 12,004,394B | TWRP 自带 **generic SM8150** DTB 447,130B（model "Qualcomm ... SM8150 v2 SoC", `qcom,board-id <0x0 0x0>`） | 回到 fastboot |
| `raphael-v101c-entry.img`（本机多次 fastboot boot 成功） | v0，无 recovery_dtbo | gzip kernel | **RAPHAEL** DTB 664,118B（model "RAPHAEL", `compatible qcom,sm8150-cdp...`, `qcom,board-id <0x28 0x0>`, sha256 `5cc6d2f1…34ae`） | 正常进 UEFI/菜单 |
- 说明：ABL 会把 stock dtbo overlay 应用到 boot 镜像内 DTB 上；v1 用的是通用 base DTB（board-id 0x0），
  与 stock dtbo overlay 不匹配 → ApplyOverlay 失败 → 回 bootloader fastboot（与 #26 同型）。
  entry 镜像的 RAPHAEL DTB 在本机可正常过 overlay（由反复成功启动证明）。**此为有证据的根因假设，logfs 尚未在本机读出确认。**
- 未采用 #26 的「清空 dtbo 分区」绕法：会改分区、需先备份 stock dtbo、且本机以 iOS 为主不依赖 Android；
  优先复用 entry 镜像已验证的 DTB 路径，不动任何分区。

## 3. v2 构建（`mk_boot_v2.py`，新增；v1 产物保留）
- 结构完全对齐 entry 镜像的被接受格式：
  - **boot header v0**（page 4096）；保留 TWRP 原 cmdline（含 `androidboot.console=ttyMSM0`、
    `androidboot.usbcontroller=a600000.dwc3`、`selinux=permissive`、`loop.max_part=7` 等）、
    os_version `0xc75d27fc`、kernel_addr `0x8000`、ramdisk_addr `0x1000000`、tags `0x100`；
  - kernel 段 = TWRP 的 gzip kernel stream 12,004,394B（在 gzip 流末尾截断，去掉旧的 generic DTB）
    + `flash/v101c/raphael-v101c-entry.img` 的 **RAPHAEL DTB 664,118B**（`5cc6d2f1…34ae`，与 entry 镜像内逐字节一致）
    = 12,668,512B；
  - ramdisk 段 = 原 `out/initramfs.cpio.gz` 6,985B（init 15,064B 不变：`/init` + 6 目录）；
  - 无 recovery_dtbo、无 second、无尾部；header id 按 v0 约定重算。
- 产物：`out/rocollect_v2.img` = **12,681,216 B**，sha256 `e53fdc48c421b6bcfa18e6a951bd5ea012ca67f5e7ea61671ea4e787c9ea2b83`。
- 脚本：`mk_boot_v2.py` sha256 `be4c2eef69dde7aecd09601bf417fb36f53b75a1de537f99865cebbf6e6851f5`。

## 4. 静态校验（全部通过）
- `ANDROID!` magic；page_size 4096；header_version 0；second_size 0；kernel_size 12,668,512；ramdisk_size 6,985。
- kernel 段 gzip 完整（eof=True），解压原始 Image 30,705,680B；尾随 664,118B 为 FDT，
  sha256 = `5cc6d2f1b7fcd10ab8e36a31659be09cf349c1fdf6e6122d25f6eee243d334ae`；FDT total = 664,118，magic `d00dfeed`。
- ramdisk gzip 完整（eof=True），解压 newc 18,792B，magic `070701`，sha256 同 v1 `ecabaa75…41f9e`。
- 镜像尾部为 4096 对齐补零；无多余字节。
- `out/SHA256SUMS` 重新生成（v1 源与产物 hash 与原表逐一相同；新增 mk_boot_v2.py 与 rocollect_v2.img）。

## 5. 下一步（待设备重新连接；本轮未做任何设备操作）
1. 把 K20 Pro 连到 K70 主机并进 bootloader fastboot；核对 `fastboot devices`=<redacted>、`product`=raphael、`unlocked`=yes。
2. 先 `fastboot reboot-bootloader`（#26 的 dirty ABL quirk），再 **仅**
   `fastboot boot /sdcard/Music/raphael26/rocollect/out/rocollect_v2.img`；不 flash 任何分区。
3. 看主机是否出现 18d1:d00d 的 UMS（class 08）与两个 LUN（28GiB + devsha.txt 4096B）。
   若仍回 fastboot：先考虑读 `logfs` 确认 ABL 日志（需找到本机读取通道）；
   备选才是「备份 stock dtbo 后清空 dtbo」的 #26 绕法（改分区，需另行明确同意与恢复方案）。
4. 成功后按 V101C-ROCOLLECT-FINAL-AUDIT §6 采集/双端 sha/封存，再回 v101c 菜单。
