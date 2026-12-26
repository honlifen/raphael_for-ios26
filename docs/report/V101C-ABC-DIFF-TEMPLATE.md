# V101C 三方差分报告模板（A / B / C）

结论：……（一句话）
- A = root-v31j 原始（477,356 条）
- B = root-v31j + v101c 271 overlay（预期，不是从设备来的）
- C = 从设备回收的当前已多次成功启动的 HFS（30,064,771,072 B）
- 主比较 = **C − B**；A−B 只作 overlay 自检（应 = 271 条全部按 v101c manifest）.

## 0. 回读校验
| 项 | 值 |
|---|---:|
| 回读文件 | `report/analysis/v101c-C-<date>.raw` |
| 实际 bytes | 30064771072 |
| sha256 | <full> |
| 设备端 devsha256 | <full> |
| 两端一致 | yes/no |

## 1. C − B 汇总
| 变化 | 数量 |
|---|---:|
| NEW | .. |
| DELETED | .. |
| CHANGED:size | .. |
| CHANGED:mtime | .. |
| CHANGED:mode/uid/gid | .. |
| CHANGED:sha256 | .. |

## 2. Top 目录（按新增文件数/字节）
| 目录 | new | size | uid:gid | mode |
|---|---:|---:|---|---|

## 3. 重点目录（必填）
### LaunchServices (`/private/var/db/lsd/**`)
| path | 变化 | size | uid | gid | mode | mtime | xattr | sha256 |
### MobileInstallation (`/private/var/mobile/Library/MobileInstallation/**`)
...
### FrontBoard (`/private/var/mobile/Library/FrontBoard/**`)
...
### SystemGroup (`/private/var/containers/Shared/SystemGroup/**`)
...
### IconServices / IconsCache / `systemgroup.com.apple.lsd.iconscache`
...

## 4. 审计判定
| 类别 | 结论 |
|---|---|
| 通用缓存候选（待审） | ... |
| 设备身份 | ... |
| 激活/认证/密钥 | ... |
| 不能预置 | ... |
