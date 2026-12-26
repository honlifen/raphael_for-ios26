# wallpaper-upstream-baseline-v1（2026-12-23 23:45）

复刻同源上游 IOS-26-Hot 0144 的壁纸实现（本机逻辑画布 1125×2436）。镜像：
`sdcard/Music/raphael26/build/wallpaper-upstream-baseline-v1-STABLE-v78.simg`
**1,110,068 B，271 blocks，36 entries，FNV 96c2f9cb74550bcc，
sha256 1ea16d910b17b038bcf0e933a87163667a45216f0d1fc8680cfd3533e8ac20b7**

## 内容（15 files + 21 dirs）
- /private/var/mobile/Library/SpringBoard/{LockBackground,HomeBackground}.cpbitmap (152,599B each = 1125x2436 PNG + 28B trailer)
  {Lock,Home}BackgroundThumbnail.cpbitmap (106,284B = 375x812 PNG + trailer), Thumbnail.jpg ×2 (106,256B)
- /private/var/mobile/Library/Preferences/com.apple.PaperBoard.plist (498B, 0600)
- /System/Library/FeatureFlags/Domain/SpringBoard.plist (2,818B; 原 12,151B 78 key 合并 → Autobahn 3 项 = {Enabled:False})
- /private/var/preferences/FeatureFlags/Domain/SpringBoard.plist (157B; 同 3 项)
- /Library/Wallpaper/Collections/iOS_17~iphone.wallpaperCollection/Wallpapers/7565.iOS_17-375w-812h@3x~iphone.wallpaper/
  Wallpaper.png (152,571B) Thumbnail.png (106,256B) Wallpaper.plist (383B)
- /private/var/local/mtl2-clients 64B（带 -PosterBoard，恢复上游 0144 原样）
- /private/var/local/inject.conf 285B（原始基线，去掉 libhot_wallfs/wallpng/poster 注入）
- /private/var/local/bin/walldiag 106,448B (v11: baseline_perms/baseline_check)

## 检查
- 图片：1125x2436，mean RGB (152.8,125.6,147.3)，extrema 38..255（非黑非透明）；thumb 375x812。
- CPBitmap 尾：unpack <7I = (0,0,1125,2436,4,1,0xDCB543A2)。
- UID/GID：SWBLOB 无 uid 字段 → walldiag v11 开机 `baseline_perms()` chown 501:501 + chmod（755 dir, 644 files, 600 PaperBoard plist）。
- FeatureFlags 合并：原 78 键全保留（2,818B bplist），3 个 Autobahn 键 = {'Enabled': False}。
- `-PosterBoard` 恢复；inject.conf 回 285→实验性 Collections/PNG/TMPDIR 注入全停。
- 轻诊断：baseline_check() 打印 `BASELINE FF … Autobahn present=1 Enabled=0`、`BASELINE file exists/size/uid/gid/mode …`（pass0）;
  sweetlog 关键词 + cpbitmap/PaperBoard.
- SWBLOB 校验：36 entries 从 4096 起顺序解析到 1,106,188 + pad → 1,110,016；每 file payload sha 与源一致（0 bad）。
- 回滚：wallpaper-upstream-baseline-v1-rollback.simg = 原 wallpaper-store-probe-v1（b728802b…，v77 状态）。
- 未动数据库、未刷 userdata-full、未改 ADT/touch/GPU/Wi‑Fi/图标。

## 23:48 · 完整回滚包（按用户提醒重建）

`build/wallpaper-upstream-baseline-v1-rollback.simg` 127,028 B, 31 blocks, 20 entries,
sha256 e4a992f35cea6b003d3e4dc1ad1e51a3c834141b4fb98f901d2f4e6ac5407f23
- 恢复：System FeatureFlags SpringBoard.plist 原 12151B；7565/Wallpaper.plist 原 601B；mtl2-clients 51B；inject.conf 1435B；walldiag rb 106592B
- 新增文件清理：/private/var/local/wallpaper-baseline-rollback 标志文件 → walldiag_rb 首次启动 unlink
  6 cpbitmap/jpg + PaperBoard plist + FeatureFlags pref plist + Wallpaper.png + Thumbnail.png（10 个），并 rmdir 3 个新目录。
- 注意：原 store-probe-v1 副本（b728802b）不是完整回滚 → 已被这个替代。

## 08:10 · 【成功】v78 实机：主屏/锁屏壁纸显示（稳定基线）

录屏 v78-upstream-baseline-rec.mp4 (142s): 88s 彩色壁纸出现，91-96s 桌面；132s 锁屏壁纸；
120-126s 设置→墙纸 仍两张灰卡；134-142s console 日志覆盖屏幕（待治）。
成功镜像 = build/wallpaper-upstream-baseline-v1-STABLE-v78.simg (sha 1ea16d91…)。
截图: report/v78-success-home.png / v78-success-lock.png。
