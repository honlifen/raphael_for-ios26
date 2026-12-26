# VALIDATION-REPORT (V101B-CANDIDATE，主机侧)

工具：AOSP `platform_system_core` 的 **真实 libsparse**（`sparse_file_import` + `sparse_file_resparse` +
`sparse_file_callback`）+ `fastboot.cpp` / `fastboot_driver.cpp` 源码；本机编译探针。

## 1. 探针与真实 fastboot 的一致性（已证实）
V101 实机 flash 日志的 26 个 session 大小与探针（max_len=0x30000000）**逐个完全相同**：
777214 / 778807 / 776393 / 777270 / 786184 / 765552 / 754528 / 779677 / 785551 / 751480 / 753439 /
785379 / 786375 / 786333 / 778904 / 747484 / 783482 / 786426 / 776406 / 757334 / 779237 / 748140 /
749346 / 776513 / 771169 / 549617 KB。
→ 探针的分片算法与设备上实际使用的 fastboot（35.0.2-OS4.0.3.0.XNMCNXM，sha256 `25a65d9b…571d9`）一致；
→ 同时反推 `max-download-size = 0x30000000`，**已由实机 getvar 证实**（805,306,368）。
发送路径核实：`fastboot_driver.cpp` 用 `sparse_file_callback(s, true, use_crc=false, …)`，
与探针一致；注意 `sparse_file_write()` 会额外按 64 MB 预切块，**不是** fastboot 的发送内容。

## 2. v101b 镜像结构（独立解析）
| 项 | 结果 |
|---|---|
| sparse magic / blk_sz | `ed26ff3a` / 4096 |
| total_blocks | `0x80A424`（8,430,628）= 0x800000 + 42,020 |
| chunks | 42,480；block sum == total_blocks；stream 末尾 == 文件大小 |
| blob 位置 | 最后一个 chunk，block `0x800000`（字节 `0x800000000` = 32 GiB），42,020 块 |
| block `0x800`（8 MiB） | **不是** blob |
| HFS 区 | 与 root-v31j 抽查一致 |
| SWBLOB | magic `SWBLOB1\0` / v1 / hdr 80 / total 172,113,920（4096 对齐）/ 271 entries / payload_hash `f611e969cf4b2a44` |
| 目录权限 | 全部 dir entry 0755（bad=0） |
| 禁用组件 | 无 icondiag / tuagents / icondump / TU_DEBUG / sysmem / 旧 marker |

## 3. 边界模型（用于搜索）已用真实探针校验
C++ 模型复刻 `move_chunks_up_to_len()`（含 `overhead=56`、`len/8` 阈值、`backed_block_split` 按块对齐、
以及 import 阶段 `queue_bb`/`merge_bb` 的**相邻等值 FILL 合并**）。
在 max_len=0x30000000 上与真实探针**逐 session 完全一致**（26 session；emitted、raw/fill/dc 计数全部相同）。

## 4. -S 搜索结果
`tested=154588 hits=18770 intervals=38`；最宽区间 `[0x278c9050 .. 0x28000050]`（1848 步），取中点
**`-S 667306064`**。

## 5. 选定 -S 的真实分片结果（真实 libsparse）
```
sessions = 32
SESSION 31 (last) emitted=172113972 hdr_total_blks=8430628 raw=1 fill=0 dc=1
                    first_data=0x800000 last_data=0x80a423 blob_hdr=1 blob complete
TOTAL blob_bytes=172113920 complete=1
```
即最后一个 session = **DONT_CARE × 0x800000 + RAW × 42,020**，无 HFS 数据、无中间 skip、无尾部 skip。
重建出的 blob sha256 = `67ee2cec…a75127` == `v101b_stable.bin` ✓

## 6. 最后一个 session 与 fallback 小层逐字节比较
| 项 | 结果 |
|---|---|
| 发送字节数 | 172,113,972（两者相同） |
| 整份 sha256 | 两者均为 `8910d756582e7e051dc2997d83dc9ee4e902a8beaf27a484e609871b6f963aed` |
| `cmp` | **IDENTICAL（逐字节完全相同）** |
| sparse header | total_blks 0x80A424、total_chunks 2、checksum 0（相同） |
| chunk 类型/长度/逻辑偏移 | DONT_CARE 0x800000 块 + RAW 42,020 块（相同） |
| RAW 内容 | 相同 |

## 7. 设备只读参数（2026-12-24 21:43 实测）
| getvar | 值 |
|---|---|
| product | raphael |
| unlocked | yes |
| max-download-size | **805306368 (0x30000000)** |
| partition-size:userdata | 0x1BC97FB000 (111.15 GiB) |
| partition-size:boot | 0x8000000 (128 MiB) |
| fastboot sha256 | 25a65d9b96878f84c01689a637b431b6de02c9fdb94f31348c1c6f5cff8571d9 (35.0.2-OS4.0.3.0.XNMCNXM) |

`-S 667306064` < max-download-size 805306368 ✓，且 < RESPARSE_LIMIT 1 GiB ✓；扫描上界正好等于设备上限。
boot.img 11,161,600 B < partition-size:boot 128 MiB ✓。

## 8. UNVERIFIED（不得当作已解决）
| 项 | 状态 |
|---|---|
| 设备单刷一次是否生效 | **UNVERIFIED** —— 主机侧只能证明「送出去的最后一个 session 与历史上生效的小层逐字节相同」 |
| bootloader 是否存在 4 GiB 中间 skip 溢出 | **UNVERIFIED** —— 仅是假设，未取得设备端回读或新旧 blob header 对照 |
| `max-download-size = 0x30000000` | **已实测确认**（2026-12-24 21:43，`fastboot getvar max-download-size` = 805306368 = 0x30000000），与推断一致 |
| 实际 fastboot 发送内容与探针完全一致 | 强证据（26 个 session 大小逐一吻合），但未做设备端抓包/回读 |

## 9. 实机首启证据（2026-12-24 22:06 用户录屏 VID_20261224_220639.mp4，22s）

从录屏逐帧 OCR + 人工核对（/tmp/vf, /tmp/blobline.png, /tmp/hashline2.png）确认：

```
SWEET BLOB: block 0x800000 size 172113920 entries 271 hash f611e969cf4b2a44
SWEET BLOB: 0/271 entries, 0 files, 0 MB, errs 0 [/Applications]
SWEET BLOB: 6/271 entries, 6 files, 6 MB, errs 0 [/Applications]
SWEET BLOB: 250/271 entries, 148 files, 159 MB, errs 0 [.../com.apple.purplebuddy.notbackup.plist]
SWEET BLOB: 258/271 entries, 148 files, 159 MB, errs 0 [/private/var/...]
```

- **单刷一次生效已证实**：设备读到的 header 是新 blob（size 172113920 / entries 271 / hash f611e969cf4b2a44），
  不是旧残留 `d1641215ae33526b` → 配合 `-S 667306064` 的整包单刷把 32 GiB 处的 blob 正确写入。
- 应用过程 errs 0；boot 继续进入 launchd boot tasks、xpcproxy、backboardd、MobileGestaltHelper、
  mobileactivationd、mobileassetd、ReportCrash、transparencyd、configd route add 等正常流程。
- 录屏 22 秒，**未包含**最终 `SWEET BLOB: done entries 271 … errs 0` 行与桌面画面 → 该项仍待用户提供。
- 录屏中出现 `RMX TOUCH: RMI init attempt 5/5 failed, retrying` / `thread exits` 与末尾
  `configd: EXC_GUARD AST … killed signal 9`，需在桌面阶段确认触摸与系统功能是否正常（待用户确认）。
