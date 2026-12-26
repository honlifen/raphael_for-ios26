# v100-icon-trace — 精确图层/外观/alpha 诊断 (未上机)

- v100-icon-trace.simg: 98,356 B, total_blks 0x800018, sha 3231bc3eec796c835e4985483f4fc3d2d29391f9e6de3162db8542a53660e2df
  = /usr/local/lib/libhot_icondiag.dylib (v3, 89,520B, sha 8499356779afba22a728c26c7258c255bf4c80cdfd7df96ce620d455bc217f83)
    + inject.conf 389B (285 + icondiag SpringBoard/iconservicesagent, 无 tuagents) + icondiag3.log 0B
- v100-icondump.simg: 73,780 B, total_blks 0x800012, sha 5acb68048e0f344b4fc49ce5e3306fd63d4a7304704243e20a9e49fc949153e9
  = walldiag=icondump4 (67,152B) 只 dump /private/var/local/icondiag3.log
- 回滚: v97-icon-diag-rollback.simg (inject.conf→285)

## v3 dylib 新增 (对照 GPT 要求)
1. 每条图层日志单行结构化: L rid= app= appear= path= cls= addr= name= frame= op= opApp= blend= blur= blurApp= light= spec= specApp= transApp= grad=
   → 带 rid / bundle组 / 父组路径(如 IS/0/2/1) / 对象地址 / 当前 appearance，避免异步串行混淆
2. 重复实例全量枚举: 焦点名 (AppIcon_Assets/2.part1, 3.part2, 4.part3, 1.star, 1.star.dark, 1.back.parts) 走独立额度 300 行且不受各组 100 行限制
3. appearance 解析值: 对响应 opacityForAppearance: / hasSpecularForAppearance: / blurForAppearance: / translucencyForAppearance: 的对象，
   用当前 descriptor.appearance 调用并记录 (opApp/specApp/blurApp/transApp)；原始 op 保留
4. CoreUI 目录更新 hook (新增): -[CUINamedIconLayerStack / CUINamedIconLayerGroup / CUINamedLayerVectorSVGImage
   _updateFromCatalog:displayGamut:deviceIdiom:appearanceName:] → 打印 catalog 类、displayGamut、deviceIdiom、
   **appearanceName 实际字符串**、返回 bool、更新后 op/name  → 真实外观映射 + 是否解析成功
5. 合成后 alpha 统计 (新增): generateImage / generateImageReturningRecordIdentifiers 返回值、以及 ICRIconLayer displayIcon 后的
   layer.contents → 读回 64x64 像素，打印 amin/amax/amean/zero/nonzero/rgbmean → 区分"输入已透明"vs"GPU 合成后变透明"
6. gestalt dump (新增): MGCopyAnswer kMGArtworkDeviceIdiom / kMGArtworkDisplayGamut / kMGArtworkGraphicsFeatureSetClass /
   ArtworkDeviceScaleFactor / ArtworkDeviceSubType / kMGArtworkDeviceScaleFactor
7. 保留 v98 全部 hook；不强制 opacity=1，不改默认，不清缓存，不重刷 userdata
