# v101c userdata 只读回收 — 安全性预检（2026-12-25 16:00，未执行任何设备操作）

## 1. 现有 TWRP 镜像审查（文件 /sdcard/Music/raphael26/build/twrp-3.7.1_12-1-raphael.img）
- 大小 67,108,864 B（64 MiB）。SHA-256 `3f555e26847df70e4c61ae8c5fd7d27ca7013a21d72d548dc738354ea071c9b2`
- **来源: 与 dl.twrp.me 官方 raphael 页面公布的 sha256 逐字相同**（已抓 https://dl.twrp.me/raphael/twrp-3.7.1_12-1-raphael.img.sha256）。
  ramdisk 内字符串 `3.7.1_12-Helium_Studio`（官方包即带）。构建属性: `twrp_raphael-eng` / Android 12.1(31) / SDK32 /
  build date 2024-07-24 / test-keys / `ro.build.display.id=twrp_raphael-eng 99.87.36 SP2A.220405.004 8`。
- Android boot v1 头: kernel 12,451,524 B (gzip), ramdisk 24,021,133 B (gzip→newc cpio，3649 项), page 4096,
  cmdline 含 `androidboot.selinux=permissive buildvariant=eng`; recovery_dtbo 206,962; dtbo 36,478,976.
- **危险点（=不能当“零写入”环境）**
  1) `/system/etc/recovery.fstab`: `/dev/block/bootdevice/by-name/userdata /data ext4|f2fs ... latemount,wait,check,
     fileencryption=ice,wrappedkey,keydirectory=/metadata/vold/metadata_encryption,quota,reservedsize=128M`
     （f2fs 行另有 `formattable,checkpoint=fs`）→ 有 `check`（挂载前会跑 fsck）、`formattable`（可被格式化）旗标。
  2) `/system/etc/twrp.flags`: `/storage auto /data/media/0 flags=...usermrf;backup=1;fsflags="bind";removable`
     → 正常进 TWRP 后它会把 /data 挂出来（Internal Storage）。
  3) init 脚本有自动解密链：`init.recovery.qcom_decrypt.rc` `on property:ro.crypto.state=encrypted → start prepdecrypt`;
     随之 qseecomd、keymaster-4-0-qti、gatekeeper、keystore、`Decrypt_User`、`Decrypt_DE`（recovery 二进制里有
     fs_mgr_do_mount / ReadFstabFromFile / Decrypt_User …）。这些不是只读：一旦被触发会调 keymaster、可能写入
     /metadata /data。
  4) `/metadata` 也在 recovery.fstab 有 `wait,check,formattable`；TWRP 会挂它。
  5) TWRP 还有「修复文件系统」「格式化」菜单/操作（需 UI 手动，但不是自动安全 =0）。
- 结论: **TWRP 不是可接受的 zero-write 回收环境**。`fastboot boot` 只是不写 boot 分区，**不等于它内部不会写数据**。
  不采用。若非要 boot 它，至少要先改其 ramdisk（fstab 删 userdata/metadata、删 decrypt import）→ 那已经不是“原样 TWRP”。

## 2. “不自动挂载 userdata”的只读回收环境 — 候选（都没现成可用，要后续构建）
- **首选（设计）**: 自建最小只读采集 boot：用 `fastboot boot <img>`（不 flash）+ 自写 initramfs：
  - 不用 Android init/fs_mgr/recovery/twrp/vold，无 recovery.fstab，无 decrypt、无 fsck；
  - init 只做：打开 `/dev/block/by-name/userdata` **O_RDONLY|O_DIRECT**，读前 30,064,771,072 B (28GiB)，
    经 USB（adbd 或 min adb/usbnet）流到 host；读完 halt。
  - 可复用 TWRP 包的 kernel 部分 + 自换 ramdisk（自制 `init`）。
- 其次: Linux（非 Android）initramfs 同样思路（需另构建）。
- **已排除/不选**: 
  * 原样 TWRP（见 §1）
  * 当前 iOS 的 `sweet_files` TCP 2223：sweet_usb SMMU fail，无法用
  * fastboot 本身: 无块读回命令（只有 get_staged 是写）
  * Android adb / shell：现在是 iOS，不在 Android 用户态。
- 注意: `fastboot boot` 会重起设备（离开现在稳定运行的 iOS；不写 userdata 但要用户点头），且要确认不会触发 “boot 状态写 misc/counters”等（fastboot boot 不改分区；A/B slot 等需核对）。

## 3. 回读与封存流程（设计，未执行）
- 目标 bytes: **30,064,771,072** = 28 GiB = 7,340,032 个 4096 块 = root-v31j 的 total blocks（已核对：
  root-v31j.simg header blocks 7340032*4096=30064771072；v101c-userdata total 8430628 blocks=34.53GB 是 32GiB 级）。
  只读 28 GiB（HFS 根卷），不读 >28GiB 部分。
- 采集命令（将来在自建 init 或 operator）:
  `dd if=/dev/block/by-name/userdata of=/tmp/ro.bin bs=4M count=7168 iflag=fullblock`
  (4MiB*7168=30,064,771,072 精确); 或 adb exec-out 同命令。**只读 open, 不用 O_RDWR, 不 mount**。

> **勘误 (16:00)**: 上一版写 `iflag=fullblock,count_bytes` 是严重错误 —— GNU dd 的 `count_bytes` 会把 `count=` 当字节数，只读 7168 字节。已删 `count_bytes`；长读必须用上面这行，或自写定长 read（见 rocollect 的 read_exact_at）。
- host 落地: `/sdcard/Music/raphael26/report/analysis/v101c-C-YYYYMMDD.raw`；立即 `sha256sum` 记全文；
  `stat` 记 size 必须 ==30,064,771,072；否则重取。
- 封存: 原文件 chmod 0400；写入 `report/analysis/SHA256SUMS`；另存一份纯读证(设备序列号 fastboot getvar, 时间)。
  **所有 parse 用工作副本**（cp 到 work/ 或 mmap 只读），原副本不动。
- 采集前/后不 touch 原 HFS；不 mount /data; 不 fsck; 不改时间。
- 比对准备: A=`root-v31j.simg`(catalog 477,356 条)  B=`root-v31j + v101c 271 overlay`(B= A+201 新+70属性/内容改)
  C=读回 raw；做三方差分:
    - 先 B vs A 验证 overlay 的 271 条（预期来自 v101c-manifest/stable.bin）
    - 主比较 **C vs B**（不是 vs A，避免 overlay 被误判首启产物）
    - 输出: 新增/删除/改大小/改mtime/改uid-gid-mode/改xattr/改sha
    - 分类汇总 top 目录；打印 priority 列表。

## 4. 优先输出（C−B）字段
`path | 变化(新增/改/删) | size | uid | gid | mode | mtime | xattr(含 ACL) | sha256 | 依据`
对以下目录优先（含预期不存在的）:
- `/private/var/db/lsd/**` (现 A 空, 501:501 0755)
- `/private/var/mobile/Library/Caches/**` (现 A 空 501:501 0700)
- `/private/var/containers/Shared/SystemGroup/**` (现 A 空; A 的 v101c 只有 installcoordinationd 3条)
- `/private/var/mobile/Library/MobileInstallation/**`, `/private/var/mobile/Library/FrontBoard/**` (A 无)
- IconServices 相关 (`com.apple.IconsCache/<UUID>/__cache_info__`, `systemgroup.com.apple.lsd.iconscache` 等)
- `/private/var/db/com.apple.xpc.launchd/**`, `/private/var/mobile/Library/SpringBoard/**`
- 任何新增 >1MB 文件/总数按目录排序 TOP。
- 附：同样输出 A 的对应路径基准(U/G/M) + xattr（用 catalog/HSF dump）。

## 5. 审计原则（先审计，不直接认定白名单）
- C−B 的每一项先按「谁创建/含什么」审：是否含设备身份(ECID/serial/IMEI)、激活 data_ark、认证/证书、keychain/keybag、
  apple id、token、唯一 UUID；是→ 不能预置。
- 数据库/图标缓存/布局文件也都要过审计；不是“默认安全”。
- 可预置者另表: only generic cache (白名单后)；不得复制设备身份/激活/认证材料。

## 6. 本轮无设备操作
- 未 fastboot boot、未刷、未挂载、未改文件。仅主机端解析 TWRP image (extract to /tmp) 与查官方 sha。
