# v101e · CPU 送显取证

适用 raphael v101c 的 XNU 12377.121.6。cpu.patch 仅增加观测，默认关闭。它不修复闪烁，不包含运行中替换内核的机制。保留原始 v101c 和 v101d，不要叠加其他补丁。

## 主机回放

需要 Python 3.11+、patch、Clang++、llvm-nm、llvm-readobj 和可信的本地 XNU 构建数据库。数据库指定将执行的编译命令。基线 XNU 在 RAPHAEL_AUDIT/xnu-final，编译数据库在同级 xnu-final-build。自动化工具复用 ../v101d/observe.py。以下从 raphael26 根目录运行。

```bash
set -euo pipefail
umask 077
src="$PWD/src/v101e"
export RAPHAEL_AUDIT=/root/rap-build/gpu-audit
mkdir -p /root/rap-build/v101e/build
cd "$(mktemp -d /root/rap-build/v101e/build/run.XXXXXX)"
python3 -B "$src/check.py"
```

check.py 校验源文件，向隔离副本应用补丁，编译 GPU、原始和实验 framebuffer 对象，检查架构、跨对象符号和警告。replay.cpp 提取并执行真实 copyRow、copyRowScaled 与探针，使用不同源和目的行距。模拟 GPU 和时钟。samples.txt 与 analysis.json 是模拟数据。

## 实机限制

诊断需在独立内核源码副本上用 patch -p1 --fuzz=0 应用，重新链接并检查实际引导产物。只有完整启动链和日志通道已验证不会持久写入、目标为 raphael 且机主确认临时启动时才可使用。现有 v101c 菜单允许写 UFS、根卷及 SWBLOB。目前没有满足条件的实验启动包。不要直接替换手机文件或刷写。回退为丢弃实验副本，原件保留。

rapcpu_trace=0 或省略表示关闭，1–60 表示每 N 个合格 CPU 复制事件采一帧，其他值关闭。先测关闭和 10 的开销；若可接受才在短窗口选择 1。只采 mask=1 的 BGRA 单层。D、V、B 分别表示立即提交、刷新定时器和直接亮度重绘调用点。定时器也可能处理亮度重绘。不能将 V 当成面板物理垂直同步信号。

### 采集

确认屏幕在设置首页列表中间、热点隔离且设备身份无误。只读命令不发手势，第二条仅在机主准备好观察时运行。每轮使用新的主机私有目录。工具不切换模式，不会自动重试。手机系统正常运行产生的写入不由工具控制。

```bash
python3 -B src/v101e/trial.py "$RAPHAEL_IP" "$PRIVATE_DIR/passive"
python3 -B src/v101e/trial.py "$RAPHAEL_IP" "$PRIVATE_DIR/scroll" --settings-ready
```

默认只接受 Direct + CPU 复制基线。主动模式在 500 列、1510 和 790 行之间交替滑动十次，每次 380 ms。连接失败、回执异常、显示状态变化、重启、GPU 恢复、崩溃或两次滑动更新不足会中断。若日志窗口不连续则拒绝分析。仅保留汇总计数与 R101E 行，不保存原始 KLOG。采样事件会干扰时序，内核日志可能被系统保留，不应包含像素或设备标识。

### 录像对时

用外部相机拍摄，逐帧标记可见缺块，不使用手机内部录屏作为面板扫描的唯一证据。标注 CSV 表头如下。微秒为整数，方框可全部留空，填写时先校正透视并转换到 1080 × 2340 面板坐标，右、下边界不含在内。

```text
video_us,observed,left,top,right,bottom
```

用两次在录像和设备日志中均可识别的事件标定时钟，设备时间采用与 copied 同源的开机微秒。容差应计入相机帧间隔、面板扫描及对时误差。无可靠锚点时省略录像参数，不做逐帧因果判断。

```bash
python3 -B src/v101e/analyze.py "$PRIVATE_DIR/scroll/samples.txt" \
  --marks "$PRIVATE_DIR/marks.csv" --anchors "$VIDEO0" "$DEVICE0" "$VIDEO1" "$DEVICE1" \
  --tolerance-us "$UNCERTAINTY_US"
```

candidate 仅表示时间窗口内唯一的采样候选。跨界、零匹配和多匹配返回 null。跳采时其他未采样帧也可能落在窗口。moved_overlap 与 bad_overlap 是粗网格交集，不能证明两个区域相同。

## 结果解读

- 32 × 64 个点按裁剪后目的矩形均匀分布。复制前取源样本，复制后再读源，对保持一致的点按最近邻、亮度和圆角公式校验目标。每帧只输出聚合数和两个 8 × 8 区域掩码，格编号从左上角起逐行 0–63。采样点之外或先改变后恢复的内容可能漏检。
- changed 是源前后变化点数，mismatch 是两次源相同但目标不匹配的点数。亮度变化或 CPU 写锁活动使结果标为 uncertain。采样端点之间的短暂变化仍可能漏掉。
- busy_before 和 busy_after 比较同一个全局 fence。它不属于已确认的 IOSurface 写入者。fence 为 0 不能推断工作已完成。写锁字段不覆盖 GPU 写入。copy_us 近似整个复制循环时间，probe_us 不含 IOLog 本身。
- 连续异常时先按 swap、surface、时间、局部区域排查源复用和生产者完成时机。若稳定源出现差异，先核对行距、拷贝和映射可见性；若画面闪而两项计数都为零，仍须区分源已损坏、采样遗漏和扫描输出问题。禁止凭全局 fence 直接加全局等待或无条件刷新缓存。
