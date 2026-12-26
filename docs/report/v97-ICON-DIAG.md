# v97-icon-diag — App Store / iTunes Store icon diagnostic (IconServices+IconRendering only)

未上机。基于 v96 (userdata-full-v2-fixed + wallpaper-union-restore-v2) 的小层。

## 文件
- /sdcard/Music/raphael26/build/v97-icon-diag.simg — 77,876 B, total_blks 0x800013 (0x800000+0x13),
  sha256 0cd92c36644b3371ccea367dd602b5df265767f336b1198bb76b7a53b2afbd10
- /sdcard/Music/raphael26/build/v97-icon-diag-rollback.simg — 8,244 B, total_blks 0x800002,
  sha256 7e80669a62a39ada7dab3aad8375a4ea08e88183575123eba2cdd4d512c23ba2
- dylib: gpu-audit/icondiag/libhot_icondiag.dylib (70,640B after ldid; 69712 pre-ldid? final listed)

## v97 包内容 (SWBLOB 9 entries @block 0x800000)
- /usr/local/lib/libhot_icondiag.dylib (new; only loaded in SpringBoard + iconservicesagent)
- /private/var/local/inject.conf 285B + 2 lines:
    /usr/local/lib/libhot_icondiag.dylib SpringBoard
    /usr/local/lib/libhot_icondiag.dylib iconservicesagent
- /private/var/local/icondiag.log 0B 0666

## 诊断 dylib hooks (只读; 不改 HotMetal2, 不改图层参数)
- ISIconStackComposer -iconStackForSize:scale:desiredAssetAppearance:returningGenerationReport:
- ISIconStackAssetCatalogResource -layerDataForSize:scale: / -iconStackForSize:scale:
- ISIconStackCompositeResource -layerDataForSize:scale: / -iconStackForSize:scale:
- ICRIconLayer -displayIcon:error:
- ISIconCache -findStoreUnitForIcon:descriptor:UUID:validationToken:
- ISGenerationRequest -generateImage / -generateImageReturningRecordIdentifiers:
- log_tree: CALayer name/opacity/hidden/bounds/contents/sublayers; ISIconLayerGroup.layers; images count; opacity; hasEffects
- per-group counter: AppStore/MobileStore/MobileSafari/other each cap 100 lines.
- async write: dispatch_async global queue -> /private/var/local/icondiag.log
- loaded marker: ICONDIAG [other] loaded pid=... process=...

## 期望日志
ICONDIAG [other] loaded pid=... process=SpringBoard
ICONDIAG [other] loaded pid=... process=iconservicesagent
ICONDIAG [AppStore] composer enter ...
ICONDIAG [AppStore] assetLayerData ...
ICONDIAG [AppStore] TREE ... / LAYER name=... opacity...
ICONDIAG [AppStore] displayIcon ret=... nexterr=...
ICONDIAG [AppStore] findStoreUnitForIcon ret=0/1
ICONDIAG [MobileSafari] ... (对照)

## 回滚
刷 v97-icon-diag-rollback.simg -> inject.conf 恢复原 285B (无 icondiag line)，不再加载 dylib。dylib 文件留在 /usr/local/lib，无影响。
不刷亦可保留 v96 原状。
