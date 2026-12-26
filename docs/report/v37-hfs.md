# V37 实机只读检查

VID_20261222_102616.mp4，第 6.4 秒，见 [截图](v37-check.jpg)。

107 个块设备句柄，100 个 GPT 分区，唯一 userdata 匹配。状态 0 表示目录遍历完成。卷头 dirty 1、inconsistent 0，空闲块 1691758，位图计数与卷头不同。255963 个文件，BAD FORKS 0，UNALLOCATED 5，OVERLAP 1，OVERFLOW FORKS 42，DB CANDIDATES 308，DB SIZE WARNINGS 0。

异常计数以引用为单位。只检查每个数据分支前八个区段。未检查溢出区段、资源分支、WAL 内容或 SQLite 完整性。暂不能确定异常与容器库的关系。不要原地修改位图。
