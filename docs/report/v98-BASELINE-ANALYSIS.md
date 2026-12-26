# v98 baseline 分析 (2026-12-24 17:14)

录屏: report/v98-icondump-rec-a.mp4 (32.8s) + rec-b.mp4 (19.7s)

## 采集确认
- pid=228 进程: 全部 hook INSTALLED (ISIconStackComposer / AssetCatalogResource / CompositeResource /
  ICRIconLayer displayIcon:error: / ISIconCache findStoreUnit / ISGenerationRequest generateImage+ReturningRecordIdentifiers), "install done pid=228"
- 图标请求实际尺寸/外观: (64,64)@3x、(40,40)@3x、(24,24)@3x；appearance=0 与 appearance=1 都出现；appearanceVariant=0
- 缓存: CACHE fid=… group=AppStore ret=0 (miss) 多次 → 本轮确实发生了重新生成；REQ2 end … ret=IFCacheImage
- 渲染进程: 图标生成在 pid=228 (iconservicesagent)；SpringBoard 侧只看到 SWEET SURF surface 创建

## 关键发现: 异常 App 的 glyph 图层 opacity=0，正常 App =1
AppStore (异常, 双模式无 A):
  CUIKV name=AppIcon/Group 2        opacity=1  blendMode=9 blur=0.3 hasSpecular=1 hasLightingEffects=0
  LAYS class=CUINamedIconLayerGroup n=6
  CUIKV name=AppIcon_Assets/2.part1 frame={{0,0},{1024,1024}}  opacity=0  blur=0 gradientOrColorName=AppIcon_Assets/Color-17 hasLightingEffects=1
  CUIKV name=AppIcon_Assets/3.part2                          opacity=0
  CUIKV name=AppIcon_Assets/1.back.parts frame={{0,0},{1024,1024}} (背景层, 存在)
MobileStore (iTunes, 浅色丢星):
  CUIKV name=AppIcon_Assets/1.star.dark  frame={{-11,-11},{1044,1044}} opacity=0 blendMode=3 hasLightingEffects=1
  CUIKV name=AppIcon_Assets/1.star       frame={{-11,-11},{1044,1044}} opacity=0 blendMode=0 hasLightingEffects=1
MobileSafari (正常对照):
  CUIKV name=AppIcon / LAYS CUINamedIconLayerStack n=4
  CUIKV name=AppIcon_Assets/Gradient-1
  CUIKV name=AppIcon/Group 3  opacity=1 blendMode=0 blur=0 hasLightingEffects=0 hasSpecular=1, LAYS n=1
  CUIKV name=AppIcon_Assets/2.dial frame={{0,0},{1024,1024}} opacity=1 blendMode=0 blur=0 hasLightingEffects=1 gradientOrColorName=AppIcon_Assets/Gradient-3
FaceTime (正常对照): 多层 opacity=1

## 结论(现阶段)
- glyph 图层 **存在于** layer stack (part1/part2/star/star.dark 都在)，不是资源缺失
- 但异常 App 的 glyph 层解析出 opacity=0，而正常 App 的 glyph 层 opacity=1 → 与"只有底板、没有前景"完全吻合
- 因此失败点大概率在 **CoreUI 图层目录解析/appearance 解析阶段 (opacity 解析为 0)**，早于 RenderBox/GPU；
  与 issue #976 的"离屏全透明"不同（那是 GPU 侧），我们这里数据层就已经是 0
- 待证: 该 opacity 是否为渲染时实际使用值（KVC 读 ivar；同路径在 Safari/FaceTime 读到 1，读法有效）

## 下一步候选
- v99 (已建): iconservicesagent TU_DEBUG=sysmem,nocb —— GMEM A/B（现优先级下降，但可作对照）
- v100 (建议): hook -[CUINamedIconLayerStack/Group/VectorSVGImage _updateFromCatalog:displayGamut:deviceIdiom:appearanceName:]
  打印 catalog/displayGamut/deviceIdiom/appearanceName + 返回 bool；并 MGCopyAnswer 打印
  kMGArtworkDeviceIdiom / kMGArtworkDisplayGamut / kMGArtworkGraphicsFeatureSetClass / ArtworkDeviceScaleFactor
  （issue #976 报告这些 gestalt 在其设备上取不到）→ 验证"rendition/appearance 选择失败导致 opacity 默认 0"
