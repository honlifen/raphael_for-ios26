# DSH 运行 rootfs 的 /root 目录审计（2026-12-25 17:10）
用户指向: /data/user/0/io.github.ccch1mneyyy.dsh_app/files/runtime/rootfs/root
= DSH Ubuntu proot 的 /root（我们 bash 里 /root 同一物）；**不是项目源码，不要发布**。

| 目录 | 大小 | 说明 | 建议 |
|---|---:|---|---|
| rap-build | 55G (原60G) | 本项目的构建区（已审：删了旧 v* 后）| 保留（已清过）|
| .dsh | 733M | DSH app 会话/凭据（.credentials.yaml 等）| 绝不可发布；keep |
| .npm | 538M | npm cache | 可删（cache）|
| .codex | 282M | Codex CLI 的 auth.json/config/会话语料 | 绝不可发布；不要删 |
| rap-sdks | 247M | iPhoneOS16.5.sdk | 可能 build 用，留 |
| workspace | 187M | 早期 codex-auth-helper 等杂项 | 非本项目；可删（先问）|
| xnu-12377-hakios | 182M | 12-19 早期 xnu 工作树（早于 xnu-final）| 可删候选（已被 xnu-final 取代）|
| raphael-private | 168M | phone.sh 的 device backup（modemst/fsg/persist 等）| 绝不可发布；绝对留（私密备份）|
| .cache | 157M | pip/pnpm cache | 可删 |
| xnu-12377-hakios-deps | 130M | 上面 xnu 的 SDK/deps | 同上可删候选 |
| raphael-build | 26M | 早期 repo 工作树 | 可删候选 |
| rootctl | 0.1M | root bridge harness（活跃）| 留 |
| .local/.agents/.android/.claude/.config | <1M | 配置 | 留 |
| .ssh/GitHub 凭据文件/.claude.json/.profile/.bashrc | 小 | 凭据/凭据路径 | 绝不可发布 |
| 手机存储 -> /sdcard | link | 快捷方式 | 留 |

## 清理候选合计（未执行）
.npm 538M + .cache 157M + workspace 187M + xnu-12377-hakios 182M + deps 130M + raphael-build 26M + .codex 里的 cache? (待) ≈ 1.2 GB
不动的敏感项: .dsh .codex (auth) .ssh GitHub 凭据文件 raphael-private
