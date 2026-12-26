# V39 只读 HFS 扫描 —— V36 console 启动并关机后（恢复后复扫）

2026-12-22 11:3x 用户照片（[v39-rescan-after-v36.jpg](v39-rescan-after-v36.jpg)）。
`fastboot boot raphael-v39-entry.img`（f7ba5196…）选 1。

| 项目 | 恢复前（V39 实机，脏卷） | 恢复后 + V36 console 启动后 |
|---|---:|---:|
| SCAN STATUS | 0 | 0 |
| CATALOG NODES | 15872 | 7168 |
| HEADER FREE | 1691758 | 2153354 |
| BITMAP FREE | 1691723 | 2152488 |
| 差 | 35 | **866** |
| UNALLOCATED | 5 | **0** |
| OVERLAP | 1 | **0** |
| AFFECTED FILES | 5 | **0** |

- 干净 v31 底卷（host 直接算，未上机）：HEADER FREE = BITMAP FREE = 2241472，差 0。
- 判读：之前最危险的“引用位图空闲块 / 共享块”异常（UNALLOCATED 5、OVERLAP 1、5 文件）消失了，AFFECTED FILES 0。
- 但 HEADER FREE 与 BITMAP FREE 又差 866（干净底卷差 0；恢复前差 35）。这次不是结构性引用错误（无 UNALLOCATED/OVERLAP），更像卷头 freeBlocks 计数没跟上（本次是长按电源 10 秒硬断电，不是正常卸载）。
- 待验证：是否硬断电造成；尝试正常界面路径关机后再扫一次；若仍涨需要记录。
