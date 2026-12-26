# ROLLBACK (V101B-CANDIDATE)

## 1. 回到已验证的 v96 状态
```
fastboot flash boot     /sdcard/Music/raphael26/build/raphael-v56-entry.img
fastboot flash userdata /sdcard/Music/raphael26/build/userdata-full-v2-fixed.simg
fastboot reboot
# 若壁纸/图标未恢复（历史已知需第二次）：
fastboot flash userdata /sdcard/Music/raphael26/build/wallpaper-union-restore-v2.simg
fastboot reboot
```
历史镜像 sha256（未修改、未删除）：
- userdata-full-v2-fixed.simg 967e8a37bb9940a17cb6dcac86ea57f68002c201d3e3f15fe1f2211eec57031a
- wallpaper-union-restore-v2.simg 2b580d21245172d146521bb2c3d3c07eccec9789c91d0f0779e1a6a3c177affb
- v96-restore.simg e40666a112005d3ebcaace2b8242993491c798f8797991813c56386a6ec2d9e1

## 2. v101b 的备用小层（内容与正式 blob 相同）
```
fastboot flash userdata /sdcard/Music/raphael26/build/v101b-fallback-small.simg
fastboot reboot
```
sha256 8910d756582e7e051dc2997d83dc9ee4e902a8beaf27a484e609871b6f963aed
（= `-S 667306064` 时整包最后一个 session 的逐字节副本）

## 3. 目录权限事故修复
若出现大量 `dlopen … errno=13` / SpringBoard SIGTRAP / panic：
刷 `v96-restore.simg`（把 `/private`、`/private/var` 等恢复 0755，并还原 inject.conf/walldiag）。

## 4. 禁止使用
任何 SWBLOB 目录 entry 为 0700 的镜像（已删除 v97-icon-diag-rollback.simg、v99-icondump.simg）。
