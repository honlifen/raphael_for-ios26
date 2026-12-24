# raphael iOS 26 · 合并刷机包（2026-12-23）

两份文件，一步刷完，不再需要其它 overlay：

| 文件 | 大小 | sha256 | 刷到 |
|---|---:|---|---|
| `build/userdata-full.simg` | 20,317,418,396 B | `ba86aa9230235651105366ac5a88a58249cb23eecb8e9a2c58392e6f4ce38eb2` | userdata |
| `build/raphael-v56-entry.img` | 11,161,600 B | `cc18e2856039a35060b4b389c9f55ddb388b0c9a6f9c97cdcbf4509c48e5c87d` | boot |

刷法（fastboot）：
```
fastboot flash userdata userdata-full.simg
fastboot flash boot raphael-v56-entry.img
fastboot reboot
```
开机出现「Raphael V56 GPU XNU」菜单 → 选 **1「GPU console (staging)」** → 进 GPU 桌面
（选 4 是 CPU 无 GPU 的对照；3 是静默 GPU 验证；2 是 direct 对照；5 Restart）。

## userdata-full.simg 里面是什么

- 底卷：`root-v31j.simg` 的 journaled HFS+（v31 基础）+ 在 userdata 块 **0x800000** 追加了一个合并 SWBLOB（164,921,344B，247 entries）。
- SWBLOB 是 12-22/12-23 恢复过程中各层的并集（后层覆盖前层）：
  `overlay.simg`(full,166) → `overlay-nohot.simg`(4) → `overlay-wifi.simg`(75) → `gpu-fix.simg`(36) → EFS 4 文件。
- 即：完整系统 app/偏好、v31 launchd + wland job、WCN3990/modem 固件、HotMetal2+Turnip+rapheal wland+8-bit CA 偏好+libhot_sysfix（=V56 GPU 组合）、以及
  `/private/var/local/fw/rmtfs/{fsc.img,fsg.img,modemst1.img,modemst2.img}`。
- 首次启动：V56 的内核参数 `sweet-blob=0x800000` 会把 SWBLOB 应用到 HFS（一次约几秒到 1 分钟），然后进菜单。

## 注意
- EFS 4 文件来自这台 K20 Pro 的备份（fsc 262144 / fsg 8388608 / modemst1 8388608 / modemst2 20951040），
  **含本机 modem 校准**；给别的同一型号机子刷不一定合适（可能无信号/要重导本机 EFS）。
- 刷 userdata 会清掉 Android 数据和原 userdata 上的一切。
- `userdata-full.simg` 是 Android sparse 镜像（fastboot 直接可用），别用 unzip 或当普通文件。
