# V101C 90s SMP 采样判读（VID_20261225_142907.mp4, 169.9s, 25fps）

## 采样
- 视频 0-2s: UniXNU 菜单；之后 v101c boot。
- ~90s 出现 `SMP SpringBoard …` 的 sweett_sample 采样（sweet_sample.c, 90s第一采样）。
- 本次 slide 由地址差算得 **0x118ac000**（0x243b69cd4 − 0x2322bdcd4）；v101b 是 0x842c000，每次启动随机。
- 采样到的线程：t7,9,10,11,12,13,14,16,17,18,26,27,28；**t0 未落到任何帧的 OCR 中**（1/2/10fps 都没有）。
- 无 `CRASH mobileactivation` / `CRASH SpringBoard`。

## 结果（符号化后）
- **v101b 的 MadGate 同步 XPC 调用链不再出现**：0x2752ea1bc (MadGate getActivationState)、
  0x2752e9f68、0x2752e9f2c、0x235593318 等地址在 v101c 三个 OCR 里 0 命中。
  → mobileactivationd 修好后，SpringBoard 主线程不再等 MadGate。
- 仍有多个线程处于同步 XPC wait（`___NSXPCCONNECTION_IS_WAITING_FOR_A_SYNCHRONOUS_REPLY__`）：
  t14/t15/t16 链：_mach_msg2_trap → …dispatch_mach… → NSXPCConnection _sendInvocation
  → __NSXPCDistantObjectSimpleMessageSend3 → …→ UserNotificationsCore
  `-[UNCLocationMonitor setMonitoredRegions:forBundleIdentifier:withCompletionHandler:]_block_invoke` → libdispatch workloop
  → 这是 dispatch workqueue 线程（不是主线程）等 CoreLocation 的 XPC 回复。
- t10/t11/t12: CFRunLoop `-[SBWiFiManager _runManagerCallbackThread]` 等 → 正常 idle thread。
- 无 MadGate 链 → 主线程情况未直接采到：不能断言 t0 现在在等什么。
- 已知（上一张屏摄）：watchdog 报 `lsd[108] thread 4224 caught burning CPU! 99% over 91s` → lsd 在空转。
