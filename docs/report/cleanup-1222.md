# 2026-12-22 空间清理与还原

保留 ../v31/root.hfs 原始底卷，请勿原地修改。它同时用于重建 V28 和 root.simg。当前手机上的实际数据与此底卷可能不同。以下命令只在本机生成文件，不操作手机。

先检查依赖文件。

```bash
cd /root/rap-build/cleanup-1222
sha256sum -c recovery.sha256
(cd ../v31 && sha256sum -c root.sha256)
```

如需 V28，选择不存在的输出路径。脚本会自动核对还原结果的 SHA-256。

```bash
python3 delta.py restore ../v28/root.hfs
```

如需刷机包，单独执行以下命令。确认目标不存在，留足 21 GiB。若哈希不同，停止使用该产物并核对底卷稀疏布局。

```bash
out=/sdcard/Music/raphael26/build/root.simg
test ! -e "$out" && python3 mksparse.py "$out" &&
echo "9d0e66563e9fcd542068a4fb9fd2776ecda670891278a77420b46a137bd6943a  $out" | sha256sum -c -
```

build/appblob.simg 对应原 v32/appblob_fixed.simg，build/appblob_fix.simg 对应 v32/appblob_fix.simg。两份文件均保留。各自跳过 52 字节得到原 bin，有效载荷已逐份校验。旧 46 字节头的 appblob.simg 格式错误，勿刷入。

removed.log 记录清理路径。verified.log 的首个 False 表示早期错误头版本和修正版不同。清理前已单独核对修正版及有效载荷。clean.py 和 verify.py 为本次清理记录，不要重复执行。
