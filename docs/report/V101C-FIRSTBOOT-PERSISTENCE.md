# v101c 首启慢 / 多次启动后变快 — 只读调查与方案设计（2026-12-25 15:45）

## 0. 新证据与优先级（按用户）
- 刚刷完 userdata 的前几次启动：>10 分钟，甚至进不了桌面；
  多次启动后同一套镜像：2–3 分钟进桌面。
  → 是“一次性/累积持久状态”问题（首次初始化 + DB 建库 + 缓存持久化），不是固定静态缺陷。
- 优先级：① 首次初始化/数据库建库/缓存持久化（主） ② GitHub 其他移植的经验
  ③ 只读回收当前 userdata 与 v31j 差分 ④ 可预置 vs 设备专属/激活/密钥 ⑤ 预初始化镜像可行性
  ⑥ 首次建库慢的原因（UFS 随机读、HFS 元数据、vnode 缓存、同步 XPC） ⑦ GPU 延迟发布降为次要。
- 约束遵守：本轮只读、只设计。不刷 userdata、不清缓存、不改系统。

## 1. GitHub 优先检索：其他移植怎么解决首次启动慢
（搜索：first boot slow / LaunchServices seed / iconservices / icon cache / var seed / system group /
 launchd cache / boot cpu 等；读: K90 本地 clone、nuwa 295 篇目录、fajita NOTES）
- **K90 首次开机（=每次开机）**：`docs/analysis/2026-10-31-every-boot-is-first-boot.md`（commit 902fbb8454）
  用 `var_store` 给 /private/var 做“开机种子”（etc/var.seed / dsu store），首次启动后的完整 var 种子
  下一 boot 展开，lsd 用户态 24.5→0.6s、containermanagerd 8.9→0.15s，首个 SpringBoard 就直接有图标；
  种子包含 `systemgroup.com.apple.lsd.iconscache` (57MB)、`PRBPosterExtensionDataStore` (52MB)、
  `PRBPosterExtensionDataStore`、PluginKitPlugin 容器等。
- **K90 图标缓存保留条件**（同 docs）：`-[ISMutableIconCache initWithURL:]` 检查 `com.apple.IconsCache/<UUID>`
  下的 `__cache_info__.ProductBuildVersion == 系统`、属主 `_iconservices`、目录上没有访问控制表（ACL）→
  三条满足才不清空。ACL（`com.apple.system.Security`）的存/恢复是种子必须处理的坑。
- **K90 首次开机 CPU 高**：`docs/analysis/2026-10-31-launchd-jobs-and-boot-cpu.md`
  → 只登记 37 条 launchd 任务导致服务查找重连烧 CPU；`package.py REST=1` 按需登记 691 条中的其余全部
  （去掉 RunAtLoad/KeepAlive）。→ 打开服务注册面也要够。
- **K90 launchd 缓存**：`2026-10-28-ios26-icon-model-and-launchd-cache.md`：
  iOS 26 launchd 用 `/System/Library/xpc/launchd.plist` 缓存，需 boot-arg `launchd_unsecure_cache=1`。
- **K90 跨开机 shader cache**：`2026-11-09-ir3-disk-cache.md`：
  `/private/var/db/annibale-aircache`（598 文件/4.4MB）、`/private/var/db/annibale-ir3cache/<UUID>/mesa_shader_cache`；
  跨 UID 共享要 0777 目录；第二次开机 backboardd 建管线 75→4 次。
- **fajita**：首启慢在 lsd seeding（见前轮）；warm-up guard 让 boot 早期 120s 不发布 GPU设备，
  lsd seeding 过，SpringBoard 才起 → 时序型（非缓存放量）。
- **nuwa**：`nuwa-systemgroup-fix-result-20261122`（34 个 SystemGroup 目录 + mobileactivationd 的
  Library/ucrt|dcrt|internal）、`nuwa-seed-ownerfix-20261214`：lsd seeding 超 21 分钟；还加
  /private/var/mobile/Library/{MobileInstallation,FrontBoard} 501:501 0755。其 seed 思路=预置 /private/var。
- 结论（其他项目通用套路）: (a) 把稳定启动后的 /private/var 做成 seed 跨 boot 复用（K90）；
  (b) 先把缺的 SystemGroup / 容器目录补上让 lsd 能完成（nuwa）；(c) 避让 GPU 的 timing（fajita）；
  (d) 打开 launchd 任务面（K90 REST=1）。(a) 最贴近“多次启动后变快”的观察。

## 2. 只读回收当前 userdata HFS、与 v31j 差分 —— 方案（未执行）
现状: 设备当前是“多次成功启动后的 userdata”（珍贵）。唯一现成镜像 v101c-userdata.simg 是刷前 baseline。
### 2.1 取回（只读，需用户批准后才做）
1) 预检: fastboot devices → <redacted>; `getvar product` raphael; 记录设备当前 show.
2) **`fastboot boot twrp-3.7.1_12-1-raphael.img`**（临时 boot，不是 flash；绝不 `fastboot flash`）。
3) TWRP shell（adb）: `cat /proc/mounts | grep -E 'userdata|/data'` 确认没有 /data 挂载（若有先 umount；
   不点“mount/unmount”以外任何写操作；不开 MTP）。
   `blockdev --getsize64 /dev/block/by-name/userdata` 与 fastboot getvar partition-size 记档；
   `ls -l /dev/block/by-name/userdata` 确认 259:16 / sda32 一致（参考 nuwa 的只读 preflight）。
4) `adb exec-out dd if=/dev/block/by-name/userdata bs=4M iflag=fullblock,sync 2>/dev/null > host/ v101c-afterboot.raw`
   （只读 dd；bs 4M; 16GB 约几分钟）。主机落盘到 $PROJECT/report/analysis/。
   取 `sha256sum` 两份（设备端 `read`旁证可不要），记录大小、日期。
5) 完成后 `adb reboot`（或 fastboot reboot）回原状态。原状态未变（读操作）。
### 2.2 与 v31j 差分
- 需要三份: v31j (原始), v101c baseline (刷前 v101c-userdata.simg; 已知 271 变更= overlay), after-boot.raw。
- 用 HFS 只读扫描器（我们已有 v31j/catalog.txt 的生成方式；给 after-boot 生成
  catalog: path,type,uid,gid,mode,size,mtime, 内容 sha）。
- 差分维度: 新增/删除/ size或 mtime 变/uid-gid-mode 变；汇总按目录（树）与 top-N。
  重点: /private/var/db/lsd、/private/var/mobile/Library/Caches/*、/private/var/containers/Shared/SystemGroup/*、
  /private/var/mobile/Library/{MobileInstallation,FrontBoard}、/private/var/mobile/Library/Preferences/*、
  /private/var/db/com.apple.xpc.launchd 等 + favorites/iconstate。
- 输出预期: “第一次 boot 到多次 boot 后新增了多少文件/MB，集中在哪里”。查“哪些文件首 boot 写后留了下来
  → 证明是哪个 DB/cache 在持久化”；与 10min→2-3min 的缩短对应。
- 只读限制: TWRP 不挂 /data（不动 HFS journal）；不修 fsck；不改文件时间。
- 备选（若 TWRP boot 不可用）: 临时的自制只读采集 boot（需另次批准/构建），或直接不取改做静态。

## 3. 可安全预置 vs 设备专属/激活/认证/密钥（分类）
安全/通用（可预置候选，需白名单+审计）:
 - LaunchServices DB / 图标缓存等：`/private/var/db/lsd/*`（现空）、
   `.../Shared/SystemGroup/systemgroup.com.apple.lsd.iconscache/*`（现缺）、
   `/private/var/mobile/Library/Caches/*`（现空）、`/private/var/mobile/Library/Caches/com.apple.IconsCache`
   的 `__cache_info__`; SpringBoard icon state/home screen layout; `.../Library/SpringBoard`等
 - 可从系统内容确定性重建者: system app 注册、icon画图、aircache/ir3cache 等；
   通用目录骨架（mkdir）本身 safe（不改内容）。
设备专属（不能随便复制/应重新生成）:
 - `systemgroup.com.apple.mobilegestaltcache` / com.apple.MobileGestalt.plist（硬件/设备身份相关）；
 - 任何活动/激活数据: data_ark.plist(`/private/var/mobile/Library/mad/data_ark.plist`), mobileactivationd
   SystemGroup 子树(ucrt/dcrt/internal), activation record, operator stuff;
 - 账户/设备名/序列号相关 plist, `/private/var/root/Library/*`, wifi/蓝牙配对记录，
   `com.apple.purplebuddy/*` 用户配置、UserNotifications、Analytics。
绝对不可预置/外带:
 - `/private/var/Keychains/*`, `/private/var/keybags/*`, keychain db, 设备证书/私钥,
   provisioning, activation ticket, passcode/system key.
规则: 只按（路径白名单 + 生成者 + 内容哈希）通用缓存可保留；其他重新生成。
判据: 种子文件里不得出现 device serial/ECID/IMEI、apple id、uuid 等个人身份；逐项 audit。

## 4. 预初始化 userdata 镜像的可行性（评估）
- 可行路线 A（white-list seed）:
   1) 拿到 after-many-boot 的 diff（§2）→ 只挑 §3 安全类；
   2) 按 v101c 的 overlay 格式，把选中的少量缓存文件做成一个“seed blob”或用现有
      `build_v101c_*` 同样结构加入（保持 32GiB 偏移/总块/32 sessions/最后一 session=fallback 性质）
      → 新 v101d? 实际上仍是 userdata（不同档）。不改 v31j；
   3) host 校验（是否包含身份字符串；文件集限定；大小/哈希；重建 v101c base+seed 的 diff target）
   4) 等待批准再刷。不能直接复制设备身份/激活/认证（只白名单）。
- 路线 B（只建目录骨架，不写内容）: 预建 SystemGroup 的 systemgroup.com.apple.lsd.iconscache 等
  + 空壳（Mode/uid）→ 让 lsd 第一次自己填。比 A 风险小、得证也快；可与 A 分批做变量。
- 难度: 中。最大不确定：黑名单是否混进身份；seed 文件是否为版本/UID 绑定；缓存被清条件
  (ProductBuildVersion/属主/ACL) 是否满足。因此必须（1）先取 diff（2）先 audit（3）只做变量
  实验（不改其它）。
- 注意：不能直接把 we 的 v101c baseline 当「已稳定」；必须对比 v31j 或 v101c baseline.

## 5. 首次建库慢的具体原因（待测假设/C 级别，不预设）
1. UFS 串行同步读: `bsd/dev/sweet_ufs.c` 顶层注释明文「issues polled SCSI commands, one at a time」:
   一个 in-flight command、1MiB bounce；每命令 spin 50µs 后 sleep 200µs 轮询(upto 5s timeout)；
   `PRDT_CHUNK 256K`。大量 4K 随机读 = 每读一次排队一整 RTT ⇒ lsd 扫描 47万条目可疑主因。
   （可测: 从 boot log 的 SWEET UFS 计数/耗时统计; 现无 counters → 设计要加；先不改）
2. HFS 元数据: `bsd/sweet_hfs/core` B树/BTREE搜索 per-file; 没有性能打点。对每个 app 的 Info.plist/MachO
   (`MIFilesystemScanner`, `MIPluginKitBundle`, `MIMachOFileIterateImageVersions`) 做很多 lookup。
   → 假设; 需计数器 or 采样.
3. vnode cache: `desiredvnodes` 由 `bsd/dev/unix_startup.c:182` 公式 = sane_size/64K+1024，
   本机 build 生成 config 没有 CONFIG_VNODES（我们看到 config 无该 option）。6GB→约 99k; 若
   `kern.maxvnodes` 值低就 vnode recyle；查 `sysctl kern.maxvnodes`/vnode stats (未测)。
4. 同步 XPC 等待: 已见 SB `_LSCopyServerStore` 等 lsd; lsd 自己在 `MIInstallationIdentity→libMobileGestalt
   dispatch_semaphore_wait` / `MIContainer` XPC (nuwa t420-964)。这些是等待不是 compute; 需要逐轮
  区分「等别家」/「自己在跑」。
5. CPU: watchdog 里 lsd 99% over 91s → 纯 CPU 密集型(建库/读 plist)不是纯等。
- 度量方案(v101d 或后续): 采样 lsd/SB/mobileactivationd 的栈(固定不被滚屏)，每 10s 统计
  `kernel counters: ufs read count/time; hfs lookup/read count; vnode active/free; XPC wait`
  必须能对比 首启 10min vs 多次 2-3min 的同项值。
- 也要区分: 「正常慢建库」(lsd 栈在变、文件增长、时间下降随 boot 次数) vs 「重复建库」(每 boot 都
  把 DB 清掉重建, file mtime 全换) vs 「竞争」 vs 「真死锁」。差分会告诉。

## 6. 下一步（等用户）
- 只读取 after-boot userdata（§2, 需批准，且先确保不动现场）
- 有 diff 后先出同项表，再决定是否做 seed 图像（§4）。
- 本轮未刷机、未编译、未改任何系统/数据。
