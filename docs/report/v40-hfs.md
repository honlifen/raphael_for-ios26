# V40 只读 HFS 扫描 —— 干净根卷恢复后、首次启动前

2026-12-22 11:07 用户照片（[v40-hfs.jpg](v40-hfs.jpg)）。刚 `fastboot flash userdata root.simg`（sha256 9d0e6656…6943a，26/26 chunks OKAY 578.8s）之后，用 `fastboot boot raphael-v40-entry.img`（cbbf1a40…06cd069）选第 1 项 Read only HFS check。

| 项目 | 值 |
|---|---|
| SCAN STATUS | 0 |
| CATALOG NODES | 14848 |
| CANDIDATES | 105 |
| SCHEMA HITS | 0 |
| DB WAL FLAGS | 12 |
| 531380 MCM PLIST | 0 |
| 531387 PARENT 450063 | 0 |

列 12 行（TAG EXT HDR F FILE ID BYTES）：

| # | TAG | EXT | HDR | F | FILE ID | BYTES |
|---|---|---|---|---|---|---:|
| 1 | ETC | DB | --- | 8 | 0000002204 | 30736 |
| 2 | ETC | DB | --- | 8 | 0000002324 | 13712 |
| 3 | ETC | DB | --- | 8 | 0000002917 | 62080 |
| 4 | ETC | WAL | --- | 1 | 0000220174 | 0 |
| 5 | ETC | DB | --- | 8 | 0000333979 | 4608 |
| 6 | ETC | DB | --- | 8 | 0000336328 | 5120 |
| 7 | ETC | DB | --- | 8 | 0000336752 | 5120 |
| 8 | ETC | DB | --- | 8 | 0000337399 | 5120 |
| 9 | ETC | DB | --- | 8 | 0000338381 | 4608 |
| 10 | ETC | DB | --- | 8 | 0000339543 | 5120 |
| 11 | ETC | DB | --- | 8 | 0000341999 | 3584 |
| 12 | ETC | DB | --- | 8 | 0000342504 | 5120 |

判读（按 V40 README）：SCAN STATUS 0 = 目录遍历完成。SCHEMA HITS 0 = 没找到 code_signing_info 标记。DB WAL FLAGS 12 = 需复核的 DB/WAL 候选 12 条：11 条 F=8（文件名是 DB 但文件头不是 SQLite/WAL → 文件头不匹配），1 条 F=1（空 WAL 文件）。531380/531387 两项编号核对均为 0（V37–V39 的共享块/空闲块嫌疑在恢复后已不复存在）。V40 屏幕不打印 freeMismatch/unallocated/overlap 计数；但卷是逐字节校验的 v31 干净底卷（root.simg sha 9d0e6656…），扫描 status 0。

补充：11:08 的较清晰照片 [v40-hfs-sharp.jpg](v40-hfs-sharp.jpg) 确认第 3 行 FILE ID 0000002917、第 4 行 FILE ID 0000220174。
