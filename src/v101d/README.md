# v101d · 内存分配单变量实验

基线为 v101c，保留 sweetfb_nogpu=1，GPU 渲染、CPU 送显。文件均为独立候选，未集成进手机。见 ../../docs/report/V101D-POOL.md。

## 离线检查

在 Linux 环境准备 Python 3.11+、patch、clang、llvm-nm、llvm-readobj、Rust 1.75 或以上。RAPHAEL_AUDIT 指向可信的本地 XNU 工作区，包含 xnu-final 和带 sweet_gpu.o.json 的 xnu-final-build。检查会执行编译数据库中的命令。M2V_MEMORY 指向固定版 720ef1ce 的 crates/metal2vulkan-runtime/src/memory.rs，须已应用 IOS-26-Hot 35211cb 的 0100 补丁。两份输入均检查 SHA-256。工作目录必须为空。

本机从 raphael26 根目录执行，不需要设备。

```bash
set -euo pipefail
src="$PWD/src/v101d"
w=/root/rap-build/v101d
export PATH="$w/tool/usr/bin:$PATH"
export LD_LIBRARY_PATH="$w/tool/usr/lib/aarch64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export RAPHAEL_AUDIT=/root/rap-build/gpu-audit
export M2V_MEMORY="$w/base/crates/metal2vulkan-runtime/src/memory.rs"
python3 -B -m unittest discover -s "$src" -p 'test_*.py'
cd "$(mktemp -d "$w/build/check.XXXXXX")"
python3 "$src/check.py"
```

check.py 比较原始与诊断版内核对象的架构和接口，并运行真实分配器的主机回放。Rust 测试提取各版本 place、keep_room 和新增辅助函数，模拟设备、池和并发归还，不能验证真实驱动、实际内存回收或整包链接。

## 每轮只使用一个补丁

- pool.patch 在 v101c 的 XNU 树根目录应用。只为最终失败在锁内统计总空闲字节、最大连续块、空闲段数和已用量，解锁后输出。新增扫描与日志有开销。
- 以下三个补丁均对已应用原始 19 个 bridge 补丁的 metal2vulkan 树独立使用。先在干净副本执行 git apply --check，再 git apply。禁止叠加。每轮从原基线重新开始。
- observe.patch 按进程将预热、实际图像和缓冲区所有候选耗尽的设备内存失败分开，按 1、2、4、8… 次写 stderr。仅在受控、无持久化的 stderr 捕获环境验证。无输出不代表无错误。它不覆盖参数错误、导入、地址映射等其他失败。
- recheck.patch 仅对可池化图像在新分配前再查一次。易受到并发时序影响。
- exact.patch 在可池化图像的 24 MiB 块出现设备内存不足时，按原 Vulkan requirements.size 尝试一次独占块，每种候选类型最多一次。保留候选顺序。可能增加分配次数、耗时和并发块数量。

## 只读观察

核对机主和目标为 raphael 后，在可信隔离网络运行。只连接指定 IP 的 2223 服务，只允许 DIAG 和 KLOG。使用 umask 077 将输出留在本地私有工作区，不上传。

```bash
umask 077
python3 -B src/v101d/observe.py "$RAPHAEL_IP" --seconds 240
```

输出 JSON Lines。t 是开机毫秒，end 是日志字节游标，fps 为 5 秒窗口。最后一行 events 每条为开机秒数、申请字节数、已用 MiB。pool.patch 还会追加精确空闲字节数、最大连续空闲字节数和段数。若日志被覆盖、连接断开或设备重启，拒绝将残缺区间作为完整样本。无 --seconds 参数时从日志起点读取，最多 8 MiB。参数检查只能验证机型特征，不提供身份认证。

## 实机验收与回退

当前未提供无写入的启动或用户空间替换途径。不要直接启动、替换库或刷写。先验证整条启动及日志路径不会写入 userdata，机主单独确认后才可临时启动。对照组和实验组保持相同菜单、亮度、负载、温度与日志条件。每轮分别录制 10 次打开设置、列表滑动、应用切换，用外部录像标记每次操作是否出现矩形缺失，同时对齐开机时间与计数差。无法对齐时记为未判定。记录 FPS、内存峰值、失败、崩溃和 GPU 恢复。仅在重复对照显示缺块减少且无明显性能或稳定性回退时考虑采用。出现新增崩溃或恢复立即停止并重新检查日志。回退为丢弃实验副本，保留原先的 v101c。
