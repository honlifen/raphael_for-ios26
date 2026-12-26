# ROLLBACK (V101-STABLE)

## 1. 回到已验证的 v96 状态（推荐）
v96 = `userdata-full-v2-fixed.simg` + `wallpaper-union-restore-v2.simg`（历史上必须两刷），
或直接用 `v96-restore.simg` 修复目录权限并回到 v96 配置。

```
fastboot flash boot     /sdcard/Music/raphael26/build/raphael-v56-entry.img
fastboot flash userdata /sdcard/Music/raphael26/build/userdata-full-v2-fixed.simg
fastboot reboot
# 进菜单 1 后若壁纸/图标未恢复，再刷：
fastboot flash userdata /sdcard/Music/raphael26/build/wallpaper-union-restore-v2.simg
fastboot reboot
```
历史镜像校验和（未修改、未删除）：
- `userdata-full-v2-fixed.simg` 967e8a37bb9940a17cb6dcac86ea57f68002c201d3e3f15fe1f2211eec57031a
- `wallpaper-union-restore-v2.simg` 2b580d21245172d146521bb2c3d3c07eccec9789c91d0f0779e1a6a3c177affb
- `v96-restore.simg` e40666a112005d3ebcaace2b8242993491c798f8797991813c56386a6ec2d9e1
- `root-v31j.simg` 218aa74bdb109f3b234af81430b32cbf68a34a6cb59e29ce556f6dc570ef1c1d

## 2. 若 V101 单刷后首启日志显示 blob 未生效
首启控制台若**不是** `size 172113920 entries 270 hash d1641215ae33526b`，
说明 32 GiB 处仍是旧 blob。用同内容的小层补刷（内容与正式版完全一致，仅承载方式不同）：

```
# 备用小层（内容 = V101 的 SWBLOB，位于 block 0x800000）
fastboot flash userdata <备用小层>
fastboot reboot
```
（该小层需用 `scripts/build_userdata.py` 中的同一 SWBLOB 以 DONT_CARE 0..0x800000 + RAW 方式生成；
正式流程仍以两个镜像为准。）

## 3. 目录权限事故的修复
若出现大量 `dlopen … errno=13` / SpringBoard SIGTRAP / panic，
说明 `/private`、`/private/var` 被改成 0700。刷 `v96-restore.simg` 即可把 4 个目录恢复 0755
并把 inject.conf / walldiag 还原为 v96 正式版。

## 4. 不可用于回滚的镜像
- 任何 SWBLOB 目录 entry 为 0700 的镜像（本轮已删除 `v97-icon-diag-rollback.simg`、`v99-icondump.simg`）
