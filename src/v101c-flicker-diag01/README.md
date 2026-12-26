# v101c-flicker-diag01 · raphael 滑动闪烁取证

## 交付状态

本轮实现了按需采集的一组 XNU 改动、主机回放和逐像素比较。尚未链接成完整内核、制作启动镜像或取得 K20 实机帧。保留 v101c 渲染策略、原有等待、刷新及丢帧规则。新增采集本身会改变时序。先验证观察开销，再判断损坏层。

## 离线复现

在原 Linux 工程环境执行以下命令。依赖 Python 3、Pillow 9.1 以上、Clang、LLVM、patch、本地 XNU 源码和原对象编译数据库。

```bash
cd src/v101c-flicker-diag01
# 仅使用自己生成的可信编译数据库，其中包含会执行的命令。
export RAPHAEL_AUDIT=/path/to/workspace  # 包含 xnu-final 和 xnu-final-build
bash check.sh
```

脚本校验三份原始源码，创建独立临时工作树，无模糊匹配应用 capture.patch，编译三个 Mach-O arm64 对象，检查符号，执行模拟 GPU 回放，再用分析器读取 C 层输出。每轮打印独立目录。不会构建启动镜像或访问手机。离线报告保存在该目录的 report 下。

已有样本可在 Linux 私有目录分析。输出目录必须尚不存在。支持从标准输入读取单个样本。不要把真实屏幕数据放到共享存储、仓库或 CI。

```bash
python3 analyze.py /private/path/frame.rfc /private/path/result
```

## 设备接口与边界

- 仅诊断内核的 sweetfb_capture=1 注册 /dev/sweet-frame，权限 0400。staging 路径可用时，单个只读打开请求下一次可采样的 present。读取至 EOF 后关闭。一次打开只取一帧。每次重开都采新帧，不可用多次打开的分段请求拼接。只在受信任的本地环境采集，限制外部文件服务访问。
- 第一次打开预留约 44.1 MiB 有线内存并复用至重启。仅 A 区映射 GPU。只导出有效行，省略填充、内核地址和未覆盖区域。不会调用 UFS 截图函数。未启用时不注册节点、不分配采集缓冲。
- 等待最多 200 轮，每轮 max(1,hz/100) tick。未就绪或非 staging 返回 ENXIO，重复打开或前一帧仍在处理返回 EBUSY，取消、丢弃或越界返回 EIO，未完成返回 ETIMEDOUT。超时后关闭。没有完成的样本不作判断。
- v101c 配置含 ufsrw=1、rootrw=1 和 sweet-blob，旧内核另有 UFS 日志与截图路径。只读节点无法阻止系统其他写入。当前不得用此配置实机启动。需要先验证覆盖所有块写路径的非持久化环境、可用的私有导出通道及同等渲染环境。每次核实 raphael 与机主临时启动授权，禁止刷写、擦除和改 userdata。

## 同帧关联和格式

RFC1 是小端二进制，176 字节头部按 analyze.py 的 FIELDS 顺序编码为 32 个 uint32 和 6 个 uint64。后续是紧密排列的 BGRA8 源矩形 A、目标矩形 B、目标矩形 C，最后附左上角 ext × ext 覆盖率字节。A 只抓取实际使用的源裁剪区域。序号为 staging 提交序号，未导出的帧可能在其间跳过。

1. A 在同一 present IB 最前面执行 1:1 GPU blit。prior 是提交前全局 GPU 序号，不能代表特定 IOSurface 的生产者 fence。A 记录显示链开始读取时的源内容。若生产者尚未入队或存在复用竞争，仍需独立跟踪合成提交。采样 blit 本身可能刷新缓存或掩盖问题。
2. B 要求序号、槽和 present fence 同时匹配。在完成检查和原有缓存维护之后、原有逐行 memcpy 之前冻结。槽重用或复位会使尚未复制的样本失效。
3. C 在同一 fPresentLock 临界区内从 fPixels 读回。它表示 CPU 可见的 framebuffer，不能代表面板实际扫出的像素。start、queued、landed、before、copied、end 是 CPU mach_absolute_time 观测值，landed 反映首次检测到完成的时刻。

## 判读与下一轮

- A、B、C 输出保留 Alpha。reference.png 用独立 RGB、滤波、亮度和镜像圆角覆盖率估算 B。AB-delta.png 是 RGB 最大绝对通道差，默认阈值 8。Pillow 与 A2D 的缩放和舍入不完全等价，不用 A/B 非零像素直接认定故障。
- BC-delta.png 逐像素比较全部四通道，阈值 0，copy_equal 对比全部有效字节。report.json 给出差异像素数、通道最大差值和面板坐标包围框，右下边界不含在内。该框可能包含多个分离区域。
- 每个场景固定菜单、亮度、滑动操作，设置列表、桌面横滑、控制中心动画各重复十次。用外部录像配合正常帧及异常帧，记录闪烁次数、位置、帧耗时及 drops 增量。先比较同一诊断内核未打开节点和打开节点时的表现，时间或画面无法对应时标记不确定。
- A 已异常时先追踪合成 fence、动态 StoreAction、多 scissor、shadow/alias。A 正常而 B 异常时核对源复用、GPU blit 和缓存。只有 C 不同则调查行复制及后续写入。三个内存样本完整但录像仍闪烁时核实采样对应和 DPU 扫描。没有外部参考就无法从三张相同的图识别共同缺失。
- 每轮只改变一个变量。仅在定位到 Turnip 后分别对照 UBWC、flush 和渲染模式。保持默认 nocb 和日志条件不变。未启用任何此类修复。回退使用保留的 v101c 基线，当前设备无需回退操作。
