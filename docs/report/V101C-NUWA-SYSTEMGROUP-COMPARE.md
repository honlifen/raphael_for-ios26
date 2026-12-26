# V101C 第三轮：nuwa SystemGroup / 容器初始化 源码对照（2026-12-25）

## 0. 来源（已读原文，非二手）
- https://github.com/wh1stl3/UniXNU-nuwa/blob/main/docs/nuwa-mobileactivation-migration-20261122.md
- https://github.com/wh1stl3/UniXNU-nuwa/blob/main/docs/nuwa-systemgroup-fix-result-20261122.md
- https://github.com/wh1stl3/UniXNU-nuwa/blob/main/docs/nuwa-seed-ownerfix-20261214.md

nuwa（20H392）要点：
- mobileactivationd SIGTRAP 约每 20s 一次；migration 失败点静态归到 "Failed to copy UCRT path."
- SystemGroup seed（只改 Data seed）：在 `private/var/containers/Shared/SystemGroup/` 下预建 34 个 identifier 目录，
  **没有 MCM metadata plist**；`systemgroup.com.apple.mobileactivationd` 另加 `Library/ucrt`、`Library/dcrt`、`Library/internal`。
  权限是实验假设：container root 0:0/0755，Library 及后代 501:501/0755 → 754 s 内 crashes=0（mobileactivationd 不再崩）。
  但 SpringBoard 仍无帧（仍卡 logo）；此后还有 ls_fixup / madgate_fixup / sb_fixup 等改动才到锁屏。
- ownerfix（20261214）：其 seed 里已有 `/private/var/mobile/Library/MobileInstallation` 和
  `/private/var/mobile/Library/FrontBoard`（空目录 0755，但属主 99:99）→ 修为 501:501 0755。
  之后配合 ls/madgate/sb fixup 到锁屏。

## 1. nuwa SystemGroup 机制 vs raphael v31j 实际目录结构
v31j catalog（477,356 条）中 `/private/var/containers` 全树只有 7 条：
| 路径 | uid:gid | mode |
|---|---|---|
| /private/var/containers | 0:0 | 0755 |
| /private/var/containers/Bundle | 33:33 | 0755 |
| /private/var/containers/Data | 0:0 | 0755 |
| /private/var/containers/Data/System | 0:0 | 0755 |
| /private/var/containers/Shared | 0:0 | 0755 |
| /private/var/containers/Shared/SystemGroup | 0:0 | 0755 |
| /private/var/containers/Temp | 0:0 | 0755 |
→ **SystemGroup 为空（0 子项）**；无 34 个 identifier 目录；无 systemgroup.com.apple.mobileactivationd；
无 Library/ucrt|dcrt|internal。
v101b blob 只在 SystemGroup 下加了 3 条（installcoordinationd 子树）：
`systemgroup.com.apple.installcoordinationd` / `Library` / `Library/InstallCoordination` (0:0 0755)
（还有 SystemGroup 本身一条 0755）。**没有** mobileactivationd 的 systemgroup。
→ v101c 只改 metadata（v2），**不新增路径** → v101c 也不具备 systemgroup.com.apple.mobileactivationd。

## 2. 23F84 容器管理器（主机侧可读到的证据）
- `/System/Library/LaunchDaemons/com.apple.containermanagerd.plist`: 无 UserName（launchd 默认 root），
  args = `--runmode=agent --user-container-mode=fixed --bundle-container-mode=proxy --bundle-container-owner=_installd
  --system-container-mode=proxy --system-container-owner=root --kernel-upcall=yes`
- `/System/Library/LaunchDaemons/com.apple.containermanagerd.system.plist`: 无 UserName（root），
  args = `--runmode=privileged --user-container-mode=none --bundle-container-mode=global --bundle-container-owner=_installd
  --system-container-mode=global --system-container-owner=root --kernel-upcall=no`
- ContainerManagerCommon.framework 字符串：`.com.apple.mobile_container_manager.metadata.plist`（容器根下的 metadata 文件）；
  metadata 字段名：MCMMetadataIdentifier / MCMMetadataContentClass / MCMMetadataPersona / MCMMetadataUserIdentity /
  MCMMetadataInfo / MCMMetadataUUID / MCMMetadataUserManagedAssetsDirName / MCMMetadataVersion / MCMMetadataSchemaVersion /
  MCMMetadataActiveDPClass / MCMMetadataCreator / MCMMetadataMinimal
- 该 framework 出现的 systemgroup id 字串（11 个）：systemgroup.com.apple.installcoordinationd、.codecoveragedata、
  .configurationprofiles、.icloud.findmydevice.managed、.lsd.iconscache、.mobilegestaltcache、.nsurlstoragedresources、
  .ondemandresources、.osanalytics、.pisco.suinfo、.ContainerManagerTest.fixed
  `systemgroup.com.apple.mobileactivationd` 出现在 MobileActivation.framework 字符串中（不是 MCM 的列表）
- 结论：正常流程 = containermanagerd(system) 作为 root 建立/认领 SystemGroup 容器（带 metadata plist）；
  没有 metadata 的目录会被当作 orphan（有 "Deleting orphaned data missing a metadata file at: %@"）。
  v31j 的 Data 是 fresh：这些目录和 metadata 都没有 → 不能假定 MCM 会自动补齐。
  **不能直接照搬 nuwa 的 34 个目录和权限**（版本不同 20H392 vs 23F84）。

## 3. MobileInstallation / FrontBoard：v31j / v101b / v101c 有没有？
- v31j：**没有**。`/private/var/mobile/Library` 直接子项 14 个：Caches, ExternalAccessory, .localized,
  AddressBook, WebClips, Safari, Inboxes, Keyboard, Metadata, Logs, Preferences, Cookies,
  "Application Support", Keychains。无 MobileInstallation、无 FrontBoard。
- v101b blob：**没有**（path 里搜 MobileInstallation/FrontBoard = 0 条）。
- v101c：同 v101b（只改 metadata，无新路径）。
→ 若 23F84 也像 nuwa 那样在 lsd/SpringBoard 初始化时要求这两个目录（及 501:501 0755），我们三份都没有。
  父目录写权限：v101j 的 /private/var/mobile/Library 原为 501:501 0711（mobile 可写），v101b 后被改成 0:0 0755
  （mobile 不能写）→ v101b 下即使有人想创建也创建不了；v101c 把属主/mode 恢复为 catalog 的 501:501 0711。

## 4. 启动服务与 containermanagerd 是否成功初始化
- 22s 首启录屏 OCR 有 `exec containermanagerd_systen`（拼写 OCR） → 已启动；
  64s 录屏有 4× `SWEET Sandbox: containermanager op 7` → containermanager 有活动；
  无 "初始化完成" 类日志可读，**不能证明初始化完成**。
- 依赖：containermanagerd_system (root, global system-container) —— 它要能读写
  /private/var/containers/Shared/SystemGroup；v101b 后该目录 0:0 0755 仍可（root 无碍）。
- 需要对照的独立变量：是否 precreate SystemGroup 目录（含 mobileactivationd 的 Library/ucrt）→
  post-755s crash=0 is nuwa's observation only；我们未复现。

## 5. 独立变量对照实验设计（v101d，待批）
- 保留 v101c：v101b 的 271 条文件中 70 条已存在条目按 v31j catalog 恢复 uid/gid/mode（OWNER_EXPLICIT），201 新建按 explicit table。
- 新增独立变量 = SystemGroup 容器初始化（只在 v101d 加，不改 v101c）：
  * 只加 `systemgroup.com.apple.mobileactivationd` 的目录树（先做最小）：SystemGroup/<id> (0:0 0755)、
    Library (501:501 0755)、Library/ucrt、Library/dcrt、Library/internal (501:501 0755)
  * 另可选 34 个（从 23F84 的 MCM framework 字符串列表 + 框架 entitlement 数据推导；不照抄 nuwa）
  * 不带 metadata plist 的代价要记录（MCM 可能视为 orphan 删掉）。
  * 同 v101c 的 v2 语义（uid/gid/mode 显式，不靠读磁盘 allow）→ 在 fresh v31j 上测试。
- 对照：A=v101c（metadata 修复 alone） vs B=v101d（v101c + SystemGroup seed）——唯一差异是 SystemGroup 目录。
- 判据：B 下 mobileactivationd 是否不再 CRASH（+0x3219b4）、SMP 90s 的 t0 是否不再等 MobileActivation。

## 6. 新录屏复核（两次独立启动一致）
用户给：slide 0xc63c000, t0 PC 0x23e8f9cd4 → 0x23e8f9cd4-0xc63c000 = 0x2322bdcd4 ✓（= 上次 unslid PC，也是
_mach_msg2_trap+0x8）；MadGate 0x263a3e1bc = 上次 -[MadGate getActivationState:]+0x168 ✓；
SBLockdownManager 0x223ce7318 = 上次 -[SBLockdownManager _setupActivationState]+0x3c ✓；
mobileactivationd relative 0x3219b4 = 上次 _main.cold.8+0x68 brk #0x1 ✓。
→ 两次独立启动完全复现同调用链。
