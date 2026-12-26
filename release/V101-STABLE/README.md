> **注意：V101-STABLE 的 `userdata.simg` 已删除（单刷实机证伪，被 v101b 取代）。**
> 详见 `SUPERSEDED.md`。本目录仅保留 `boot.img` 与历史文档。

# V101-STABLE — Redmi K20 Pro (raphael) iOS 26.5.2 (23F84) 整合发行版

仅需两个镜像：

| 文件 | 大小 | SHA256 |
|---|---:|---|
| `boot.img` | 11,161,600 | `cc18e2856039a35060b4b389c9f55ddb388b0c9a6f9c97cdcbf4509c48e5c87d` |
| `userdata.simg` | 20,324,610,984 | `2055af147df4b77b63fe599e889e67fd9d0f5027db55a9d9bae80091d7725636` |

## 刷机（未在本轮实机执行，需用户确认）

```
fastboot flash boot     boot.img
fastboot flash userdata userdata.simg
fastboot reboot
```
→ 出现「Raphael V56 GPU XNU」菜单 → 选 **1「GPU console (staging)」**。

首次启动控制台应出现（用于核对单刷是否生效）：

```
SWEET BLOB: block 0x800000 size 172113920 entries 270 hash d1641215ae33526b
SWEET BLOB: done entries 270 files ... dirs ... links ... errs 0
```
`hash` 必须等于 `d1641215ae33526b`；若不是（例如仍是旧的 73728/7），说明单刷未覆盖 32 GiB，见 ROLLBACK.md 的备用小层。

## 目录

- `SHA256SUMS` — 两个镜像的校验和
- `BUILD-REPORT.md` — 整合方式、地址/权限防坑、历史问题处理
- `VALIDATION-REPORT.md` — 独立验收 39 项结果（37 PASS / 0 FAIL / 1 INFO / 1 UNVERIFIED）
- `FEATURE-MANIFEST.md` — 功能与文件映射（已验证 / 未单独验证 / 已知历史问题）
- `FILE-MANIFEST.json` — SWBLOB 270 条目的 path/type/mode/size/sha256
- `KNOWN-ISSUES.md` — 已知问题与未验证风险
- `ROLLBACK.md` — 回滚方案
- `scripts/` — `build_boot.sh` `build_userdata.py` `verify_release.py` `check_blob_modes.py`
