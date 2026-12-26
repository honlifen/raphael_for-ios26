# v88 SUCCESS — 蓝绿弧面 iOS 26 壁纸终于显示 (2026-12-24 10:30)

## 成功链路

- 起点：v84（v78 静态壁纸架构 + 新图 cpbitmap 已部署；显示仍旧图）
- v87 在 SpringBoard 进程内 hook 找到 PBUIWallpaperCache imageURLForKey 真实 key:
  - lock-wallpaperController-(-2:0:0:0.0:0:0.0:0.0)-untinted-1-#-light-undimmed-ea89654d
  - home-wallpaperController-...-ea89654d
  → 路径 /var/mobile/Library/Caches/MappedImageCache/Wallpaper/*.cpbitmap (旧图持久缓存)
- v88 = flash wallpaper-upstream-baseline-v2-STABLE-v88.simg (bad50a84488c6977ba22dbc8d0de48018546cb2e338efe20a0c0084077e8269f)：
  - 第 1 次开机: walldiag v19 WC20 把 MappedImageCache/Wallpaper 所有文件 rename 到 /private/var/local/wall-v20-backup/（备份，不删）
  - 普通重启第 2 次 → SpringBoard cache miss → 从新 cpbitmap 重建 → 蓝绿新壁纸显示 ✅

## 文件

- 成功镜像（需第 2 次重启）: /sdcard/Music/raphael26/build/wallpaper-upstream-baseline-v2-STABLE-v88.simg bad50a84488c6977ba22dbc8d0de48018546cb2e338efe20a0c0084077e8269f
- 存档副本: wallpaper-upstream-baseline-v2-STABLE-v88.simg 同 sha
- 最终集成版: wallpaper-final-v1.simg (1e74635b…) = 清 inject.conf(285) + wallcacheguard(新的 walldiag) + 一次性失效 flag
  → 下一轮若换壁纸，构建加 /private/var/local/wallpaper-cache-invalidate flag，首次启动即生效
- 旧缓存备份: /private/var/local/wall-v20-backup/
