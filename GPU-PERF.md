# GPU 性能测试报告（V56 staging，2026-12-23 11:15）

数据来源：用户录屏 `VID_20261223_105914.mp4`（69.2 s，720×1280）的 OCR 与逐帧画面。
测量位置：内核 `SWEET FB: 5s:` 行（每 5 秒窗口，swaps/presents、panel copies、avg copy us）。

## 已记录的数据点（OCR 原文）

| 5s 窗口 | swaps | fps | panel copies | avg copy |
|---|---:|---:|---:|---:|
| 1 | 91 | 18.2 | 91 | 1366–1966 us |
| 2 | 39 | 7.8 | 48 | 1764 us |
| 3 | 40 | 8.8 | 48 | 6428 us |
| 4 | 30 | 6.0 | 43 | 6419 us |
| 5 | 6–8 | 1.2 | 23–25 | 9559–9599 us |
| 6 | 40 | 8.8 | 48 | 6428 us |

- 峰值 18.2 fps，最低 1.2 fps；avg copy 1366–9599 us。
- 这些数字是 **GPU staging**（sweetfb_gpustage=1）路径：GPU 渲染到 staging 后 CPU 拷到 panel buffer。
- 无 GPU 加速时（V54 CPU 桌面）未做帧率测量，不比较。
- 没有测量：动效期间帧时间分布、touch 响应延迟、GPU busy、功耗/温度。未测的不要引用。

## 观测到的其它事实

- `SWEET GPU: pool: peak 73 MB in use`，`SWEET MTL: v2 backboardd peak 73 MB of GPU pool`。
- `SWEET MTL: v2` method 1/15/2/3/13/5/6/8/14/4/16 使用（HotMetal2 设备在）。
- 启动：`gmu: init result babeface BOOTED, hfi_ctrl 1`，`zap: auth and reset rc 0`，`bring-up done, GPU ready in 205 ms`。
- 无 SMMU fault / DeviceLost / GPU reset 出现在这段 69 s 的可见 console。
