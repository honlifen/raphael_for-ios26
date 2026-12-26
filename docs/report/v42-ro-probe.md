# V42 只读根卷探针（v36 内核，菜单 4「UFS 8 CPU root read-only logs」）：mount-phase-1 panic

视频 report/v42-ro-probe.mp4（4.82s，1080p）。`fastboot boot raphael-v42-entry.img`（sha 5760340c…）→ 选第 4 项。

## 关键日志（按屏）

```
com.apple.xpc.launchd|… (fsck) <Notice>: Doing boot task
exec fsck
failed to get filesystem info
fsck: not booting main or diagnostic OS. Skipping fsck on OS container
com.apple.xpc.launchd|… (mount-phase-1) <Notice>: Doing boot task
exec mount
…
failed to get filesystem info
mount: data volume missing, but not required in env: 0
vnode_create_internal: alias vnode (vid = 783177447) is in state of change (start) …
vnode_create_internal: alias vnode (vid = 783177447) is in state of change (end) …
exec mount_hfs
GetMasterBlock: Error 16 opening /dev/ufsroot0
mount_hfs: error on mount(): error = -1.
mount_hfs: Read-only file system
mount: / failed with 1
pid 3 exited -- no exit reason available -- (signal 0, exit 1)
Failed to generate core file for pid: 3: error 1, took 0.000 seconds
SWEET: critical exit: mount[3] exited (signal 0, exit status 1)
```

随后 panic（cpu 5）：`panic(cpu 5 caller 0xfffffe00079fed4c): mount[3] exited -- no exit`；`reason available -- (signal 0, exit status 1)`；`handshake structure not initialized`；Panicked task pid 3: mount；backtrace `0xfffffe00073cf16c … 0xfffffe00079fed4c`。CPU event history 到 PLATFORM_PANIC。

## 判读

- 无 `rootrw=1` → 根卷以 MNT_RDONLY 挂上；`fsck` boot task 因“not booting main or diagnostic OS”跳过。
- launchd 的 boot task **`mount-phase-1` 执行 `/sbin/mount`**（`exec mount`）→ `exec mount_hfs` → 想对 `/` 做挂载/重挂（`mount: / failed with 1`）→ **`mount_hfs: Read-only file system`** → pid 3 `mount` 退出 1 → `SWEET: critical exit: mount[3]` → **内核 panic（critical process exited）**。
- 结论：**不能单纯去掉 rootrw=1 来让根只读**——iOS 的 mount-phase-1 会把 `/` 重挂读写，失败即 panic。
- 下一步（更轻路线）：保留 rootrw=1 让 mount-phase-1 成功，再 (a) 只拿掉 `ufsrw=1` 看写失败的反应（V43 探针），(b) 内核移植 K90 ramfs 并挂 /private/var（真正的只读根 + 内存 var）。
