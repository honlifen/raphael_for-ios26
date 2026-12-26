# BUILD-REPORT (V101B-CANDIDATE)

## 整合方式
root-v31j 完整根卷 + 最终稳定 SWBLOB（同一 userdata.simg 内），未做离线 HFS 写入合并。
- blocks `[0x000000, 0x700000)` = root-v31j HFS，逐 chunk 原样（28 GiB）
- blocks `[0x700000, 0x800000)` = DONT_CARE 空隙（4 GiB，HFS 之外）
- blocks `[0x800000, 0x80A424)` = RAW SWBLOB（172,113,920 B，**271 entries**，payload_hash `f611e969cf4b2a44`）
- **无尾部 DONT_CARE**：`total_blocks = 0x80A424`（= 0x800000 + 42,020），chunks = 42,480

## 与 V101 的差异
| | V101（已删） | V101B |
|---|---|---|
| entries | 270 | **271**（+`/private/var/local/release-v101b.txt` 唯一标记，含 build_id） |
| payload_hash | d1641215ae33526b | **f611e969cf4b2a44** |
| 尾部 DONT_CARE | 16 MiB（total 0x80B424） | **无**（total 0x80A424） |
| 单刷 | 实机证伪 | 待验证（配合 `-S 667306064`） |

## 正式组件核对
- `inject.conf` = 285 B 原版（sha256 `3476a8c7…2e498e`）
- `walldiag` = wallcacheguard v2（67,424 B，sha256 `9a09b27b…e2b421`）
- 无 libhot_icondiag / libhot_tuagents / icondump / mtl2-tu-debug / mtl2-env / TU_DEBUG / sysmem
- 目录权限：全部 dir entry 0755（`check_blob_modes.py` bad=0）
- 保留运行依赖 `libhot_sysfix` / `libhot_appfix`（inject.conf 与 HotAuth/hotauthd 引用）

## 8 MiB / 32 GiB 与 0700 的防范
同 V101：`sweet-blob=0x800000` 是 4096 字节**块号** → 字节偏移 `0x800000000`（32 GiB）；
overlay 目录打包前强制 0755 + 打包后复检；`scripts/check_blob_modes.py` 为发布前置守卫。

## -S 参数（方案 A）
用真实 AOSP libsparse 搜索（步长 4096，范围 172,114,000 … 805,306,368）：
`tested=154588 hits=18770 intervals=38`，最宽有效区间
`[0x278c9050 .. 0x28000050]`（宽 7,565,313 B / 1848 步），取中间值
**`-S 667306064`（0x27C64850）**。
该值 < 推断的设备 max-download-size（0x30000000）且 < fastboot `RESPARSE_LIMIT`（1 GiB）。
