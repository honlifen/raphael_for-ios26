# BUILD-REPORT (V101-STABLE)

## 1. 整合方式
**root-v31j 完整根卷 + 最终稳定 SWBLOB（同镜像内）**，未做离线 HFS 写入合并。

理由：本机没有可可靠保留 HFS 元数据（UID/GID、扩展属性、符号链接、目录结构）的离线写工具；
强行离线合并风险高于收益。任务允许该方案。

- blocks `[0x000000, 0x700000)` = root-v31j HFS 根卷，**逐 chunk 原样复制**（28 GiB）
- blocks `[0x700000, 0x800000)` = DONT_CARE 空隙（4 GiB，位于 HFS 之外）
- blocks `[0x800000, 0x80A424)` = RAW SWBLOB1（172,113,920 B，270 entries，hash `d1641215ae33526b`）
- blocks `[0x80A424, 0x80B424)` = 尾部 DONT_CARE 填充（16 MiB，不产生写入）
- `total_blocks = 0x80B424`（8,434,724 块 = 32.18 GiB），chunks = 42,481

## 2. 稳定层内容
= 已实机验证的 v96 union（276 条目）**减去 6 个诊断/实验残留**：

| 删除项 | 原因 |
|---|---|
| `/usr/local/lib/libhot_wall18.dylib` | v18 图标诊断 dylib，无引用 |
| `/usr/local/lib/libhot_wall19.dylib` | v19 图标诊断 dylib，无引用 |
| `/private/var/local/wall-v17.log` `wall-v18.log` `wall-v19.log` | 诊断日志 |
| `/private/var/local/wallpaper-cache-invalidate` | 一次性缓存失效 flag；全新根卷无需 |

保留且**必须保留**的运行依赖：`libhot_sysfix.dylib`（inject.conf + HotAuth/hotauthd 引用）、
`libhot_appfix.dylib`（HotAuth/hotauthd 引用）。
保留但**未被引用**（v96 既有、惰性）：`libhot_media/wallfs/wallpng/poster.dylib`，见 KNOWN-ISSUES。

正式组件核对：
- `/private/var/local/inject.conf` = 285 B 原版，sha256 `3476a8c7…2e498e`（仅 6 行 libhot_sysfix）
- `/private/var/local/bin/walldiag` = wallcacheguard v2，67,424 B，sha256 `9a09b27b…e2b421`
- 无 libhot_icondiag / libhot_tuagents / icondump / mtl2-tu-debug / mtl2-env / TU_DEBUG / sysmem 配置

## 3. 8 MiB / 32 GiB 地址错误的防范
`sweet-blob=0x800000` 是 **4096 字节逻辑块号**（内核 `sweet_ufs_part_read(blk4k,…)`），
因此 blob 位于字节偏移 `0x800000 × 4096 = 0x800000000 = 32 GiB`。
构建脚本中 `BLOB_BLOCK` / `ROOT_BLOCKS` / `BLK` 全部显式区分 **block_index / byte_offset / block_count / byte_size**，
所有偏移用 64 位整数；独立验收脚本重新解析最终 sparse 并断言：
- logical block `0x800000` 内容为 `SWBLOB1\0`
- 字节偏移 `0x800000000` 同上
- logical block `0x800`（8 MiB）**不是** blob
- HFS 区 `[0,0x700000)` 与 root-v31j 逐块一致（抽查 8 个块）
- blob 区间与 HFS 区间无重叠

## 4. 0700 目录权限错误的防范
内核 `sweet_apply_blob()` 对 **已存在目录也会 setattr 成 blob 中的 mode**，
v99-icondump 曾因 overlay 目录是 0700 把 `/private`、`/private/var` 变成 root-only，导致全系统 EACCES + panic。
本轮：
- overlay 树所有目录在打包前强制 `chmod 0755`
- 独立验收断言 **所有 dir entry == 0755**（`all dir entries 0755` PASS）
- `scripts/check_blob_modes.py` 作为发布前置守卫
- 未使用任何无条件递归 chmod 777；`/private/var/local` 的 0777 由内核 `sweet_ensure_dir_mode` 负责

## 5. 旧 blob / 旧 stamp 处理
- 初始 HFS（root-v31j）内 **不存在** `.blob-stamp`（验收项 `initial HFS contains no .blob-stamp` PASS）
  → 首次启动必然执行 `sweet_apply_blob()`，不会因 stamp 命中而跳过
- 32 GiB 处的历史残留 blob：本次 RAW chunk 从 block `0x800000` 起整段覆盖；
  内核只读 header 的 `total_size`，超出新 blob 尾部的旧数据不会被读取
- **修正（2026-12-24 20:30）**：v96 union 的 blob 为 **172,257,280 B**，比 V101 的 **172,113,920 B** 大
  **143,360 B**（V101 删除了 6 个诊断条目）。因此**不能**断言「历史 blob 均不大于新的」——
  若设备上残留的是 v96 union blob，其尾部会超出 V101 blob 末尾 143,360 B。
  内核按 header 的 `total_size` 读取，尾部残留通常不影响本次解析，但该事实必须如实记录；
  之前报告中的相关断言已作废。

## 6. 历史「full 镜像必须补刷小层」问题
事实：`userdata-full-v2-fixed.simg` 主机端布局正确，但单刷后设备仍读到旧 73728/7 blob，
补刷 `wallpaper-union-restore-v2.simg` 后才恢复。
本轮**未宣称已解决**：
- 主机侧做了 fastboot 分片模拟（26 个 session，覆盖完整无缺口，blob 落在 session 25/26）
- 尾部加了 16 MiB DONT_CARE，但**并未**把 blob 移出最后一个 session（验收项标为 INFO）
- **实机单刷行为标记为 UNVERIFIED**，需一次真实 flash + 首启 `SWEET BLOB:` 日志确认
- 若单刷未生效，ROLLBACK.md 提供同内容的小层作为备用（不改变两个镜像的正式流程）

## 7. boot.img
直接复用已验证的 `raphael-v56-entry.img`（sha256 `cc18e285…5c87d`），未重编内核、未改 GPU 驱动、未加实验补丁。
结构核验：Android boot 镜像，payload 为 gzip，解压 36,700,272 B，内含
`Raphael V56 GPU XNU` 菜单、`RAP.BIN`、`rd=ufsroot0 ufsrw=1 rootrw=1`、全部 5 个菜单项均带 `sweet-blob=0x800000`。
→ **根文件系统来自 userdata 分区（ufsroot0），boot.img 不携带根卷**，因此双镜像部署成立，未发现其他分区依赖。
