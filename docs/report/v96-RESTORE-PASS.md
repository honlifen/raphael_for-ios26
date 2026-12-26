# v96-restore 恢复验证 (2026-12-24 18:32)

镜像: v96-restore.simg 73,780 B total_blks 0x800012 sha e40666a112005d3ebcaace2b8242993491c798f8797991813c56386a6ec2d9e1
内容: DIR 0755 ×4 (/private, /private/var, /private/var/local, /private/var/local/bin)
      + /private/var/local/inject.conf 285B (无 icondiag/tuagents)
      + /private/var/local/bin/walldiag = wallcacheguard v2 67,424B (9a09b27b…)
录屏: report/v96-restore-boot-rec.mp4 (57.87s)

## 结果
- V56 菜单 1 GPU console (staging) ✅
- dlopen errno=13 刷屏: 未复现 ✅   SpringBoard SIGTRAP: 未复现 ✅   kernel panic: 未复现 ✅
- GPU: SWEET GPU 5s: 1 submits (0 missed) ✅
- Wi-Fi: scan 2 done → 16 networks, 25 beacons ✅
- 锁屏壁纸(蓝绿) + 时钟 + 日期 正常显示 ✅
- SWEET BLOB done 行: 约 1.7s 出现, 画面模糊未能逐字核对 (errs 未确认)
- 桌面图标: 录屏结束时未解锁, 待确认

## 结论
0700 目录权限 = v99 崩溃根因, 已修复并恢复 v96。
