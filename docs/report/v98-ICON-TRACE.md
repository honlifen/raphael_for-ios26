# v98-icon-trace — 关联 request+bundle 的图标追踪 (IconServices/IconRendering + CoreUI 图层)

基于 v97 结果 (大量 TREE/LAYER 落 [other], 无法关联 AppStore)。

- v98-icon-trace.simg 77,876 B total_blks 0x800013 sha ad1fdbd1a2ddb9566d7a310aed06344190cae4d3598e842a433ca85bc4d1ef4d
  - /usr/local/lib/libhot_icondiag.dylib (v2, 71,200B, sha fb381900…)
  - /private/var/local/icondiag2.log 0B (新日志文件，旧的 icondiag.log 不动)
- v98-icondump.simg 73,780 B total_blks 0x800012 sha 0088a076947f1f76baa185ba521f5cf0f097eda58bb64ff61a0ab86be6cbeff0
  - 仅把 walldiag 换成 icondump2 (读 icondiag2.log → /dev/console 慢速)

## v98 dylib 新增
- 全局 rid (atomic) + pid + tid(pthread_self)；ISGenerationRequest generateImage/generateImageReturning… 包住设 tls_rid/tls_group；
- bundle 识别优先 KVC bundleIdentifier/bundleID（递归 request.icon），description 只兜底 → 不再依赖描述串；
- 组: AppStore, MobileStore, MobileSafari, FindMy, FaceTime, other; 各组普通日志100行限额；REQ/CACHE/错误用 ilogi 不受限额；
- request: descriptor 原样 desc + appearance/appearanceVariant/scale/size/platform/contrast/vibrancy/digest；bundle；
- CUI: 在 log_tree 中识别 CUINamed* 类，打 class+name/frame/opacity/blendMode/blurStrength/hasLightingEffects/gradientOrColorName/fillColor/mask/hasSpecular；
- 实际 size 不限定 60x60；同 v97 的所有 hook 保留。
