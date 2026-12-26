# rocollect 最后一轮静态审计（2026-12-25 16:25，只读主机侧）

> 上一版 [V101C-ROCOLLECT-BUILD-AUDIT.md] 的 hash 已按本轮修正作废；下表为最终值。

## 最终产物（/sdcard/Music/raphael26/rocollect）
| 文件 | bytes | SHA256 |
|---|---:|---|
| out/rocollect.img | 43,094,016 | `e67331a348c55cd1d5e088f4ed79bf88f9152628fa27b4ce679d1134f4f2dedd` |
| out/init | 17,856 | `cb47e94e15027c8cddf293365b332742ae6321037f650d3c85f9ffd496ce621d` |
| out/initramfs.cpio.gz | 6,985 | `ecabaa7599bcbf5b568f9af708a06dae5b1a15aab7987d29ebf92f1288f41f9e` |
| src/init.c | — | `1dbc1021552f40623b24ec3b3a59f24f57efd6cc59e622058ddd99e5e92421fa` |
（全表: rocollect/out/SHA256SUMS；src 其它文件 hash 同前）

## 1. /tmp/devsha.txt -> 固定 4096 字节
- 旧：72 字节（"sha256="+64hex+LF）→ fsg_lun_open 普通文件要求 ≥512 字节，不满足。
- 新：`static u8 df[4096]` 全零；`[0:64]` = 64 位小写十六进制 SHA256；`[64]='\n'`；`[65:4096]=0`；
  write(fd,&df,4096) 固定写满。 (same as 512 倍数的 block file)
- host_collect.py 新增 `read_devsha_file(path)`：必须**恰为 4096**（读 4097 检长度）、
  [0:64] 全 [0-9a-f]、[64]==0x0a、[65:] 全 0 否则 ValueError；`--devsha-file PATH` 设为 expect-sha。
  sim_test 增加：4096 通过，坏内换行被拒绝。PASS。
- 第二个只读 LUN `lun.1` (file=/tmp/devsha.txt, ro=1) 提供此文件；`mkdir lun.1` 失败=hard fail（双端校验必需）。

## 2. HFSX 卷头位置与大端
- HFS+ 规范：卷头在**卷起始字节偏移 1024**（不是 block 0 的 0 偏移；前面是 boot blocks）。
- 实测 root.hfs: @1024 = `48 58` 'HX'（HFSX），版本 0x0500 @1026；`blockSize` = **be32 @1024+40** = 0x1000(4096)；
  `totalBlocks` = **be32 @1024+44** = 0x700000(7340032)；乘积=30,064,771,072。
- init.c `rd_be32(firstblk+1024+40)` / `+44` 按大端读取（已核对）。测试用此值。
- 注: v101c 是 HFSX (HX) 不是 H+。

## 3. capacity 之外加 PARTNAME=userdata 交叉验证
- 先在 /proc/partitions 用 `blocks*1024 == 0x1BC97FB000` 选候选并取 major/minor（用于 mknod）。
- **再读 /sys/class/block/<name>/uevent**，必须含 `PARTNAME=userdata`，否则 fail()。
- 反证：TWRP kernel 里确有 `PARTNAME=%s` 格式串；两条件（size AND name）都过才继续。
- 候选唯一性：两项都满足才 mknod/open；否则 fail。

## 4. 回查（失败绝不绑定 UDC）
- BLKROSET 后立刻 `BLKROGET` → 必须 ==1，否则 fail。
- `LOOP_SET_STATUS64` 后: `LOOP_GET_STATUS64` 必须 `lo_flags & LO_FLAGS_READ_ONLY` 且 `lo_sizelimit==30064771072`；
  对 loop fd：`BLKGETSIZE64==30064771072`、`BLKROGET==1`、并读 `/sys/block/loopN/ro` == '1'；任一失败 fail。
- 所有验证都在 configfs UDC 写入之前；fail() 是死循环 sleep，**永远走不到 write_attr(UDC)** → 不会绑定。
  UDC 写入是最后一步，之前任何 fail 都不会继续。

## 5. O_DIRECT/loop/configfs/multi-LUN 审查
- O_DIRECT：`firstblk[4096]` 和 `iobuf[1MiB]` 都 `__attribute__((aligned(4096)))`；offset 0/递增 0x100000，
  pread 的 buf/len/off 全 4096 倍数 → 满足 Linux O_DIRECT alignment (≥512, our 4096)。
- loop：`LOOP_SET_FD` 用同一个 O_RDONLY|O_DIRECT fd；然后 STATUS64 (sizelimit 28GiB, READ_ONLY)；
  Linux loop 支持 block-device backing（fsg_lun_open/kernel 都已 audit 用 block file）；以上 readback 必过。
- configfs gadget：/config 自己 mkdir+mount configfs；usb_gadget/g1: idVendor 0x18d1/idProduct 0xd00d/bcdUSB/bcdDevice;
  strings/0x409 (serial/manufacturer/product); configs/c.1 + config string; functions/mass_storage.0;
  lun.0 file=looppath ro=1 removable=1 nofua=1; lun.1 file=/tmp/devsha.txt ro=1 removable=0;
  symlink configs/c.1/mass_storage.0 → functions/mass_storage.0; 读 /sys/class/udc 第1项 写 UDC。
- 多 LUN：f_mass_storage configfs 的每个 LUN 是 `functions/mass_storage.0/lun.N` 子目录（常见内核支持）；
  代码 `mkdir lun.1` 失败即 fail（不降级）。若内核不支持会在 §4 前报错，不绑定 UDC。
- 内核 config 已核: CONFIG_USB_CONFIGFS=y, CONFIG_USB_CONFIGFS_MASS_STORAGE=y, CONFIG_CONFIGFS_FS=y,
  CONFIG_BLK_DEV_LOOP=y, CONFIG_BLK_DEV_INITRD=y, CONFIG_RD_GZIP=y；CONFIG_DEVTMPFS 未开→自建 mknod。

## 6. K70 主机能力与空间（只读查询, 未连接设备）
- uname: Linux 6.1.138-android14-11 aarch64；CONFIG_USB_STORAGE=y、CONFIG_USB_UAS=y、CONFIG_USB_XHCI_HCD=y；
  /sys/bus/usb/drivers/usb-storage 存在、usb_storage 模块在。→ 新 UMS 设备将生成 /dev/block/sdX 块节点，可 raw 读。
- /data: f2fs, block 4096; `df -k /data`: size 237,977,556 KiB, **avail 33,488,080 KiB = 34.29 GB**。
  需 30,064,771,072 B = 29,360,128 KiB → 余 4,227,022,848 B (4.23 GB, 13.7%)。够，但余量小：动前确保别的进程不写。
- 文件名/大小：f2fs 支持 30GB+ 单文件（非 FAT 4GB 限制）。内存仅剩 ~321 MiB (free -m total15160/free321)：
  host_collect 使用 4MiB chunk 写 +（建议）posix_fadvise(DONTNEED)，避免 page cache 压力。
- 建议保存路径: **/data/local/tmp/rocollect/**（root 建 0700，不共享给媒体扫描器/相册），不用 /sdcard。
- 已查当前无云同步进程（ps 无 cloud/sync 相关）。原始镜像只在 local，不上传，不写云同步目录。
  raw 文件 chmod 0400 + SHA256SUMS；工作副本仅解析用。

## 7. 设备端 SHA 进度
- init 每 1 GiB 输出 `ROCOLLECT: sha_progress <n>/28 GiB`（第 1..28 次; 因为 1GiB 对齐）；
  开始还有 start/userdata partition/HFSX ok/loop device ready/UDC=…/READY 等。避免 20+ 分钟后无反馈。
- 期间若读 short → `ROCOLLECT: FAIL: short read during device SHA` 停住。

## 8. 已重跑
- `python3 sim_test.py` → ALL PASS（含 devsha strict）
- `sha256_test` → abc/空 向量 == 标准
- out/SHA256SUMS 重新生成（见上）。
