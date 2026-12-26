# Redmi K20 Pro · iOS 26

[中文](README.md) · [Build and test](docs/BUILD.md) · [Experimental release notes](docs/V101C.md)

An experimental port for the Redmi K20 Pro (raphael, SM8150 / Adreno 640). The v101c test device reached SpringBoard on iOS 26.5.2 (23F84) with XNU 12377.121.6. This repository contains research sources. It does not include a flashable OS or private inputs.

**A temporary boot can write to storage.** The reference menu enables writable UFS and root mounts. Keep these experiments off daily-use phones.

| Area | Evidence and limits |
| --- | --- |
| Boot | First boots can exceed ten minutes or fail to reach the desktop |
| Display and touch | Interactive desktop on a 1080 × 2340 panel with a 1125 × 2436 canvas. Keyboard input can stall |
| Graphics | HotMetal2 → metal2vulkan → Turnip. Rectangular regions can disappear during scrolling |
| Wi-Fi | Worked in earlier trials with private device data. The public check covers layout and permissions only |
| Capture | [diag01](src/v101c-flicker-diag01/) passed offline replay. No device capture yet |

Start with the [host tests](docs/BUILD.md). Follow the [UEFI and ADT integration](platform/uefi/), [XNU and Turnip patches](gpu/patches/), [SWBLOB metadata tools](platform/swblob/) and [Wi-Fi checks](platform/wifi/).

[Contributing](CONTRIBUTING.md) · [Safety](SECURITY.md) · [MIT](LICENSE) · [Third-party notices](NOTICE.md)
