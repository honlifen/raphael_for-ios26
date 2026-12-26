# V40 只读 HFS 扫描 —— V36 console 启动并关机后（恢复后复扫）

2026-12-22 11:2x 用户照片（[v40-rescan-after-v36.jpg](v40-rescan-after-v36.jpg)，360° 旋转后判读）。
流程：V40 基线扫描 → `fastboot boot raphael-v36-entry.img` 选 4「UFS 8 CPU logs」→ 观察控制台 → 用户长按电源关机 → fastboot → `fastboot boot raphael-v40-entry.img` 选 1。

| 项目 | 恢复后/启动前 | V36 console 启动后 |
|---|---:|---:|
| SCAN STATUS | 0 | 0 |
| CATALOG NODES | 14848 | 14848 |
| CANDIDATES | 105 | 348 |
| SCHEMA HITS | 0 | 1 |
| DB WAL FLAGS | 12 | 39 |
| 531380 MCM PLIST | 0 | 0 |
| 531387 PARENT 450063 | 0 | 0 |

新上榜前两行（本次启动新出现的 SQLite 候选）：

| TAG | EXT | HDR | F | FILE ID | BYTES |
|---|---|---|---|---:|---:|
| SIG | DB | SQL | 0 | 0000477484 | 1150976 |
| REF | WAL | WAL | 0 | 0000477488 | 403792 |

（下面仍是原来的 12 条 ETC DB/WAL 候选，未变。）

判读：
- `SIG DB SQL 0 0000477484 1150976`：SQLite 主库，1,150,976 B，F=0（通过大小/页检查），并触发 SCHEMA HITS（含 `code_signing_info`）。
- `REF WAL WAL 0 0000477488 403792`：对应 WAL（403,792 B），SQLite WAL 魔数匹配，F=0。
- 文件号 477484 / 477488 高于 V31 的 nextCatalogID 477370 → 是这次启动新建的；V31 底卷里不存在。
- 这两个新文件形态符合 **ContainerManager 的 containers/references 数据库**（SCHEMA HITS=1 的 code_signing_info 是容器数据库的特征列）。
  说明干净根卷恢复后容器服务成功建库，不再像 V36 之前那样 `err=10 xerr=8458 SQLITE_IOERR_CORRUPTFS` 崩溃（控制台照片里没见到 CRASH containermanager / 8458）。
- V40 屏幕不打印块计数；是否再出现 HFS 不一致要用 V39 的 HEADER FREE / BITMAP FREE / UNALLOCATED / OVERLAP 屏来比。
