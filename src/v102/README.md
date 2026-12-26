# Raphael v102 显示试验

以 v101e D1、XNU 12377.121.6 和 Adreno 640 为基线。[上游调查](../../docs/report/V101E-GITHUB-PACING.md)含项目、差异、实测范围和未解决问题。先应用 0338 和 0402，再应用 0403，适配 0351、0357、0358、0359 和 0361，保留原 32 MiB 池。

## 复验

从项目目录运行，编译数据库必须来自可信的本地 XNU 构建。

```bash
set -euo pipefail
src="$PWD/src/v102"
export RAPHAEL_AUDIT=/root/rap-build/gpu-audit
python3 -B -m unittest discover -s "$src" -p 'test_*.py'
cd "$(mktemp -d /root/rap-build/v102/run.XXXXXX)"
python3 -B "$src/check.py"
```

脚本核验 D1 源码摘要、无模糊匹配打补丁、比较 ARM64 符号和编译警告，再提取驱动函数模拟寄存器和 fence。回放不覆盖真实内存映射、GPU 命令执行或面板扫描。

## 启动和观测

menu.py 从 quiet D1 生成 GPU Copy D1（sweetfb_gpuflip=2）和 GPU Flip D1（=1），两者只差这个参数。保留原第 3 项和 CPU。新入口开启 GPU 提交，保留 sweetfb_delay=1。映射两个 10 MiB 槽失败时沿用原池。仅完整帧且 fence 完成后在 vsync 回调中请求翻帧，局部帧或 CPU 回退时恢复原显示地址。连续四次回调仍忙则退出翻帧，硬件长期无响应时不能保证画面恢复。

用 python3 -B src/v102/analyze.py < 单段日志 统计，时间基准取自本机 ADT 的 19.2 MHz。R102 每 60 个回调记录一次累计值，计数器包括翻帧请求、观察到 FLUSH 清零、复制、丢弃及失败。清零不能证明面板显示了不同的新帧。重启、采样缺口和重复行需分段处理。

## 实机门槛

确认私有分支本次 Actions 授权后才上传构建。核验产物摘要、重放 NOP、比对内核，依次 prepare.sh、build.sh、finalize.sh、check_crc.py。每次临时启动前确认机主同意及唯一解锁 raphael。先 Copy 再 Flip，随后反序，同一设置列表等长滑动。记录实际路径、异常、视觉反馈，目标持续 45 FPS 以上。出现重启、黑屏、闪烁或 GPU 恢复立即中止。重启返回已安装 D1，不刷分区。

## CI 差异与复验

[首次构建](https://github.com/honlifen/raphael_for-ios26/actions/runs/51911356387) 在应用 0403 时失败。旧的本地 xnu-final 不含 0338，CI 已在 stage_copy_one 的逐行复制后调用 clean_dcache64，导致第 994 行上下文不符。[修正提交](https://github.com/honlifen/raphael_for-ios26/commit/03e323c2881b244ec9d30d9ede67be8756bbe80f) 保留已有清理，并在整行快速复制后调用同样的清理。check.py 现先应用 0338，回放对两种复制的清理计数做断言。

本机 /root/rap-build/v102/replay_chain.sh 在独立空目录重放两个目标文件涉及的 162 个补丁，核对工作流内嵌的 5 个摘要，逐字节比较编译输入。见 [补丁顺序](../../report/v102/chain.log) 和 [修复后回放](../../report/v102/host-ci.log)。完整内核链接和实机表现仍未验证。
