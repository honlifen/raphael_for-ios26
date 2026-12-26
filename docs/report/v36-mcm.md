# V36 容器服务实机日志

本机 VID_20261222_095221.mp4 时长 65.57 秒，和报告里的文件名不同。按启动时间和画面核对，三帧均见 MCM DB err=10 xerr=8458。截图时间指画面显示时刻。

| 录像位置 | PID | 截图 |
|---|---|---|
| 00:42 | 215 | [42 秒](v36-42s.jpg) |
| 00:53 | 218 | [53 秒](v36-53s.jpg) |
| 01:03 | 220 | [63 秒](v36-63s.jpg) |

PC 0x1ee25b7e0 减 slide 0xb8f8000 得 0x1e29637e0，与 V35 的 ContainerManagerCommon 数据库初始化失败路径一致。V36 RAP.BIN 内该诊断由 sweet_crash_log 调用内核 printf。

[SQLite 错误码 8458](https://www.sqlite.org/rescode.html#ioerr_corruptfs) 指向文件边界相关的读取或定位失败。尚未核验实机卷、数据库路径或具体文件。v31/fsck.log 只反映原始底卷。

下一步应在离线状态保全当前 HFS 卷，核验镜像后只读检查副本，再核对容器库、WAL 和文件长度。不要在原卷上修复、删库或反复读写启动。
