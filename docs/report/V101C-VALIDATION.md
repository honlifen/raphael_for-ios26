# V101C 主机侧验收（2026-12-25 10:20）

## 产物一览
| 项 | 大小 | sha256 |
|---|---:|---|
| kernel.development.sweet (CI 51704735010) | 21,782,880 | c2c09f9cb72b6dc50fe39bc2f2bc97217c4bc070894af302f1e12965cc898b95 |
| RAP.BIN (apply_nops, 与 CI artifact 一致) | 21,782,880 | 6bea7b020008d8cce7fdd5527d820959342c2fc94b08d83b092f403cd953f49b |
| build/raphael-v101c-entry.img (boot) | 11,165,696 | d550477869b9d2745fb2586b359903e144aaf7b17f097a62cff288d559d4a10c |
| build/v101c-userdata.simg | 20,324,610,972 | cf246309357dbe07239acd6f50ca20e9f3e64a0713690161f3270ebabb67aa65 |
| build/v101c-fallback-small.simg | 172,113,972 | c8d7365b7881d72aa357c2145c25338c2ace7ce68ea683e79cd1e80d17ad6263 |
| gpu-audit/v101c_stable.bin (v2 SWBLOB) | 172,113,920 | dd5b889865ee70bac20b143e0118a7b31388a544e65ab3cf6bf5d4bc54b6de2d |
| v101c payload_hash | — | 002af3fad6c6b5aa (271 entries) |

## 校验
- 云端: GitHub Actions `raphael-kernel.yml` run 51704735010, head f8f4d11 (commit "gpu: 0401 swblob v2 owner/metadata fix"), conclusion success.
  - 新增补丁 `gpu/patches/0401-raphael-swblob-v2-owner.patch` (sha256 8d46cf2d...).
  - 本地 apply_kernel_nops.py 结果与 CI artifact RAP.BIN 完全一致 (6bea7b02...) → NOP 步骤可信。
- boot：v101cimg/pack.py + verify_image.py PASS（内容/ADT/菜单/根卷/五个损坏测试）。boot 11,165,696 B（比 v56 多 4096 B 因内核大了 16,456 B -> gzip 差）。
- xnu 内建: kernel.development.sweet / RAP.BIN 由 CI build（Arm64, 含 0401）。`verify_image` PASS。
- v2 SWBLOB 结构: 271 entries, 16B entry (flags/uid/gid 复用 v1 pad), reserved=0, flags ∈ {0,4}
  (OWNER_EXPLICIT=4: 44 entries; 无 PRESERVE 标志) — p2 与 p1 的 path/type/size/data 完全一致 (0 diff)。
  70 条 catalog 条目 uid/gid/mode 完全等于 v31j catalog（0 mismatch）；201 条 new 用显式表（mobile 501:501、timed 266:266、其余 0:0）。
- 真实 AOSP libsparse @ `-S 667306064`: sessions=32; 最后 session SESSION 31 emitted=172,113,972 raw=1 fill=0 dc=1
  first_data=0x800000 last_data=0x80a423 blob_hdr=1 blob_bytes=172,113,920 complete=1;
  与 v101c-fallback-small.simg 逐字节 identical (sha c8d7365b...). 重建出的 blob sha == v101c_stable.bin ✓
- metadata 预检表: report/v101c-metadata-precheck.tsv (271 rows: path,type,v31j uid/gid/mode,v101b_after,v101c uid/gid/mode,flags,origin)
- 未验证: 设备端 (未刷机)。待用户授权后单刷 boot+userdata 验证。

> 更正（2026-12-25 15:30）：上表 boot 行的 d5504778 是 10:20 第一版（UEFI FULL_CRC 未更新，已弃用）。
> 最终刷入/验证的是 9a01d69c001dba8b47c14732b560cbacc05b5eb490b51279cb904a2e6e26be87；
> 中间版 03c5fbae 亦弃用。见 report/V101C-BOOT-RESEARCH-ROUND2.md §1。
