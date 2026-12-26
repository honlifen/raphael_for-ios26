# V43 探针（rootrw=1，去掉 ufsrw=1）：能到锁屏，但 HFS 报大量不一致

VID_20261222_134636.mp4（37.1s，1080p）。`fastboot boot raphael-v43-entry.img`（d2272974…）→ 第 4 项「UFS 8 CPU rootrw no ufsrw logs」。

时间线（视频时间）：0–13s 启动日志 → 14–16s 苹果 logo → 16–33s 用户态日志 → **34s 锁屏（9:46 Tue Dec 22）**；红条回来了（1080×2340/sweetfb_native=1 基线）。

关键日志：
- `hfs: BlockMarkFreeInternal() trying to free unallocated blocks on volume iOSRoot (<6132300, 1>)`
- `hfs_mark_inconsistent: Runtime corruption detected on iOSRoot, fsck will be forced on next mount.`（多条）
- `hfs_vnop_readdir: repairing valence to non-zero!`（极大量重复刷屏）
- `rename retry limit due to ERECYCLE reached`

判读：`ufsrw=0`（UFS 块设备拒写）下 mount-phase-1 过了（rootrw=1），**能走到锁屏（34s）**；
但 HFS 层的内存态写操作照样做、块写入失败 → 反复报 BlockMarkFreeInternal / mark_inconsistent / readdir 修复 valence 刷屏 → 文件系统在内存中越写越乱。
说明“靠块层拒写来保只读”不可行：系统能到锁屏但卷状态已被 HFS 层改乱（磁盘内容理论上未变）。
