# wallpaper-k90-metal-v1 · 2026-12-23 19:27 · 已构建，未上机

## 1. PosterBoard +0x211510 反汇编定位（23F84 dyld cache）

v68 日志：`CRASH PosterBoard[329] sig 5 code 0x60000001 sub 0x22da42510 slide 0xdae0000`，
`pc 0x22da42510 lr 0x22da42518 sp ... reason ns 2 code 0x5 (none)`。
减 slide（0xdae0000）→ **pc = 0x21ff62510 = PosterBoard.framework (base 0x21fd51000) + 0x211510**。

- `0x21ff62510` 的字 = 0x956c3e78 = **`bl 0x225a71ef0`**（dyld 缓存的 objc_msgSend stub:
  `adrp x16,...; add x16,...; br x16; brk #1`）。→ 撞的是「某条 objc 消息发送/之后的断言」。
- 所在函数 prologue 约 0x21ff624a8（`pacibsp; sub sp, #0x90; ...`）。它引用的日志字符串（0x21ffaa7e8–8a7）：
  `<SnapshotCoordinator-%{public}@-%{public}@> Start` / `Duplicated %{public}@` /
  `Error duplicating: %{public}@` / `End`；还有 0x21ff9d7f0 `failure in %@ of <%@:%p> (%@:%i) : %@`
  （`_os_log` 断言格式）。
  → 该函数属 **PBFPosterSnapshotCoordinator 体系（PBFPosterExtensionStoreCoordinator 的 snapshot coordinator
  流程）**；在它执行到某条 objc 调用后进入异常断言路径。**非导出符号拿不到精确方法名**（export trie 未解析成功；待补）。
- 附近还有 `… Failed to setup snapshot cache` / `Successfully setup snapshot cache` 等串 → 是 snapshot cache
  的设置/重复/失败分支之一。
- v65（diag-v1, PosterBoard 有 Metal）那轮只有 SpringBoard 的线程转储、**没有 CRASH 行**，地址无从比对。
  下一轮（metal-v1）如果还崩，要取 CRASH 行比这 0x211510 是否变了。

## 2. wallpaper-k90-metal-v1 内容（单变量）

`/sdcard/Music/raphael26/build/wallpaper-k90-metal-v1.simg`
**1,228,852 B，sha256 `a612aed688071f317f38dd56fb80f7a0053c3cf495ed41189f08f6d00b4e3aca`**
（300 blocks，12 entries，FNV 960e83c375a08ae8），写 0x800000。

相对 v68 的差异（只有 mtl2-clients 行为变化 + 诊断）：
1. **`/private/var/local/mtl2-clients` 51B**：删掉 `-PosterBoard`（保留 `*`、`-chronod`、`-cameracaptured`、
   `-WidgetRenderer_Default`）→ 只有 PosterBoard 这一行允许拿到 HotMetal2 device。
2. **`/System/Library/xpc/launchd.plist`（635 作业，diag-v2 同版）**：给
   `/System/Library/LaunchAngels/com.apple.PosterBoard.plist` 加 `EnvironmentVariables = {SWEET_MTL2_CONSOLE:1}`
   → PosterBoard 的 HotMetal2 `sm2_logs` 行（`device ... in N ms` / `not listed...`）打到 console；
   其余 634 作业逐键相等。
3. **`/usr/local/lib/libhot_wallfs.dylib`**（69,472B，fs-v1b 那版 + 新加）：
   对 poster 扩展进程（getprogname 含 Poster）`setenv("SWEET_MTL2_CONSOLE","1")` → MercuryPosterExtension 的
   `MTL2[...]` 日志可见（只这些进程，不是全局）。
4. 其余未动：fs-v1b 的 inject.conf（24 appex 名）、walldiag（635 job）、libhot_wallfs TMPDIR 逻辑、
   kernel、GPU、Wi-Fi、图标、userdata。

**回滚**：重 flash `wallpaper-fs-v1b.simg`（345500c5…，v68 状态）；或更早 `tailfix.simg` / `wallpaper-diag-v2.simg`。

## 3. 这轮要看的（对比 v65 / v68 / v69）

- `MTL2[pid PosterBoard]: device … in N ms`（真的拿到金属设备）、`not listed ... no Metal device`（没拿到）。
- `MTL2[... MercuryPosterExtension]` / `SWEET WALL DIAG watch: … appeared` → 扩展起没起、有没有 device、
  有没有 pipeline（`MTL2 ...` 的 pipeline 行）。
- 关键词：`_RB4` / `RGB8_444_2P` / `coordinator` / `CompressedImage` / `MACH_PORT_NULL` /
  `serialization error` / `sampleCount` / `resolveTexture` / `storeAction`。
- 崩溃：能否还出现 `CRASH PosterBoard ... 0x…510` 同样 pc（变/不变）。
