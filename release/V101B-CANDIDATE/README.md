# V101B-CANDIDATE（未刷机，待授权）

两个刷机镜像（最终打包时复制进本目录）：
- `boot.img` = `/sdcard/Music/raphael26/build/raphael-v56-entry.img`（11,161,600 B，sha256 `cc18e285…5c87d`）
- `userdata.simg` = `/sdcard/Music/raphael26/build/v101b-userdata.simg`（20,324,610,972 B，sha256 `a3dddd93…c45f7d`）

## 刷机（**必须用本目录 flash.sh**，它固定了 fastboot 版本与 `-S`）

```
sh /sdcard/Music/raphael26/release/V101B-CANDIDATE/flash.sh
```
等价于：
```
fastboot flash boot     raphael-v56-entry.img
fastboot -S 667306064 flash userdata v101b-userdata.simg
fastboot reboot
```
**不能用默认参数**：默认会按 max-download-size（0x30000000）分成 26 个 session，最后一个 session 夹带
404 个 HFS chunk + 一个 4 GiB 中间 skip，不是已验证的布局。

## 首启验收（只刷一次，不得补刷小层）
控制台必须出现：
```
SWEET BLOB: block 0x800000 size 172113920 entries 271 hash f611e969cf4b2a44
SWEET BLOB: done entries 271 files ... dirs ... links ... errs 0
```
- hash 必须是 **f611e969cf4b2a44**（旧的是 d1641215ae33526b）。若仍是旧 hash → 设备用的是残留内容。
- 允许连续三次正常启动观察（历史上第三次启动图标才恢复），期间**不再写入任何镜像**。
- 最终确认：GPU、Wi-Fi、壁纸、图标、触摸、SpringBoard 全部恢复。
