# Sources and licensing

The [MIT license](LICENSE) covers original project contributions. Upstream code and context in diffs retain their original terms. Preserve file headers and consult the source versions below before redistribution.

| Component | Source and scope |
| --- | --- |
| Platform firmware | [Project Aloha](https://github.com/Project-Aloha/mu_aloha_platforms/tree/0b79812897177e9fdd1fb8cb02f05f5338322541) supplies the SM8150 configuration, BootShim and device tree. [Notice](LICENSES/Aloha.txt) |
| Boot and graphics | [UniXNU](https://github.com/UniXNU/UniXNU/tree/cd1b9757fd5d730bf85aabb37a4bce729ede9e58) supplies DarwinBoot and Adreno build inputs. [BSD-2-Clause-Patent](LICENSES/UniXNU.txt) |
| SWEET and userland | [IOS-26-Hot](https://github.com/saurora37/IOS-26-Hot/tree/35211cb1c8b01a3903a8bba8b005c6a2a7aa506b) provides device tree tools, XNU patches and HotMetal2. [MIT, dipa-studio](LICENSES/IOS-26-Hot.txt) |
| Kernel | [Apple XNU](https://github.com/apple-oss-distributions/xnu) and [darwin-xnu-build](https://github.com/blacktop/darwin-xnu-build/tree/bd88697145b2d8008bbed951fef99795308262f0). [APSL 2.0](LICENSES/APSL.txt) applies to covered source. The December 2026 diffs identify modified paths and hunks |
| GPU | [Mesa Turnip](https://gitlab.freedesktop.org/mesa/mesa/-/tree/85fda3b36405bcaea8bffc64aa4f2651dc90770d) with the UniXNU Darwin backend (MIT) and [metal2vulkan](https://github.com/steelbrain/metal2vulkan/tree/720ef1ce9ae2a2068999a8675717418b9416283e). Patch 0110 changes BO teardown under the retire lock |
| Metadata | [UniXNU-raphael](https://github.com/JohnLeeeeeee678/UniXNU-raphael/tree/a369063a23e8e30e5a5c3a6035c0d569a3b994cb) and [UniXNU-zeta](https://github.com/none24smu/UniXNU-zeta/tree/eb489285a1d9153872f00c93ebb519a269b249b5) are used for board and OS metadata checks |

No rights to Apple system images, vendor firmware, or private device data are granted here. This independent project is unaffiliated with Apple or Xiaomi.
