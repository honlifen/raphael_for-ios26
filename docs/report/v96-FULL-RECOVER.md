# v96 FULL RECOVERY ✅ (2026-12-24 15:31)

路径: ① 刷 userdata-full-v2-fixed.simg（20,324,754,332B sha 967e8a37…, union@block 0x800000 32GiB）
    ② 刷 wallpaper-union-restore-v2.simg（172,257,332B sha 2b580d21…, 正确块号小层）
    ③ V56 菜单1 → 用户确认: GPU/Wi-Fi/图标/壁纸 全部恢复，union 276 entries errs 0

根因: sweet-blob 0x800000 是 4K 块号(32GiB)不是字节偏移; 之前重建包都写到 block2048(8MiB).
存档: userdata-full-v2-fixed.simg / wallpaper-union-restore-v2.simg（两者配合）.
