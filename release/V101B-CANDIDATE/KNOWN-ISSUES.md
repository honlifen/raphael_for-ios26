# KNOWN-ISSUES (V101B-CANDIDATE)

## 未验证 / 风险
- **单刷一次生效**：UNVERIFIED。主机侧已证明 `-S 667306064` 时最后一个 session 与历史生效的小层逐字节相同。
- **4 GiB 中间 skip 溢出**：仅为假设，未证实；不得作为结论引用。
- **max-download-size**：推断为 0x30000000，建议实机 getvar 复核；若实际更小，`-S 667306064` 需重新搜索。
- **必须用 flash.sh**：默认参数会得到 26 session 的不同布局（最后一个 session 夹带 404 个 HFS chunk + 4 GiB 中间 skip）。

## 保留的历史问题（本轮未修）
- App Store / iTunes Store 图标前景 glyph 异常（v98 基线：异常 App 的 glyph 图层 opacity=0，正常 App=1；
  GitHub 同症状 Adreno 修复见 report/GITHUB-RESEARCH-ICON-GLYPH.md）。本轮未引入实验性修复。
- 设置 → 墙纸预览灰卡；设置内原生换壁纸未通。
- 历史上「第三次启动图标才恢复」的现象：本轮验收允许连续三次启动观察。

## 与 V101 的关系
V101 的 `userdata.simg` 已删除（单刷实机证伪），其目录保留为历史记录（见 V101-STABLE/SUPERSEDED.md）。
v101b **不依赖** V101 的任何文件。
