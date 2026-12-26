# V101C DESIGN — SWBLOB 属主修复 / 首次初始化条件 / S2CR 纠正 / 最小变量实验（2026-12-25，仅设计，未编译、未刷机）

## 0. 先更正上一轮的一个事实错误
- `/System/Library/LaunchDaemons/com.apple.mobileactivationd.plist`: **UserName = root**
- `/System/Library/LaunchDaemons/com.apple.SpringBoard.plist`: **UserName = mobile (501)**
→ 属主 0:0 不会用 EACCES 卡 root 的 mobileactivationd（root 不受 mode bits 限制）；它卡的是
mobile 身份的进程（SpringBoard 等）。上一轮"mobileactivationd 以 501 运行"的说法作废。

---

## 任务一：通用 SWBLOB 属主修复设计（v2 格式，向后兼容）

### 1.1 现状（源码事实，行号为 gpu-audit/xnu-final/bsd/vfs/vfs_syscalls.c）
- v1 条目头 16 B：`u16 path_len[0:2] | u16 mode[2:4] | u8 type[4] | 3 pad[5:8] | u32 size[8:12] | 4 pad[12:16]`
  → 没有任何 uid/gid 字段（7 个 pad 字节未用）。
- `sweet_apply_blob()` 16138 起：
  - type==1 目录（16226-16235）：无论是否已存在，都 `sweet_ov_setattr(path, mode?mode:0755, 0, 0)`（16234）
  - type==0 文件：`swb_stream_file(path, fsize, mode?mode:0644)`（16100）→ 先 `sweet_vfs_unlink(path)`（16106）
    → `vnode_open(O_CREAT|O_TRUNC, mode)` → 写完 → `sweet_ov_setattr(path, mode&07777, 0, 0)`（16131）
  - type==2 symlink：`sweet_vfs_symlink`，不 setattr
- `sweet_ov_setattr()` 15696-15709：**void**，`vnode_lookup(VNODE_LOOKUP_NOFOLLOW)` 失败静默返回，
  `(void)vnode_setattr(...)` 返回值被丢弃 → **属性设置失败没有计入 errs**（errs 只看 write/symlink）。
- 效果：271 条目全部被强制成 uid=0 gid=0；22 个已存在条目被改（明细见任务二）。
- 对比：tar overlay 路径 `sweet_apply_overlay()`（15895）自己带 uid/gid（tar header），本来就会还原属主 → SWBLOB 路径缺这一步。

### 1.2 v2 条目格式（仍 16 B，完全复用 v1 的 pad 字节；header 80 B 不变，version=2）
```
u16 path_len  [0:2)      （同 v1）
u16 mode      [2:4)      （同 v1；flags 未置时照用）
u8  type      [4]        （0 文件 / 1 目录 / 2 符号链接）
u8  flags     [5]        NEW
u16 uid       [6:8)      NEW
u32 size      [8:12)     （同 v1）
u16 gid       [12:14)    NEW
u16 reserved  [14:16)    NEW (=0)
```
flags:
- bit0 `SWB_F_PRESERVE_OWNER`：目标已存在 → 不改 uid/gid（保留磁盘上的原值）
- bit1 `SWB_F_PRESERVE_MODE` ：目标已存在 → 不改 mode
- bit2 `SWB_F_OWNER_EXPLICIT`：uid/gid 字段是权威值（非 0 时必须显式置此位，防误写特殊属主）
- 其余位保留必须为 0。

兼容性:
- 新内核：`hdr.version==1` → 完全走旧代码（行为与现在一致）；`version==2` → 新语义。
- 旧内核读 v2：`hdr.version != 1` → 打印 `SWEET BLOB: no valid header at block ...` 并 return（不破坏）→
  v2 必须配套新内核一起刷（发布成对）。
- v2 不改变 `hdr_size`(80)/`total_size`/`entry_count` → **blob 大小仍 172,113,920 B、blocks 42,020 → total_blocks 0x80A424 不变 → -S 667306064 边界不变**。

### 1.3 内核行为（拟改，伪代码 / diff 级）
1) `sweet_ov_setattr()` 改为 `static int` 并返回 `vnode_setattr` 结果：
```c
-static void sweet_ov_setattr(const char *path, int mode, uid_t uid, gid_t gid)
+static int  sweet_ov_setattr(const char *path, int mode, uid_t uid, gid_t gid)
 {
   ...
-  (void)vnode_setattr(vp, &va, ctx);
-  vnode_put(vp);
+  int err = vnode_setattr(vp, &va, ctx);
+  vnode_put(vp);
+  return err;
 }
```
2) 新增 `sweet_ov_getattr(path, &uid, &gid, &mode)`：`vnode_lookup(NOFOLLOW)` + `vnode_getattr(VATTR_GET va_uid/va_gid/va_mode)`。
3) `swb_stream_file(path, size, mode, uid, gid, flags)`：
   - **unlink 之前** `sweet_ov_getattr` 存下原 uid/gid/mode（原文件不存在则 exists=0）
   - 写完 close 之后：
     - 若 exists 且 `PRESERVE_OWNER` → 用保存的 uid/gid（否则用条目 uid/gid）
     - 若 exists 且 `PRESERVE_MODE`  → 用保存的 mode（否则用条目 mode）
     - `rc = sweet_ov_setattr(...)`；`rc != 0` → `printf + errs++`（计入）
4) 目录分支（16226-16235）：
   - `exists = (vnode_lookup(path)==0)`
   - `!exists` → `sweet_vfs_mkdir(path, mode)`；然后 `sweet_ov_setattr(path, mode, uid, gid)`（v2）
   - `exists` → 按 flags：PRESERVE_OWNER 不动 uid/gid；PRESERVE_MODE 不动 mode；否则照条目值 setattr
   - `sweet_ov_setattr` 失败 → errs++
5) `errs` 汇总后仍是 `if (errs == 0) 写 stamp`（16275）→ 有任何 setattr 失败就不写 stamp，下次重来。
6) 其它 `sweet_ov_setattr` 调用点（15758 sweet_ov_write_file、15895 overlay）：只按新签名接返回值（overlay 原行为不变）。
7) 符号链接：`sweet_vfs_symlink` 原样（不 chown），保留 symlink 语义；不改。

### 1.4 stamp 与旧逻辑的兼容
- 现在 stamp 内容 = `<payload_hash>\n`（17 B），只比 payload hash，`errs==0` 才写。
- v2 blob 的条目头多了 uid/gid/flags 字节 → payload 变了 → payload_hash 变 → 旧 stamp（f611…）必不匹配 → 会重新应用（正确）。
- 额外保险（防"改逻辑但 hash 不变"的情况）：v2 路径把期望/写出的 stamp 串改成 `<hash>:v2\n`（21 B），v1 仍用 17 B 串。
  读 21 字节比较；旧 17B stamp 不匹配 → 重新 apply。
- 规则：属主逻辑版本变更必须改变"参与 hash 的字节"或 stamp 串；不允许同 hash 下静默跳步。

### 1.5 builder 侧（mkswblob.py → v2）
- 读 `$WORKSPACE/v31j/catalog.txt`（477,356 条，含 uid/gid/mode）：
  - 条目路径在 catalog 中（70 条）→ 取 catalog 的 uid/gid/mode，flags=PRESERVE_OWNER|PRESERVE_MODE（只覆盖内容）
  - 不在 catalog 的新条目（201 条）→ 用**显式表**（不是递归）：
    - `/private/var/mobile/**` 的容器/偏好/SpringBoard 目录 → 501:501（file 0644/0600、dir 0755）
    - `/private/var/db/timed/**` → 266:266
    - `/private/var/containers/Shared/SystemGroup/systemgroup.com.apple.installcoordinationd/**` → 0:0 0755
    - `/private/var/local/**`、`/usr/local/lib/**`、`/System/Library/Extensions/HotMetal2.bundle/**`、`/Library/...` 等 → 0:0（现状）
    - 任何特殊属主必须 `SWB_F_OWNER_EXPLICIT`
  - 禁止：`chown -R 501:501 /private/var/mobile`、`chmod -R 777`。
- 验证：host 端独立解析 v2，断言 (a) 70 已存在条目 after==catalog 原值 (b) 22 个被改条目不再变 (c) 271 条目总量/大小/新 hash 正确。

### 1.6 影响范围 + 风险
- 只动：`bsd/vfs/vfs_syscalls.c`（sweet_ov_setattr 返回 int、新增 sweet_ov_getattr、swb_stream_file 签名+保存元数据、sweet_apply_blob v2 分支）；`tools/mkswblob.py`（v2 写出）；重建 kernel → boot.img。
- 不动：sweet_ufs / SweetFramebuffer / sweet_gpu / SweetAccelerator / 系统二进制 / v31j / 分片参数。
- 风险：v1 路径 100% 原样（不可回归）；v2 需要新内核（成对发布）；setattr 失败进入 errs 会让 stamp 不写（预期行为）。

### 1.7 回滚
- 保留 `build/raphael-v56-entry.img`（cc18e285…）和 `build/v101b-userdata.simg`（a3dddd93…）原样不动；
- 回滚 = 重刷这两个镜像（fastboot flash boot; fastboot -S 667306064 flash userdata）→ 回到 v101b 已知状态；
- 再退 = v96 组合（userdata-full-v2-fixed + wallpaper-union-restore-v2）或 v96-restore.simg。

---

## 任务二：首次初始化文件系统条件（v31j vs 应用 blob 后）

### 2.1 v31j 原始（catalog.txt，477,356 条）
| 路径 | uid:gid | mode | 备注 |
|---|---|---|---|
| /private/var/mobile | 501:501 | 0711 | 只有 31 条子项（空壳）：Library、Media、Applications、.forward |
| /private/var/mobile/Library | 501:501 | 0711 | |
| /private/var/mobile/Library/Preferences | 501:501 | 0755 | |
| /private/var/mobile/Library/Keychains | 501:64 | 0775 | |
| /private/var/mobile/Library/Logs | 501:501 | 0755 | |
| /private/var/Keychains (+Analytics) | 64:64 | 0775 | |
| /private/var/db/timed | 266:266 | 0750 | |
| /private/var/protected/sfanalytics | 64:64 | 0775 | |
| /private/var/containers | 0:0 | 0755 | |
| /private/var/containers/Shared/SystemGroup | 0:0 | 0755 | **空**（无 systemgroup.com.apple.mobileactivationd） |
| /private/var/local | 0:0 | 0777 | |
| /Applications | 0:80 | 0775 | |
| /System/Library/xpc/launchd.plist | 0:80 | 0644 | |
| /private/var/root/Library/Preferences | 0:0 | 0700 | |
- **v31j 里没有**：/private/var/mobile/Library/mad（data_ark）、/private/var/mobile/Containers、/private/var/mobile/Library/SpringBoard
- 31 条 /private/var/mobile 条目中 29 条 mobile 可写（uid 501 有 w）。

### 2.2 应用 v101b blob 之后（catalog→blob 差集：70 已存在 / 201 新；22 条属性被改）
- **被改成 0:0 后 mobile(501) 失去权限的条目**：
  - 6 个 501:501 0600 → 0:0 0600（mobile 读写全失）：
    com.apple.backboardd.plist、com.apple.managedconfiguration.notbackedup.plist、
    com.apple.migration.plist、com.apple.purplebuddy.notbackedup.plist、com.apple.purplebuddy.plist、com.apple.springboard.plist
  - .GlobalPreferences.plist: 501:501 0644 → 0:0 0666（还能读，但属主 root）
  - 目录：/private/var/mobile 501:501 0711→0:0 0755；Library 0711→0755；Preferences 0755→0755(0:0)；
    Library/Keychains 501:64 0775→0:0 0755；/private/var/local 0777→0:0 0755
  - 其它 22 条里的：/Applications 0:80 0775→0:0 0755；/private/var/Keychains(+Analytics) 64:64→0:0；
    /private/var/containers/Bundle 33:33→0:0；/private/var/db/timed 266:266 0750→0:0 0755；
    /private/var/protected/sfanalytics 64:64→0:0；/private/var/root/Library/Preferences 0700→0755；
    /System/Library/xpc/launchd.plist 0:80→0:0
  - 新建 201 条全 0:0（含 /private/var/mobile/Containers/**、/private/var/mobile/Library/SpringBoard/**、
    /private/var/db/timed/... 等 **原本应属 501/266 的目录也成了 0:0 0755**）
- **会出现的文件系统错误（可从元数据直接判）**：
  | errno | 触发者 | 例子 |
  |---|---|---|
  | EACCES | 501 身份（SpringBoard 等） | 在 /private/var/mobile 或 Library（0:0 0755）里 mkdir 新目录 → 无 w；读 6 个 0600 0:0 plist → 无 r；写 Library/Preferences |
  | EACCES | 501 | /private/var/mobile/Library/Keychains 0775→0755 → 无 w |
  | ENOENT | 任意 | /private/var/mobile/Library/mad 不存在 → data_ark 读不到（PreSydroDataMigrationCompleted 缺省 false） |
  | ENOENT | mobileactivationd(root) | /private/var/containers/Shared/SystemGroup/systemgroup.com.apple.mobileactivationd 不存在（_copy_ucrt_path 需要一个 group container） |
  | EROFS | — | 无：root 卷 mount rw（ufsrw=1/rootrw=1） |
  | EPERM | — | 未发现来源 |
- **重要限制**：mobileactivationd 是 root（UserName=root）→ 0:0/0600 不阻断它读；它唯一相关的是 ENOENT（mad、systemgroup 容器）。
  SpringBoard= mobile → 才受 0:0 权限影响。所以"属主冲突→mobileactivationd"这条因果**未成立**（上一轮的推断过强）。
  但 SpringBoard（mobile）确实会在 /private/var/mobile 下建目录/读 plist → 可能其 XPC 之前的初始化也失败。
- v96 正常态：v96 union（wallpaper-union-restore-v2，276 条）同样带这 22 条与 mobile 目录/plist；v96 是 HFS 已启动多次后**再**应用小层，
  当时 mobile 的目录/数据库已在早期启动时建好（属主已 501），之后被改成 0:0 也不影响已建对象 → 所以 v96 能进桌面。
  v101b 是 fresh HFS 第一次就整批应用 → 该建的对象还没建，且父目录已 0:0 0755 → 没法建 → 差别在此。

---

## 任务三：S2CR 语义纠正（撤回上一轮 "bypass" 说法）
- 本机 `uefi/Platforms/AndromedaPkg/Library/QcomMmuDetachHelperLib/QcomMmuDetachHelperLibInternal.h`：
  `S2CR_CBNDX_SHIFT=0, MASK=0xFF; S2CR_TYPE_SHIFT=16, MASK=0x3; S2CR_TYPE_FAULT=2`
  （与 ARM SMMUv2/Linux arm-smmu 定义一致：TYPE 0=TRANS, 1=BYPASS, 2=FAULT）。
- 所以日志的 `s2cr 3` = **TYPE=0 (TRANS)，CBNDX=3** —— 是一条已启用的 stage-2 转换映射（context bank 3），**不是 bypass**。
  上一轮把它解释为 bypass 是错的，撤回。
- 驱动路径（sweet_usb.c 1150-1200）：
  - 遍历 SMR：`m=SMR[i]`；若 valid 且 `((0x140 ^ (m&0x7fff)) & ~((m>>16)&0x7fff) & 0x7fff)==0`
    → `already matches 0x140 (s2cr ...)` → `return -1`（1158-1160）
  - 同循环里 `if (((c >> 16) & 3) == 0) used[…] |= …` → 它也是用 `(x>>16)&3` 判 TYPE → 与上面一致（TRANS 算 used）
  - 它没有"复用现成匹配 SMR / 检查那个 CB 是否有效"的分支 → 直接失败
  - `sweet_usb_gadget_start()` 1348：`ud_smmu_setup(...)!=0` → 1376 printf → **return**（在 DWC3 软复位/GCTL/event buffer/TRB 之前）
    → **USB gadget 完全没启动**（不是 enumerate 失败）。
- 提示：这条 SMR4 0x80000140 / s2cr 3 可能是之前某次启动自己的 `ud_smmu_setup`（mode 0 会写 `(1u<<31)|0x140`）留下的（SMMU 未随 warm reboot 复位）；只读确认无法做到（需要 QEMU/寄存器 dump）。**不改写 SMMU 映射**。

---

## 任务四：最小变量对照实验 v101c（设计，未执行）
### 4.1 不变的（全部锁定）
v31j 根卷（sha 218aa74b…）· v101b overlay 的 271 条文件内容/大小/sha（同字节）· GPU 驱动（HotMetal2/Turnip 不改）·
blob 起始 block 0x800000（32 GiB）· fastboot -S 667306064 · total_blocks 0x80A424 · 271 entries ·
SpringBoard 与其他系统服务二进制。
→ 因为 v2 只改条目头内填的 7 个 pad 字节（加 flags/uid/gid），**blob 总字节数不变（172,113,920）→ 分片边界同**。
### 4.2 唯一改变的变量
「overlay 文件系统 metadata 处理机制」：
1. kernel 1 个文件的小改（1.3 的 sweet_ov_setattr→int / sweet_ov_getattr / swb_stream_file 保存/恢复 / sweet_apply_blob v2 分支）
2. 用 v2 blob（同上文件内容，只有条目头 metadata 字段 + flags）
= "v101c"：同一 v56 boot 重新编（新 boot.img）+ 新 userdata.simg。
### 4.3 对照/步骤（先 host 后上机；本轮不刷）
- host：改源码 → 编译新 kernel → 打新 boot.img → build v101c blob/userdata → 独立验证：
  逐条目 assert：存在条目 after==catalog 原值；新条目 uid/gid 按显式表；271/总大小/hash 打印。
  预检 -S 667306064 仍给出 32 session、最后 session = DONT_CARE×0x800000 + RAW blob字节（用真实 libsparse 探针）。
- 上机（待用户授权）：`flash boot(new) + flash -S 667306064 userdata(v101c)` → boot 菜单 1 → 抓首启日志。
### 4.4 预期成功判据（全部）
1. `SWEET BLOB: block 0x800000 size 172113920 entries 271 hash <newhash>`（newhash ≠ f611e969…）
2. `SWEET BLOB: done entries 271 files … errs 0` 且新 stamp `<hash>:v2`
3. `CRASH mobileactivation` 循环消失（或不再在 +0x3219b4）
4. SMP 90 s: SpringBoard t0 不再卡在 `_mach_msg2_trap`/NSXPCConnection sync wait；出现 `SWEET SURF: SpringBoard create…`
5. 出现锁屏（同 v96），GPU/Wi-Fi/壁纸/图标 1~3 次重启后恢复
6. 重启 2 次 → 打印 `SWEET BLOB: stamp up to date`（v2）不再重写
### 4.5 回滚
- 刷回 `raphael-v56-entry.img`（cc18e285…）+ `v101b-userdata.simg`（a3dddd93…）→ 回当前状态。
- 再退：v96 组合。
### 4.6 若 v101c 仍失败，判读
- 若 crsah 消失但桌面没起 → 继续看 SpringBoard stack（SMP）；若 mobileactivationd 仍崩 → 属主不是根因（转 ENOENT/venv 等另查）。
    若 t0 不再 XPC wait 但 new 错误 → 新的信息。
