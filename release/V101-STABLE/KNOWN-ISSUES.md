# KNOWN-ISSUES (V101-STABLE)

## 1. 未验证 / 风险
| 项 | 状态 | 说明 |
|---|---|---|
| **单刷 userdata.simg 是否一次生效** | **UNVERIFIED** | 历史上 `userdata-full-v2-fixed.simg` 单刷后设备仍读到旧 blob，必须补刷小层。本轮只做了主机侧分片模拟（26 session、覆盖完整、blob 在 session 25/26）。必须用一次真实 flash + 首启 `SWEET BLOB: block 0x800000 size 172113920 entries 270 hash d1641215ae33526b` 验证。 |
| 尾部 DONT_CARE 填充是否真的降低风险 | 未证明（v101b 方案已暂停） |
| 残留旧 blob 可能比新 blob 大 | 已确认 | v96 union 172,257,280 B > V101 172,113,920 B（差 143,360 B）；内核按 header total_size 读取，尾部残留一般不影响，但需实机核对首启 header | 验收显示 blob 仍在最后一个 session（INFO），填充未改变该事实。 |
| fastboot 分片模拟保真度 | 近似 | 使用 786 MB/session 近似 `max-download-size`，未在设备端回读。 |
| boot 分区容量/加载地址 | 未逐项核验 | 仅核验 ANDROID! 头、gzip payload 可解、菜单与 boot args 字符串存在。 |

## 2. 保留的历史问题（未修，按要求不动）
- **App Store / iTunes Store 图标前景 glyph 异常**（App Store 浅/深都无白色 A；iTunes 浅色丢星、深色正常；「查找」偏白）。
  v98 基线显示异常 App 的 glyph 图层 `opacity=0`、正常 App 为 1；GitHub 上有同症状 Adreno 修复
  （mccding/Snapdragon8Elite-Hackintosh#12 + PR #9，独立 stencil 的 Z/S 单元被 DEPTH6_NONE 关闭）。
  本轮**未**引入任何实验性修复，保留 v96 现状。
- 设置 → 墙纸预览仍为灰卡；设置内原生换壁纸未通。
- GPU staging 仍需 V56 菜单 1；boot 分区即 V56。

## 3. 保留但未被引用的历史组件（惰性）
`/usr/local/lib/libhot_media.dylib`、`libhot_wallfs.dylib`、`libhot_wallpng.dylib`、`libhot_poster.dylib`
在 v96 既有文件集中存在，但 `inject.conf` 与 `launchd.plist` 均未引用，运行时不会被加载。
本轮为保持与已验证 v96 状态一致而保留；后续可在实机验证后移除。

## 4. 构建环境注意事项
- `check_blob_modes.py` 必须在 Ubuntu 侧运行（Android root 桥内没有 python3）。
- 任何新增小层必须经 `safe_build_layer.py` 或等效流程，并跑 `check_blob_modes.py`。
