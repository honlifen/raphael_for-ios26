# v99 崩溃根因: 我的构建 bug — v99-icondump.simg 的目录 entry mode=0700

## 现象
v99-icondump 启动后: 大量进程 `couldn't dlopen /usr/lib/libobjc-trampolines.dylib (errno=13, not in dyld cache)`,
SpringBoard[184] SIGTRAP → "Too many corpses" → rebooting due to critical process crashes →
`Couldn't create directory at /var/mobile/Library/Caches/MappedImageCache/Persistent (no permission)` →
devicerecoverytool crash → panic `Halt/Restart Timed Out @IOPlatformExpert.cpp:804`。

## 根因(已证实)
内核 `sweet_apply_blob()` 对 type==1(目录) entry **无论目录是否已存在都会 setattr 成 blob 里的 mode**:
    if (type == 1) { ...; sweet_ov_setattr(path, mode ? mode : 0755, 0, 0); }
而我构建 `v99-icondump.simg` 时漏了给 overlay 目录 chmod 0755, 结果 entry 是:
    DIR 0700 /private
    DIR 0700 /private/var
    DIR 0700 /private/var/local
    DIR 0700 /private/var/local/bin
→ 开机后 /private 与 /private/var 变成 root-only 0700 → 非 root 进程无法穿越 → EACCES(13) → 全线崩溃 + panic。

## 审计结果 (check_blob_modes.py)
- BAD(0700): v99-icondump.simg, v97-icon-diag-rollback.simg  ← 之前我把它当回滚包推荐, 实际会再次弄坏系统, 已作废
- OK(0755): v97-icon-diag / v97-icondump / v98-icon-trace / v98-icondump / v99-tuagents-sysmem / v100-icon-trace
- v96 union 里 /private /private/var /private/var/local /private/var/local/bin /usr /usr/local /usr/local/lib 全是 0755 → 原始状态确认

## 恢复
- v96-restore.simg: 73,780 B, total_blks 0x800012, sha e40666a112005d3ebcaace2b8242993491c798f8797991813c56386a6ec2d9e1
  = DIR 0755 ×4 (/private, /private/var, /private/var/local, /private/var/local/bin)
    + /private/var/local/inject.conf 285B (无 icondiag/tuagents)
    + /private/var/local/bin/walldiag = wallcacheguard v2 67,424B (sha 9a09b27b…, 无 flag → 空跑)
  → 回到 v96 稳定状态, 同时把被改坏的目录 mode 修回 0755。
- v99-icondump-fixed.simg: 73,780 B, sha 6af10d6c231605d9f214bff927a76168c05dbc696a3b9057a7c750014efbe35a (icondump3 + 0755 目录), 需要读 v99 日志时用
- 新增守卫脚本 gpu-audit/check_blob_modes.py: 任何小层构建后必须跑, 目录非 0755 直接 fail

## v99 SYSMEM 结论(有效但未完成对照)
- 已证实生效: `TUAGENT constructor pid=233 prog=iconservicesagent TU_DEBUG_before=[(unset)]` →
  `TU_DEBUG_after=[sysmem,nocb,startup]` → Turnip 侧 `TU: info: TU_DEBUG=0x800000009` + `Created an instance` +
  `Found the NativeAdreno kernel client.` (位: STARTUP=1|SYSMEM=8|NOCB=0x800000000)
- 但该次启动随后崩溃, **没有拿到 AppStore/MobileStore 的重新生成记录**, 所以 GMEM 仍未排除。
- pid 不一致: TUAGENT=233 vs ICONDIAG2 iconservicesagent=235 → 需确认是否进程重启/日志跨启动。
