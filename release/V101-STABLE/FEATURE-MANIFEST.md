# FEATURE-MANIFEST (V101-STABLE)

Generated from FILE-MANIFEST.json (270 SWBLOB entries).

## 1. 已实机验证的功能 (verified on device)

| 功能 | 证据 |
|---|---|
| iOS 用户态 + SpringBoard 桌面 | v96 恢复验证 (report/v96-RESTORE-PASS.md) |
| GPU 硬件加速 / HotMetal2 / Turnip | v96 录屏 SWEET GPU submits、锁屏与桌面渲染 |
| 主屏 + 锁屏壁纸 (iOS 26 原图) | v89/v96 桌面与锁屏实拍 |
| wallcacheguard v2 缓存失效 | v89 首次启动即生效 |
| Wi-Fi (扫描/连接) | v96 录屏 scan 16 networks |
| EFS / modem 固件 / wland | v64 tailfix 实机 Wi-Fi 恢复 |
| 图标注册 (hotstored/lsreg/runmigrator) | v62 hotfix 实机图标恢复 |
| 触摸 / RTC / 显示画布 1125x2436 | v50/v56 实机 |

## 2. 已加入但未单独验证的功能 (present, not individually re-verified in this release)

- GPU pipeline 缓存相关修复、键盘与性能优化等历史补丁：随 v96 union 原样保留，未在本轮单独复测

## 3. 仍然存在的历史问题 (known, unchanged)

- **App Store / iTunes Store 图标前景 glyph 异常**：本轮**未**引入任何实验性修复，保留 v96 现状
- 设置 → 墙纸预览仍为灰卡；设置内原生换壁纸未通

## 4. 文件映射 (by area)

### other (58 entries)

| path | type | mode | size |
|---|---|---|---|
| `/.sweet-rm` | file | 0644 | 991 |
| `/Library` | dir | 0755 | 0 |
| `/Library/Audio` | dir | 0755 | 0 |
| `/Library/Audio/Plug-Ins` | dir | 0755 | 0 |
| `/Library/Audio/Plug-Ins/HAL` | dir | 0755 | 0 |
| `/Library/Audio/Plug-Ins/HAL/VirtualAudio.plugin` | dir | 0755 | 0 |
| `/Library/Audio/Plug-Ins/HAL/VirtualAudio.plugin/Info.plist` | file | 0644 | 954 |
| `/Library/Audio/Plug-Ins/HAL/VirtualAudio.plugin/Localizable.loctable` | file | 0644 | 37246 |
| `/Library/Audio/Plug-Ins/HAL/VirtualAudio.plugin/VirtualAudio` | symlink | 0777 | 0 |
| `/Library/Audio/Plug-Ins/HAL/VirtualAudio.plugin/_CodeSignature` | symlink | 0777 | 0 |
| `/Library/Audio/Plug-Ins/HAL/VirtualAudio.plugin/en.lproj` | symlink | 0777 | 0 |
| `/System` | dir | 0755 | 0 |
| `/private` | dir | 0755 | 0 |
| `/private/var` | dir | 0755 | 0 |
| `/private/var/Keychains` | dir | 0755 | 0 |
| `/private/var/Keychains/Analytics` | dir | 0755 | 0 |
| `/private/var/containers` | dir | 0755 | 0 |
| `/private/var/containers/Bundle` | dir | 0755 | 0 |
| `/private/var/containers/Data` | dir | 0755 | 0 |
| `/private/var/containers/Data/System` | dir | 0755 | 0 |
| `/private/var/containers/Shared` | dir | 0755 | 0 |
| `/private/var/containers/Shared/SystemGroup` | dir | 0755 | 0 |
| `/private/var/containers/Shared/SystemGroup/systemgroup.com.apple.installcoordinationd` | dir | 0755 | 0 |
| `/private/var/containers/Shared/SystemGroup/systemgroup.com.apple.installcoordinationd/Library` | dir | 0755 | 0 |
| `/private/var/containers/Shared/SystemGroup/systemgroup.com.apple.installcoordinationd/Library/InstallCoordination` | dir | 0755 | 0 |
| `/private/var/containers/Temp` | dir | 0755 | 0 |
| `/private/var/db` | dir | 0755 | 0 |
| `/private/var/db/timed` | dir | 0755 | 0 |
| `/private/var/db/timed/Library` | dir | 0755 | 0 |
| `/private/var/db/timed/Library/Preferences` | dir | 0755 | 0 |
| `/private/var/db/timed/Library/Preferences/com.apple.preferences.datetime.plist` | file | 0600 | 118 |
| `/private/var/db/timed/Library/Preferences/com.apple.timed.plist` | file | 0600 | 192 |
| `/private/var/db/timed/com.apple.timed.plist` | file | 0600 | 192 |
| `/private/var/db/timezone` | dir | 0755 | 0 |
| `/private/var/db/timezone/localtime` | symlink | 0777 | 0 |
| `/private/var/db/timezone/zoneinfo` | symlink | 0777 | 0 |
| `/private/var/keychains` | symlink | 0777 | 0 |
| `/private/var/mobile` | dir | 0755 | 0 |
| `/private/var/mobile/Containers` | dir | 0755 | 0 |
| `/private/var/mobile/Containers/Bundle` | dir | 0755 | 0 |
| `/private/var/mobile/Containers/Data` | dir | 0755 | 0 |
| `/private/var/mobile/Containers/Data/Application` | dir | 0755 | 0 |
| `/private/var/mobile/Containers/Data/InternalDaemon` | dir | 0755 | 0 |
| `/private/var/mobile/Containers/Data/PluginKitPlugin` | dir | 0755 | 0 |
| `/private/var/mobile/Containers/Data/Temp` | dir | 0755 | 0 |
| `/private/var/mobile/Containers/Data/XPCServices` | dir | 0755 | 0 |
| `/private/var/mobile/Containers/Shared` | dir | 0755 | 0 |
| `/private/var/mobile/Containers/Shared/AppGroup` | dir | 0755 | 0 |
| `/private/var/mobile/Library` | dir | 0755 | 0 |
| `/private/var/mobile/Library/Keychains` | dir | 0755 | 0 |
| `/private/var/protected` | dir | 0755 | 0 |
| `/private/var/protected/sfanalytics` | dir | 0755 | 0 |
| `/private/var/root` | dir | 0755 | 0 |
| `/private/var/root/Library` | dir | 0755 | 0 |
| `/private/var/root/Library/Preferences` | dir | 0755 | 0 |
| `/private/var/root/Library/Preferences/com.apple.backboardd.plist` | file | 0644 | 143 |
| `/usr` | dir | 0755 | 0 |
| `/usr/local` | dir | 0755 | 0 |

### staged system apps (/Applications) (16 entries)

| path | type | mode | size |
|---|---|---|---|
| `/Applications` | dir | 0755 | 0 |
| `/Applications/HotAuth.app` | dir | 0755 | 0 |
| `/Applications/HotAuth.app/AppIcon60x60@2x.png` | file | 0644 | 3050 |
| `/Applications/HotAuth.app/AppIcon60x60@3x.png` | file | 0644 | 4971 |
| `/Applications/HotAuth.app/HotAuth` | file | 0755 | 127216 |
| `/Applications/HotAuth.app/Info.plist` | file | 0644 | 1549 |
| `/Applications/HotAuth.app/_CodeSignature` | dir | 0755 | 0 |
| `/Applications/HotAuth.app/_CodeSignature/CodeResources` | file | 0644 | 2254 |
| `/Applications/HotStore.app` | dir | 0755 | 0 |
| `/Applications/HotStore.app/AppIcon60x60@2x.png` | file | 0644 | 3135 |
| `/Applications/HotStore.app/AppIcon60x60@3x.png` | file | 0644 | 4361 |
| `/Applications/HotStore.app/HotStore` | file | 0755 | 231632 |
| `/Applications/HotStore.app/HotWebAppStub` | file | 0755 | 107456 |
| `/Applications/HotStore.app/Info.plist` | file | 0644 | 2378 |
| `/Applications/HotStore.app/_CodeSignature` | dir | 0755 | 0 |
| `/Applications/HotStore.app/_CodeSignature/CodeResources` | file | 0644 | 2466 |

### wallpaper bundle (7565) (8 entries)

| path | type | mode | size |
|---|---|---|---|
| `/Library/Wallpaper` | dir | 0755 | 0 |
| `/Library/Wallpaper/Collections` | dir | 0755 | 0 |
| `/Library/Wallpaper/Collections/iOS_17~iphone.wallpaperCollection` | dir | 0755 | 0 |
| `/Library/Wallpaper/Collections/iOS_17~iphone.wallpaperCollection/Wallpapers` | dir | 0755 | 0 |
| `/Library/Wallpaper/Collections/iOS_17~iphone.wallpaperCollection/Wallpapers/7565.iOS_17-375w-812h@3x~iphone.wallpaper` | dir | 0755 | 0 |
| `/Library/Wallpaper/Collections/iOS_17~iphone.wallpaperCollection/Wallpapers/7565.iOS_17-375w-812h@3x~iphone.wallpaper/Thumbnail.png` | file | 0644 | 273586 |
| `/Library/Wallpaper/Collections/iOS_17~iphone.wallpaperCollection/Wallpapers/7565.iOS_17-375w-812h@3x~iphone.wallpaper/Wallpaper.plist` | file | 0644 | 383 |
| `/Library/Wallpaper/Collections/iOS_17~iphone.wallpaperCollection/Wallpapers/7565.iOS_17-375w-812h@3x~iphone.wallpaper/Wallpaper.png` | file | 0644 | 1847648 |

### system frameworks / overrides (29 entries)

| path | type | mode | size |
|---|---|---|---|
| `/System/Library` | dir | 0755 | 0 |
| `/System/Library/Audio` | dir | 0755 | 0 |
| `/System/Library/Audio/Plug-Ins` | dir | 0755 | 0 |
| `/System/Library/Audio/Plug-Ins/HAL` | dir | 0755 | 0 |
| `/System/Library/Audio/Plug-Ins/HAL/HotAudio.driver` | dir | 0755 | 0 |
| `/System/Library/Audio/Plug-Ins/HAL/HotAudio.driver/HotAudio` | file | 0755 | 86032 |
| `/System/Library/Audio/Plug-Ins/HAL/HotAudio.driver/Info.plist` | file | 0644 | 922 |
| `/System/Library/Audio/Plug-Ins/HAL/HotAudio.driver/_CodeSignature` | dir | 0755 | 0 |
| `/System/Library/Audio/Plug-Ins/HAL/HotAudio.driver/_CodeSignature/CodeResources` | file | 0644 | 1798 |
| `/System/Library/Extensions` | dir | 0755 | 0 |
| `/System/Library/Extensions/HotMetal2.bundle` | dir | 0755 | 0 |
| `/System/Library/Extensions/HotMetal2.bundle/HotMetal2` | file | 0755 | 21691168 |
| `/System/Library/Extensions/HotMetal2.bundle/Info.plist` | file | 0644 | 645 |
| `/System/Library/Extensions/HotMetal2.bundle/_CodeSignature` | dir | 0755 | 0 |
| `/System/Library/Extensions/HotMetal2.bundle/_CodeSignature/CodeResources` | file | 0644 | 2042 |
| `/System/Library/Extensions/HotMetal2.bundle/libvulkan_freedreno.dylib` | file | 0755 | 17276784 |
| `/System/Library/LaunchDaemons` | dir | 0755 | 0 |
| `/System/Library/LaunchDaemons/com.apple.jetsamproperties.D421.plist` | file | 0644 | 52190 |
| `/System/Library/PrivateFrameworks` | dir | 0755 | 0 |
| `/System/Library/PrivateFrameworks/IDSBlastDoorSupport.framework` | dir | 0755 | 0 |
| `/System/Library/PrivateFrameworks/IDSBlastDoorSupport.framework/XPCServices` | dir | 0755 | 0 |
| `/System/Library/PrivateFrameworks/IDSBlastDoorSupport.framework/XPCServices/IDSBlastDoorService.xpc` | dir | 0755 | 0 |
| `/System/Library/PrivateFrameworks/IDSBlastDoorSupport.framework/XPCServices/IDSBlastDoorService.xpc/IDSBlastDoorService` | file | 0755 | 68208 |
| `/System/Library/PrivateFrameworks/IDSBlastDoorSupport.framework/XPCServices/IDSBlastDoorService.xpc/Info.plist` | file | 0644 | 1023 |
| `/System/Library/PrivateFrameworks/MessagesBlastDoorSupport.framework` | dir | 0755 | 0 |
| `/System/Library/PrivateFrameworks/MessagesBlastDoorSupport.framework/XPCServices` | dir | 0755 | 0 |
| `/System/Library/PrivateFrameworks/MessagesBlastDoorSupport.framework/XPCServices/MessagesBlastDoorService.xpc` | dir | 0755 | 0 |
| `/System/Library/PrivateFrameworks/MessagesBlastDoorSupport.framework/XPCServices/MessagesBlastDoorService.xpc/Info.plist` | file | 0644 | 1163 |
| `/System/Library/PrivateFrameworks/MessagesBlastDoorSupport.framework/XPCServices/MessagesBlastDoorService.xpc/MessagesBlastDoorService` | file | 0755 | 68208 |

### FeatureFlags (Autobahn off) (4 entries)

| path | type | mode | size |
|---|---|---|---|
| `/System/Library/FeatureFlags` | dir | 0755 | 0 |
| `/System/Library/FeatureFlags/Domain` | dir | 0755 | 0 |
| `/System/Library/FeatureFlags/Domain/SpringBoard.plist` | file | 0644 | 2818 |
| `/System/Library/FeatureFlags/Domain/TelephonyUtilities.plist` | file | 0644 | 5629 |

### launchd configuration (2 entries)

| path | type | mode | size |
|---|---|---|---|
| `/System/Library/xpc` | dir | 0755 | 0 |
| `/System/Library/xpc/launchd.plist` | file | 0644 | 1154704 |

### local config/logs (/private/var/local) (12 entries)

| path | type | mode | size |
|---|---|---|---|
| `/private/var/local` | dir | 0755 | 0 |
| `/private/var/local/appfix.log` | file | 0666 | 0 |
| `/private/var/local/fw` | dir | 0755 | 0 |
| `/private/var/local/hotauth` | dir | 0755 | 0 |
| `/private/var/local/hotauth.log` | file | 0666 | 0 |
| `/private/var/local/inject.conf` | file | 0644 | 285 |
| `/private/var/local/ipa` | dir | 0755 | 0 |
| `/private/var/local/m2v-cache` | dir | 0755 | 0 |
| `/private/var/local/mtl2-clients` | file | 0644 | 64 |
| `/private/var/local/mtl2-primelist` | file | 0644 | 277 |
| `/private/var/local/mtl2.log` | file | 0666 | 0 |
| `/private/var/local/wallfs.log` | file | 0666 | 0 |

### userland helpers (/private/var/local/bin) (36 entries)

| path | type | mode | size |
|---|---|---|---|
| `/private/var/local/bin` | dir | 0755 | 0 |
| `/private/var/local/bin/adspd` | file | 0755 | 338960 |
| `/private/var/local/bin/cellulard` | file | 0755 | 233168 |
| `/private/var/local/bin/dbclient` | symlink | 0777 | 0 |
| `/private/var/local/bin/dropbear` | symlink | 0777 | 0 |
| `/private/var/local/bin/dropbearkey` | symlink | 0777 | 0 |
| `/private/var/local/bin/expt` | file | 0755 | 86672 |
| `/private/var/local/bin/exq` | file | 0755 | 88096 |
| `/private/var/local/bin/gpu` | file | 0755 | 140400 |
| `/private/var/local/bin/hot-audiotest` | file | 0755 | 88608 |
| `/private/var/local/bin/hot-bootprep` | file | 0755 | 69280 |
| `/private/var/local/bin/hot-idle-xpc` | file | 0755 | 68208 |
| `/private/var/local/bin/hotauthd` | file | 0755 | 128496 |
| `/private/var/local/bin/hotdiag` | file | 0755 | 86800 |
| `/private/var/local/bin/hotstored` | file | 0755 | 145040 |
| `/private/var/local/bin/imgtest` | file | 0755 | 86848 |
| `/private/var/local/bin/lsreg` | file | 0755 | 102448 |
| `/private/var/local/bin/membw` | file | 0755 | 68768 |
| `/private/var/local/bin/netsvc` | file | 0755 | 88160 |
| `/private/var/local/bin/nettest` | file | 0755 | 88496 |
| `/private/var/local/bin/openapp` | file | 0755 | 88752 |
| `/private/var/local/bin/oslog` | file | 0755 | 89888 |
| `/private/var/local/bin/pmem` | file | 0755 | 86064 |
| `/private/var/local/bin/prefs` | file | 0755 | 86384 |
| `/private/var/local/bin/pstack` | file | 0755 | 69536 |
| `/private/var/local/bin/psx` | file | 0755 | 68672 |
| `/private/var/local/bin/qmicli` | file | 0755 | 108192 |
| `/private/var/local/bin/runmigrator` | file | 0755 | 85984 |
| `/private/var/local/bin/scp` | symlink | 0777 | 0 |
| `/private/var/local/bin/sweet-audiotest` | symlink | 0777 | 0 |
| `/private/var/local/bin/sweet-bootprep` | symlink | 0777 | 0 |
| `/private/var/local/bin/sweet-idle-xpc` | symlink | 0777 | 0 |
| `/private/var/local/bin/sweetdiag` | symlink | 0777 | 0 |
| `/private/var/local/bin/toybox` | file | 0755 | 384064 |
| `/private/var/local/bin/walldiag` | file | 0755 | 67424 |
| `/private/var/local/bin/wland` | file | 0755 | 249136 |

### Wi-Fi/modem firmware (/private/var/local/fw/modem) (67 entries)

| path | type | mode | size |
|---|---|---|---|
| `/private/var/local/fw/modem` | dir | 0755 | 0 |
| `/private/var/local/fw/modem/bdwlan.102` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.104` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.105` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.106` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.107` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.108` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.109` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b04` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b07` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b09` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b0a` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b0b` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b0d` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b0e` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b0f` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b14` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b15` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b30` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b31` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b32` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b33` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b34` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b35` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b36` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b37` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b38` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b3d` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b3f` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b44` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b46` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b48` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b55` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.b71` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/bdwlan.bin` | file | 0600 | 26328 |
| `/private/var/local/fw/modem/modem.b00` | file | 0600 | 1108 |
| `/private/var/local/fw/modem/modem.b01` | file | 0600 | 8152 |
| `/private/var/local/fw/modem/modem.b02` | file | 0600 | 8224 |
| `/private/var/local/fw/modem/modem.b03` | file | 0600 | 8528 |
| `/private/var/local/fw/modem/modem.b04` | file | 0600 | 243368 |
| `/private/var/local/fw/modem/modem.b05` | file | 0600 | 273816 |
| `/private/var/local/fw/modem/modem.b06` | file | 0600 | 54900 |
| `/private/var/local/fw/modem/modem.b07` | file | 0600 | 132248 |
| `/private/var/local/fw/modem/modem.b08` | file | 0600 | 114772 |
| `/private/var/local/fw/modem/modem.b09` | file | 0600 | 2526804 |
| `/private/var/local/fw/modem/modem.b10` | file | 0600 | 1359872 |
| `/private/var/local/fw/modem/modem.b11` | file | 0600 | 15992 |
| `/private/var/local/fw/modem/modem.b12` | file | 0600 | 34240 |
| `/private/var/local/fw/modem/modem.b13` | file | 0600 | 866512 |
| `/private/var/local/fw/modem/modem.b14` | file | 0600 | 311296 |
| `/private/var/local/fw/modem/modem.b15` | file | 0600 | 1982464 |
| `/private/var/local/fw/modem/modem.b17` | file | 0600 | 1092 |
| `/private/var/local/fw/modem/modem.b18` | file | 0600 | 547888 |
| `/private/var/local/fw/modem/modem.b19` | file | 0600 | 27663353 |
| `/private/var/local/fw/modem/modem.b20` | file | 0600 | 5104348 |
| `/private/var/local/fw/modem/modem.b22` | file | 0600 | 75968 |
| `/private/var/local/fw/modem/modem.b23` | file | 0600 | 30515264 |
| `/private/var/local/fw/modem/modem.b24` | file | 0600 | 716839 |
| `/private/var/local/fw/modem/modem.b25` | file | 0600 | 131072 |
| `/private/var/local/fw/modem/modem.b26` | file | 0600 | 45 |
| `/private/var/local/fw/modem/modem.b27` | file | 0600 | 4194304 |
| `/private/var/local/fw/modem/modem.b28` | file | 0600 | 531420 |
| `/private/var/local/fw/modem/modem.b29` | file | 0600 | 73124 |
| `/private/var/local/fw/modem/modem.b30` | file | 0600 | 4904 |
| `/private/var/local/fw/modem/modem.b31` | file | 0600 | 128 |
| `/private/var/local/fw/modem/modem.mdt` | file | 0600 | 9260 |
| `/private/var/local/fw/modem/wlanmdsp.mbn` | file | 0600 | 4054436 |

### EFS / rmtfs partitions (5 entries)

| path | type | mode | size |
|---|---|---|---|
| `/private/var/local/fw/rmtfs` | dir | 0755 | 0 |
| `/private/var/local/fw/rmtfs/fsc.img` | file | 0600 | 262144 |
| `/private/var/local/fw/rmtfs/fsg.img` | file | 0600 | 8388608 |
| `/private/var/local/fw/rmtfs/modemst1.img` | file | 0600 | 8388608 |
| `/private/var/local/fw/rmtfs/modemst2.img` | file | 0600 | 20951040 |

### PaperBoard preferences (12 entries)

| path | type | mode | size |
|---|---|---|---|
| `/private/var/mobile/Library/Preferences` | dir | 0755 | 0 |
| `/private/var/mobile/Library/Preferences/.GlobalPreferences.plist` | file | 0666 | 190 |
| `/private/var/mobile/Library/Preferences/com.apple.PaperBoard.plist` | file | 0600 | 498 |
| `/private/var/mobile/Library/Preferences/com.apple.TelephonyUtilities.plist` | file | 0600 | 201 |
| `/private/var/mobile/Library/Preferences/com.apple.backboardd.plist` | file | 0600 | 143 |
| `/private/var/mobile/Library/Preferences/com.apple.managedconfiguration.notbackedup.plist` | file | 0600 | 104 |
| `/private/var/mobile/Library/Preferences/com.apple.migration.plist` | file | 0600 | 144 |
| `/private/var/mobile/Library/Preferences/com.apple.preferences.datetime.plist` | file | 0600 | 118 |
| `/private/var/mobile/Library/Preferences/com.apple.purplebuddy.notbackedup.plist` | file | 0600 | 257 |
| `/private/var/mobile/Library/Preferences/com.apple.purplebuddy.plist` | file | 0600 | 176 |
| `/private/var/mobile/Library/Preferences/com.apple.springboard.plist` | file | 0600 | 171 |
| `/private/var/mobile/Library/Preferences/com.apple.timed.plist` | file | 0600 | 192 |

### SpringBoard cpbitmap wallpaper (7 entries)

| path | type | mode | size |
|---|---|---|---|
| `/private/var/mobile/Library/SpringBoard` | dir | 0755 | 0 |
| `/private/var/mobile/Library/SpringBoard/HomeBackground.cpbitmap` | file | 0644 | 1847676 |
| `/private/var/mobile/Library/SpringBoard/HomeBackgroundThumbnail.cpbitmap` | file | 0644 | 273614 |
| `/private/var/mobile/Library/SpringBoard/HomeBackgroundThumbnail.jpg` | file | 0644 | 273586 |
| `/private/var/mobile/Library/SpringBoard/LockBackground.cpbitmap` | file | 0644 | 1847676 |
| `/private/var/mobile/Library/SpringBoard/LockBackgroundThumbnail.cpbitmap` | file | 0644 | 273614 |
| `/private/var/mobile/Library/SpringBoard/LockBackgroundThumbnail.jpg` | file | 0644 | 273586 |

### FeatureFlags prefs (7 entries)

| path | type | mode | size |
|---|---|---|---|
| `/private/var/preferences` | dir | 0755 | 0 |
| `/private/var/preferences/.GlobalPreferences.plist` | file | 0644 | 143 |
| `/private/var/preferences/FeatureFlags` | dir | 0755 | 0 |
| `/private/var/preferences/FeatureFlags/Domain` | dir | 0755 | 0 |
| `/private/var/preferences/FeatureFlags/Domain/SpringBoard.plist` | file | 0644 | 157 |
| `/private/var/preferences/FeatureFlags/Domain/TelephonyUtilities.plist` | file | 0644 | 350 |
| `/private/var/preferences/com.apple.backboardd.plist` | file | 0644 | 143 |

### injected dylibs (/usr/local/lib) (7 entries)

| path | type | mode | size |
|---|---|---|---|
| `/usr/local/lib` | dir | 0755 | 0 |
| `/usr/local/lib/libhot_appfix.dylib` | file | 0755 | 89520 |
| `/usr/local/lib/libhot_media.dylib` | file | 0755 | 87312 |
| `/usr/local/lib/libhot_poster.dylib` | file | 0755 | 69744 |
| `/usr/local/lib/libhot_sysfix.dylib` | file | 0755 | 105424 |
| `/usr/local/lib/libhot_wallfs.dylib` | file | 0755 | 69584 |
| `/usr/local/lib/libhot_wallpng.dylib` | file | 0755 | 68368 |

