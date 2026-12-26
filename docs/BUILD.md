# 构建与测试 / Build and test

## Linux host · 无需手机

Use Ubuntu 24.04 with Python 3.11+ and network access to the GitHub API. Run in a clean checkout. The commands fetch pinned public metadata, DTB and BootShim sources. They do not download an IPSW or connect to a phone.

```bash
sudo apt-get update
sudo apt-get install -y python3 python3-pil device-tree-compiler clang llvm lld
cd src
python3 check.py
python3 shim.py
bash build-display.sh
python3 -m unittest discover -v
python3 -m unittest discover -v -s v101c-flicker-diag01
```

If you hit the anonymous API rate limit, supply an optional read-only token via the RAPHAEL_GITHUB_TOKEN environment variable for check.py and shim.py. Keep it outside the checkout.

Run the first two scripts before the tests. They populate build/aloha.dtb and build/BootShim.bin. The standalone display EFI built in src/build/ prints GOP information. It cannot boot Android or iOS. Reports stay in src/report/. Do not invoke phone.sh as part of the host checks.

## Manual GitHub Actions

From Actions select a workflow, then Run workflow on main. All four are manual. The public checks do not upload compiled payloads.

| Workflow | Purpose |
| --- | --- |
| raphael26-check | Linux checks above, including synthetic Wi-Fi and capture tests |
| Raphael public input preflight | macOS SDK and compiler checks |
| Raphael XNU 12377 | DEVELOPMENT / SWEET kernel, including 0338–0342 and 0401, followed by the two runtime call-site adjustments |
| Raphael GPU userland | Apply Turnip 0110, build the bridge, HotMetal2 and libhot_sysfix |

See [pinned dependencies](../NOTICE.md). These jobs depend on upstream availability and runner images. The public workflows have been checked locally for syntax. Historical CI results are for the original branch.

## Integration references · 非一键整机构建

- **UEFI** — platform/uefi contains integration fragments from the v101c workspace. Use a disposable external tree containing setup, uefi, unixnu, payload/prepi/src and a sibling experiment directory. The RaphaelHandoff platform, configured EDK II environment, private GPU firmware and prepared transport.fat and fallback.fat are prerequisites. Set HOT_TOOLS to the upstream tools directory and GPU_FW_DIR to your private firmware directory. device.py verifies RAP.BIN and generates the ADT in the experiment directory. firmware.py updates the platform tree there via ../uefi. Run build.sh from the UEFI root after regenerating the FAT CRCs. Never reuse an FD after changing its payload.
- **SWBLOB** — inside a private directory outside Git, the two platform/swblob scripts expect v101b_stable.bin, catalog.txt and root-v31j.simg. Run build_v101c_blob.py before build_v101c_userdata.py. They write private outputs in the current directory and can overwrite existing files. These inputs are excluded.
- **Wi-Fi and touch** — device.py checks for wlan and configures the logical canvas. The menu records raptouch and panel parameters. The older Wi-Fi failure involved a missing modemst1.img. Run `python3 platform/wifi/check_rmtfs.py /path/to/private-overlay` from the repository root to check file types and permissions only. Never share these files.
- **Capture** — [diag01](../src/v101c-flicker-diag01/README.md) requires the matching patched XNU tree and a trusted local compilation database for full replay. The Python tests above are independent of that tree.

本仓库可独立复现主机检查。整机镜像依赖未公开的本机输入与预配置工作区。未经授权不要启动或写入设备。
