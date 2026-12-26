> 注：本文件是第一版。最后一轮审计（16:25）修订了 hash/devsha文件/PARTNAME/回查等，**以 [V101C-ROCOLLECT-FINAL-AUDIT.md] 为准**。

# v101c 只读采集 boot：主机侧构建 / 审计 / 模拟测试（2026-12-25 16:10，未接触设备）

## 0. 预检报告严重错误修正
原 `V101C-READONLY-PREFLIGHT.md` 的 `bs=4M count=7168 iflag=fullblock,count_bytes` **错误**：
GNU dd 的 `count_bytes` 会把 count 当字节 -> 只读 7168 字节。已改：
`dd ... bs=4M count=7168 iflag=fullblock`（4MiB×7168=30,064,771,072）或自写定长 read。
（本文件所用采集器的 `read_exact_at` 即自写定长，不使用 dd。）

## 1. 交付物（目录 /sdcard/Music/raphael26/rocollect）
| 文件 | bytes | SHA256 |
|---|---:|---|
| out/rocollect.img （boot） | 43,094,016 | `3f04e5778e046faf06acb87054f67228d7399bb50b20cfec331ee2c47af00984` |
| out/init （freestanding aarch64 ELF） | 15,064 | `f4852d70b59053cfaa8b682ff711384d867470ec7ae528fbc00464a276fc6b33` |
| out/initramfs.cpio.gz | 6,032 | `1a7a98d1b428cb172792c95988eb03a7f6fe65c32f7068e2654b58abba53da66` |
| src/init.c | — | `a7c0b7d26e7df7dc4235028230d9962e5f610f037a6da95bb3b4588860544d84` |
| src/sha256.c / .h | — | `9f3bf8a8…eb09` / `f67ba56e…b4b4c4b` |
| mk_initramfs.py / mk_boot.py | — | `8071c703…` / `98e4af96…` |
| host_collect.py / abc_diff.py / sim_test.py / sha256_test.c | — | 见 out/SHA256SUMS |
全部 sha 见 `rocollect/out/SHA256SUMS`。

## 2. 构建方式
- 复用 **TWRP 3.7.1_12-1-raphael.img 的 kernel**（原样：gzip 12,451,524 B；该 image 官方 sha 与 dl.twrp.me 一致）+ 它的 recovery_dtbo 206,962B。
  未用 TWRP 的 ramdisk/用户态（全部丢掉）。新 ramdisk=自写 initramfs（gzip 6,032B）。
- `mk_boot.py`: Android boot v1, page 4096：copy 原 header（km/ramdisk 地址/cmdline/os_version 全原样），
  改 ramdisk_size=6032、recovery_dtbo_offset=12464128；重排 kernel→ramdisk→recovery_dtbo→原尾部。
  原 cmdline 保持不动（只有 androidboot.../selinux=permissive 等，无写入）。
- 新 initramfs = 6 个目录(., dev, proc, sys, tmp, config) + 只有 `/init` 的 15,064B aarch64 ELF（`-nostdlib -static`，无动态库，无任何 libc）。
  无 Android init / init.rc / fs_mgr / vold / recovery.fstab / qcom_decrypt / TWRP 程序 → 原 TWRP 的那套危险点都不存在。
- 解析自检：unpack_bootv2 读出 kernel_size 12451524, ramdisk_size 6032, header_version 1, 无 second;
  gzip 解压 ramdisk 为 newc 15176B,含 `init`(0755) 和 dirs。

## 3. init 逻辑（src/init.c）
1) 只 mount proc / sysfs（/dev 目录是 initramfs 自带）。
   **注意 TWRP kernel `CONFIG_DEVTMPFS is not set`** → 必须自己 mknod:
   /dev/console (5,1) ch open 01600; 由 /proc/partitions 拿 major/minor 后 mknod userdata 节点；
   mknod /dev/loop-control (10,237)；loopN (7,N) 后续 mknod。
2) 找分区：解析 /proc/partitions，取 blocks*1024 == 0x1BC97FB000 == 119,344,705,536 的那项；
   open 它的 node 用 **O_RDONLY|O_DIRECT**（只读），`ioctl(BLKROSET,1)` 设只读（早于任何读），
   `ioctl(BLKGETSIZE64)` 必须 == 0x1BC97FB000（不符 fail）。
3) 读 offset0 4096 字节 -> 校验 HFSX: [1024] = 'HX' (0x4858)，be32 @1024+40 = 4096，
   be32 @1024+44 = 7340032；product == 30,064,771,072。（与 v31j 的 header 实测一致）
4) 设备端 SHA-256：自写 SHA（已用 abc/空 向量校验），用 1MiB aligned buffer 读 **只** [0,30064771072)，
   任何 read 返回 0/少于请求 -> `fail("short read")`，**绝不补零**；输出
   `ROCOLLECT: devsha256=<64 hex>\n` 到 console，并写 /tmp/devsha.txt (RAM) 供第二 LUN。
5) loop: LOOP_CTL_GET_FREE -> /dev/loopN -> LOOP_SET_FD(同一个只读 fd) -> LOOP_SET_STATUS64
   (lo_sizelimit=30064771072, lo_flags=LO_FLAGS_READ_ONLY=1)。→ 给主机的是**恰好 28GiB 只读块设备**，
   不能读到 28GiB 之后。
6) USB configfs mass_storage (at /config, 因为 /sys 不可 mkdir):
   usb_gadget/g1 → idVendor 0x18d1 / idProduct 0xd00d / strings “rocollect” / configs/c.1 /
   functions/mass_storage.0 → lun.0 file=looppath, ro=1, removable=1, nofua=1;
   lun.1 (if mkdir 成功) file=/tmp/devsha.txt ro=1 → 小只读盘带设备端 sha 文本;
   symlink c.1/mass_storage.0 → functions/mass_storage.0; 写 UDC 名（/sys/class/udc 第1项）→
   print `ROCOLLECT: READY`; 之后只 sleep。
   数据流只走 mass_storage block；日志走 /dev/console，不混在 UMS 数据里。

## 4. boot 启动链的写盘审计
- 我们 ramdisk: 无 Android init / fs_mgr / vold / TWRP / recovery.fstab / decrypt / fstab / fsck / 无 swapon 调用。
- 仅 mount: proc, sysfs, configfs（全内存虚拟 fs，不落块设备）。除 mknod (RAM inode) 外无其它文件系统写。
- 读取的是 O_RDONLY|O_DIRECT；BLKROSET 只是内核块设备 ro flag（不写盘）；loop 是 RO；
  mass_storage lun.0 ro=1，lun.1 ro=1。
- TWRP kernel config 检查： `CONFIG_BLK_DEV_INITRD=y`, `CONFIG_RD_GZIP=y`, `CONFIG_CONFIGFS_FS=y`,
  `CONFIG_USB_CONFIGFS=y`, `CONFIG_USB_CONFIGFS_MASS_STORAGE=y`, `CONFIG_BLK_DEV_LOOP=y`；
  `CONFIG_DEVTMPFS is not set`（已按此改）；`CONFIG_SWAP=y` 仅编译可用——我们不调用 swapon，无 swap；
  `CONFIG_PSTORE(y, RAM)` 只走内存 ramoops（不写用户块设备；内核本身可能记录 panic 到 RAM）；
  no EXT4 write 等。
- 没有调用任何修改 userdata元数据的 ioctl（如 BLKDISCARD）——init 无这些调用。
- 残余风险（诚实）: 内核仍会正常读分区表/UFS 探测（只读）；`fastboot boot` 本身可能改 bootloader 状态而非分区（未 flash）；
  pstore 到 ramoops（内存）不 surviving；未证明 100%，以实测读回 sha 双端一致为准。
- 未改 v101c、未 fastboot boot、未 flash、未连接设备。

## 5. 主机模拟测试（已跑；report/V101C-ROCOLLECT-SIM-RESULTS.txt）
- 常数: 4096*7340032 == 30064771072 == READ bytes; 0x1BC97FB000 == 119,344,705,536。
- 4MiB scale mockblock (1024 blk; HFSX header + deterministic bytes):
  read_exact 只读 [0,LIMIT) 一次覆盖，sha == hashlib sha -> PASS。
- 截断1 byte → ShortRead → PASS；超过 limit → ShortRead → PASS（拒绝越界）。
- O_RDONLY 上 os.write 失败 (EBADF) -> PASS；读前后 file sha 不变 -> PASS（无写）。
- sha256_test: "abc"→ba7816bf…，“”→e3b0c44… == 标准向量 -> PASS。
- 说明：缩小规模为 4MiB 验证逻辑，真实常数用算术单独验证；测试也覆盖 short read/无补零/只读边界。

## 6. 后续操作方案（等用户明确批准才做，本轮不动设备）
1. 主机侧: `fastboot devices` → <redacted>; `getvar product` == raphael; record; `fastboot getvar unlocked`.
2. **只 `fastboot boot /sdcard/.../rocollect.img`**（不 flash 任何分区）。设备会离开当前 iOS 到我们的 initramfs；
   用户应知这是 rebooting。
3. 等 K70 主机出现新 USB 磁盘 (lsusb 18d1:d00d；/sys/block/sdX)；`cat /sys/block/sdX/size` 应 == 30064771072/512=58,720,256 512-byte?（实际以 BLKGETSIZE64 为准）。
   第二小盘读前 4096B: 文本 `sha256=<dev digest>`。
4. `python3 host_collect.py /dev/sdX report/analysis/v101c-C-<date>.raw --expect-size 30064771072 --expect-sha <dev>`
   → 读 30,064,771,072 精确，任何 short/EOF abort，不补零; 输出 host sha。
5. 保存：原文件 chmod 0400 封存；SHA 写入 SHA256SUMS；工作副本复制后做 ABC 差分（abc_diff.py + 模板）。
6. 失败/不一致 → 停，重试需另议（禁止静默重来）。
7. 完成回原 iOS：用户决定重启进菜单等；不写 raw 到云。
