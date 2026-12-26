# V101-STABLE 已被取代（2026-12-24 21:10）

- `userdata.simg`（sha256 `2055af147df4b77b63fe599e889e67fd9d0f5027db55a9d9bae80091d7725636`，20,324,610,984 B）
  **已删除**（用户确认）：实机单刷证伪（32 GiB 处 blob 未写入 → 全死），且已被 **v101b** 取代。
- 本目录保留 `boot.img`（sha256 `cc18e285…5c87d`，仍为当前稳定 boot）与其余文档/脚本，作为历史记录。
- 现行候选：`/sdcard/Music/raphael26/build/v101b-userdata.simg`
  20,324,610,972 B，total_blocks `0x80A424`，chunks 42,480，SWBLOB 271 entries，payload_hash **`f611e969cf4b2a44`**
  （含唯一标记 `/private/var/local/release-v101b.txt`；**无**尾部 DONT_CARE）
- 重建 v101b 只需要：`build/root-v31j.simg` + `gpu-audit/v101b_stable.bin`（均已保留），**不依赖本目录任何文件**。
