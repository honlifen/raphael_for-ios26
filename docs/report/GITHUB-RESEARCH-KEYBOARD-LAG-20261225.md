# GitHub 调研：键盘延迟 / 几乎卡死（raphael iOS 移植线索）
日期：2026-12-25 22:25（仅调研；未连接/刷写设备，未改 v101c，未编译）

## 结论
1. 没有搜到 **raphael / SM8150 / Adreno 640** 的键盘延迟 issue 或修复。最直接的同类问题是
   **tiann/iDroid#671**（open，截至 2026-12-25 上游无 fix/PR）：
   **键盘显示时整个 UI 掉到约 9–10 fps，收起后同一画面回到 60–100 fps**。
2. iDroid#671 的证据指向：不是键盘输入本身、也不是 GPU 算力，而是 **compositor 帧率跟着
   `backboardd` 等 GPU 命令缓冲完成的节奏走**。等待统计 `4/0x107` 是
   `kRgfxAccelMethodWaitCompletions`；键盘是 `InputUI` 的跨进程 remote view，键盘一出现
   整个合成帧变慢。Adreno 730 + Turnip、Adreno 710 + Turnip、Adreno 732 都复现。
3. 另一份未合入 main 的 Pixel 10 / PowerVR 追踪（iDroid commit `d3ef940d`，2026-12-25，
   `docs/baseline.md` Phase 3.1）给出不同结论：空闲时 completion delivery 很快
   （p50 0 ms，p99 1–2 ms）、环是空的，`4/0x107` 只是正常睡眠；**主动操作变慢的原因**是
   GPU 负载高（449–824 render passes/s，552–765 ms/s）、同步控制环等待
   （`4/0x8` TakeAnswers 370–771 ms/s；`6/0` kEventExport 40–457 ms/s）以及
   shared 内存 flush/invalidate 483–811 MB/s。
4. 另一个“键盘卡死”根因不同：**iDroid#1542**（俄语键盘打约 3 个字符后彻底不响应）。
   根因是 ikernel 的 commpage CPU quiescent counter 一直为 0，`dispatch_once` token
   永远到不了 `~0`，拼写检查在主线程上等自己。v0.8 已修（PR #1334，merged 12-14）。
   我们用的是真 XNU（`osfmk/kern/smr.c` 有 `cpu_quiescent_*`），机制不同；只有实测
   计数器不动才考虑它。
5. “打字残影/旧光标”是视觉问题，与延迟不同：steelbrain/metal2vulkan#17（clear 前读同附件
   导致 stale glyph/caret）。本项目 m2v pin 720ef1ce（10-14）确实缺 12-19~22 的
   #70/#94/#106/#112/#120/#132 修复（见 GPU-FLICKER-20261225.md）。

## 搜索范围（GitHub API：Issues/PR/Commits/Discussions/Repos/Forks）
仓库：honlifen/raphael_for-ios26、saurora37/IOS-26-Hot、saurora37/IOS-26-Hot-raphael、
tiann/iDroid、none24smu/UniXNU、jsbonsai/unixnu、maksieku-tech/ios-raphael、
iola1999/hackios-redmi-k90-annibale、iola1999/hackios-xnu-kernel、
iola1999/hackios-xnu-userland、HeliumStudio-Dev/hackios-xnu-kernel、
oosexgang/hakios-xnu-kernel、steelbrain/metal2vulkan、denialwm/droidloom、
wh1stl3/UniXNU-nuwa、edi194/ios-fajita、alpersamur3/asoft-ios-android、
Osilvfe/UniXNU-fairlady、mccding/Snapdragon8Elite-Hackintosh、
nithinyadavamaraboina-online/IOS-26-Hot 等。

关键词（交叉）：keyboard / keyboard lag / latency / slow / freeze / typing / input lag /
键盘 / 输入法 / 卡顿 / 延迟 / 10 fps / frame pacing / completion wait / WaitCompletions /
InputUI / remote view / backboardd / TakeAnswers / SYNC_FD / Adreno 640 / SM8150 / raphael /
K20 / 骁龙855 / HotMetal2；并搜了 repos 与 Discussions（无相关）。

结果：上述 raphael/UniXNU/HackiOS/IOS-26-Hot/K90 仓库 **keyboard issue 均为 0**
（包括 honlifen/raphael_for-ios26、saurora37/IOS-26-Hot-raphael、nithin 的 IOS-26-Hot）。
iDroid 中键盘相关约 50 条（多为重复/段子），核心是 #671 及其重复：
#1072（Adreno 710 Turnip，10–20 fps，等待 ~30 ms，锁 734 MHz 无变化，已关闭为 #671 重复）、
#1688/#1689（Adreno 732：键盘输入 9.9 fps vs 收起 63 fps，应用内滚动 47–62 fps，已关闭为重复）、
#2418（Adreno 725，游戏 2–3 秒输入延迟，移动/转镜头加重；UBWC on 稍好；未定位根因）、
#2662（Exynos 2200，backboardd 长 completion 等待；bot 说明 16.8 s 是累计等待非单次冻屏）、
#1542（见上）、#1459（triage 索引：性能类 #671/#864/#534/#1072/#1199/#1059）。

## 关键链接
- https://github.com/tiann/iDroid/issues/671 （open；正文 + 5 条评论：PMX110 键盘 up 9–10 fps /
  收起 87–102 fps；GPU 空闲；backboardd 1020 ms/1000 ms 在 0x107；Adreno 730 Turnip 键盘 up 空闲
  9 fps、打字 ~43 fps；Galaxy F55 Adreno 644 median 20.4 fps）
- https://github.com/tiann/iDroid/issues/1072 、/1688 、/1689 、/2418 、/2662
- https://github.com/tiann/iDroid/issues/1459 （417 open → 12 类根因；“performance” 类）
- https://github.com/tiann/iDroid/issues/1542 + https://github.com/tiann/iDroid/pull/1334
- https://github.com/tiann/iDroid/pull/707 （merged 12-13；completion delivery 测量，无行为变化）
- https://github.com/tiann/iDroid/pull/2125 （merged 12-15；SYNC_FD + eventfd 等待提交）
- https://github.com/tiann/iDroid/pull/2836 （merged 12-17；去掉 pre-draw render-pass 重启/复用
  shadow mip/精简同步与 VM 开销）
- https://github.com/tiann/iDroid/pull/4215 （merged 12-21；rebase metal2vulkan & reims-vgpu 到
  12-21 版本）
- https://github.com/tiann/iDroid/pull/3356 （merged 12-18；帧交付成本测量 + 可选自适应相位）
- https://github.com/tiann/iDroid/pull/4899 （merged 12-25；hidden present 500→100 ms、事件 swap
  快速回收；只针对后台/恢复卡死，不是键盘延迟）
- https://github.com/tiann/iDroid/commit/ce8e7bf26c （gpu: wake command buffer waiters at requested
  milestone，metal2vulkan patch，12-17）
- https://github.com/tiann/iDroid/commit/d3ef940d38 （Pixel 10 3.1 completion-wait trace，未合入 main）
- https://github.com/steelbrain/metal2vulkan/issues/17 （stale glyph/caret，视觉残影）
- https://github.com/steelbrain/metal2vulkan/pull/120 （in-place colour read/input write 临时分配）、
  #132（shadow mip 复用）、#94（linear attachments/rows）、#112（swizzled render-target）

## 与本项目相同点/差异
相同：metal2vulkan + Turnip + Adreno；iOS 26 用户空间；键盘同为 InputUI 跨进程 remote view；
本项目已有 m2v stale/shadow 造成的图标/动画块状问题（GPU-FLICKER 报告）。
差异：本项目是真 XNU（Sweet 内核，`SweetAccelerator.cpp`/`sweet_gpu` staging；不是 iDroid 的
ikernel + gpu-host 架构），没有 `gpu-host.log` 的 `4/0x107`/`calls:`/`delivery:` 统计；
m2v pin 旧（720ef1ce，10-14）；SM8150/Adreno 640 没有任何键盘 issue 报告。
可直接复用：诊断口径（键盘 up/down 对比 FPS、区分 GPU 忙 vs 等待、看 backboardd/SpringBoard/
InputUI 线程在等什么）；m2v 升级到 12-21+（本项目 GPU-FLICKER 阶段 B，尚未执行）。
不可直接照搬：iDroid 的 gpu-host / kernel iokit / ikernel 补丁（#2125、#2836、#4215、#1334）
属于 iDroid 自己的架构；#1334 commpage 修复对应真 XNU 已有的 smr quiescent 机制。

## 建议下一步（只读测量，先不动设备/镜像）
1) 复现时录屏/抓现有诊断：键盘弹出前后对比整屏 FPS/present（是否 ~9–10 fps 固定节奏）；
   看 GPU pool/负载是否高；看 backboardd/SpringBoard/InputUI 的在等/忙状态
   （现有 `SWEET GPU/MTL/SURF/FB` 行、sweet diag JSON、boot-arg `sweetsample` 线程栈；见
   V101B-DIAG-A-G.md）。
2) 若确认是整 UI 帧节奏/渲染负载：优先按 GPU-FLICKER 阶段 B 升级 metal2vulkan pin
   （#70/#94/#106/#112/#120/#132），每次只改一个变量、保留 v101c 回滚（flash/v101c）。
3) 若键盘完全无响应/打几个字就死：按 #1542 口径查 commpage quiescent counter 是否推进；
   真 XNU 预期会推进，不预设此根因。
4) 不刷机、不删数据库、不改 v101c，除非用户明确同意；失败不自动重试。

## 补充（22:35）：用户补充“只能打几个字母就完全卡住”
- 精确症状匹配 iDroid 已知 bug：
  - https://github.com/tiann/iDroid/issues/1466 “When you start typing, the keyboard enters a couple of
    characters and freezes. It is impossible to type the text anywhere.”（v0.7.1，v0.8 修）
  - https://github.com/tiann/iDroid/issues/1542 “Russian Keyboard Freezes After Typing Three Characters”
  - https://github.com/tiann/iDroid/issues/1110 Notes 西里尔字符后停止输入（v0.8 确认修复）
  - https://github.com/tiann/iDroid/issues/1618 Telegram 俄语键盘发送后冻结（v0.8 修）
- 根因（tiann 评论 + https://github.com/tiann/iDroid/pull/1334 ，merged 2026-12-14）：
  kbd 主线程问拼写检查器 -> 检查器问 `com.apple.TextInput.rdt`（Apple 的 job 把它交给 kbd 自己）
  -> kbd 回答线程要取 TextInputCore lexicon manager 单例 -> dispatch_once token 只有 commpage
  CPU quiescent counter（0xFFFFFC180）走过 4 步后才变 `~0`；iDroid ikernel 该计数器恒为 0 ->
  token 非 ~0 时走 dispatch_sync 到主队列，而主线程正在等应答 -> kbd 自锁，直到 iOS 重启。
  PR#1334：guest trap 时推进 counter（至少 4ms 间隔）、commpage 改只读共享映射等。
  英文不受影响（其输入模式不查拼写检查器）；俄语确认，德语/西语/意语/葡语按机制应同样受影响。
- 另一同类修复：RanPray/Androi commit 4318b3775d（2026-12-22）“_COMM_PAGE_CPU_QUIESCENT_COUNTER
  never moved, so every dispatch_once and Swift global kept taking the slow way”——公开确认同一类问题。
- 本机适用性（只读主机检查，未动设备）：
  - 本 port 是真 XNU 12377.121.6（sweet 树），不是 iDroid 的 ikernel。
  - 在 v101c 对应的 kernel.development.sweet（sha c2c09f9c…）中验证：
    CONFIG_QUIESCE_COUNTER 已编译入：符号 `_cpu_quiescent_set_storage`、`_sysctl_cpu_quiescent_counter_interval`；
    `_commpage_populate` 有 `add x0,x8,#0x180; bl _cpu_quiescent_set_storage`；
    `_smr_cpu_tick` 内含 quiesce_genp/quiesce_ctime 推进逻辑；
    xnu-final 的 sweet 补丁未改 osfmk/kern/smr.c、osfmk/arm/commpage/commpage.c、osfmk/kern/sched_prim.c；
    smr_cpu_tick 由 sched_timeshare_consider_maintenance 调用（sched_prim.c:6865）。
  - 结论：iDroid 的“ikernel 根本没有 commpage 计数器”不直接适用；但本机运行期 counter 是否真的在走
    尚未实测（需要 runtime probe / 日志）。若本机也是同一 kbd 死锁，应先查 SMR tick/commpage 值为何不动，
    而不是改 Apple 代码（#1334 是 ikernel 专属改动，无 diff 可搬到真 XNU）。
  - 其他待排除：kbd/TextInput 其它初始化/服务缺失（`com.apple.TextInput.kbd`、`InputUI` 在 v31j catalog 存在；
    SystemGroup 仍为空，v101c 未seed Keyboard 相关）、GPU/UI 整屏冻结（#671 类）。
- 待用户提供：键盘语言与 App（英文/中文拼音/俄语？英文是否也冻结）、冻结后整屏是否响应（Home/音量）、
  是否重启后恢复、是否有日志。只有这些才能把“kbd dispatch_once 自锁”与“整屏 GPU/负载冻结”区分开。

## 补充 2（22:43）：用户确认症状范围
- 所有键盘语言、所有 App 都一样；打字只能打几个字母就完全卡住；重启后仍只能打几个字母；
  冻结后整屏（除键盘输入外）有响应；K20 与 K70 USB 连着。
- 判读：不是语言/拼写检查器特定路径（英文/中文同样），也不是整屏 UI/GPU 冻结（整屏有响应）；
  更像 kbd/InputUI/TextInput 文本输入管线在启动期的共享初始化等待（可能是 #1334 类 dispatch_once /
  单例初始化，或缺少某个服务/容器导致等待）。#1334 的“英文不受影响”在 iDroid 语境；
  iOS 26 若所有语言都触发 TextInputCore 预测/拼写初始化，仍可能同一路径；需实测。
- 主机只读检查 K70 Android 侧（root_run）：/sys/bus/usb/devices 只有 usb1/usb2 xHCI root hub，
  无 18d1/其他 USB 设备；dmesg 于 uptime 3788 有 host 模式 cable connected 但未枚举任何 device；
  无 usb0/rndis 网卡。因此此刻无法从 K70 读取 K20 的 /dev/sweet-log、DIAG 或 crash ring。
  （proot 内 192.168.7.2:2223 经 198.18.0.1 代理也会被关闭连接，同样取不到。）
- 待用户做 A/B（不改镜像）：关 Predictive/Auto-Correction/Check Spelling；关 Keyboard Clicks/System Haptics；
  冻结时看键盘按键是否高亮/能出字符、123/地球/删除/收起是否响应、切 emoji 是否能输入。

## 补充 3（22:53）：用户答“一样的解决不了”
- 关预测/自动更正/检查拼写、关键盘音/系统触感后仍一样（按用户回复理解）。若属实，基本排除拼写检查、
  键盘音/触感两条；更指向 kbd/InputUI/TextInput 共享初始化/服务等待，或文本输入事件管线。
- 主机侧再次确认 K70 无法取日志：root_run 显示只有 usb1/usb2 xHCI root hubs；无 usb0/rndis、无设备枚举
  （dmesg 于 uptime 3788 cable connected 后仅 root hub）；proot 网络经 198.18.0.1 代理。
- 下一步必须取得 K20 日志/线程栈：请用户重插 K20 到 K70 OTG 口；若仍不枚举，可经用户明确同意后把 K20
  进 fastboot、以只读方式临时 boot twrp 拉 /private/var 下崩溃日志/系统日志（不刷机、不改 userdata）；
  或用户提供日志/录屏。冻结时还需确认按键高亮/123/地球/删除/收起/emoji/粘贴等行为。

## 补充 4（22:58）：用户：“部分界面输入卡顿但不至于卡死”
- 关键新线索：不同界面表现不同（有的只有输入卡顿、有的几乎卡死）→ 更像渲染/合成负载或帧节奏问题
  （iDroid#671 家族），而固定发生在共享初始化等待的 kbd 自锁应当与界面无关；也说明未必是真死锁，
  可能只是整屏 FPS 极低/卡顿到看起来不动。
- 待做 A/B（安全、不刷机）：
  1) 记录哪些界面卡顿、哪些卡死（如设置/备忘录/Spotlight/桌面搜索；有无透明/壁纸/动画）。
  2) 同一 v101c 用启动菜单 4（CPU）对比默认 GPU 模式（菜单1/2）输入延迟；CPU 顺→指向 GPU/m2v/Turnip/sweet_gpu。
  3) 设置→辅助功能→显示与文字大小：开启“减弱透明度/减弱动态效果”对比（若改善→GPU 效果负载）。
  4) 卡住后等 30–60s / 锁屏再解锁 / 收起再打开键盘是否恢复；区分超时恢复 vs 永久死锁。
  5) 有 K20 侧录屏可逐帧分析 FPS 节奏（对应 #671 判据）。
- 未动设备；K70 仍看不到 K20 USB 枚举（补充3）。
