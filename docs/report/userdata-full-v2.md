# userdata-full-v2.simg — 新合并刷机包（全功能 + wallpaper-final v89）

- 文件: /sdcard/Music/raphael26/build/userdata-full-v2.simg
- 大小: 20,324,754,300 B
- sha256: 3fcf0443d73f6752547251de74151bb80326da7d63770e67cf76c6f4485af41e
- 构成: root-v31j.simg 前段(0..0x5EC000) 原样 + DONT_CARE 0x5EC000..0x800000
  + union SWBLOB @0x800000 (172,257,280 B, 276 entries, fnv 132d0e497d924b04)
  + root-v31j 原样其余部分.
- union = merged.bin(247) + hotfix/efsfix/tailfix + all wallpaper diag layers + baseline v1/v2 + v17..v20 + final-v1.
  最终入口: walldiag=wallcacheguard v2(67424, 自动 chown 501 + flag缓存失效), inject.conf 285 (无调试), 
  wallpaper-cache-invalidate 0B(首次启动用), 7565 Wallpaper.png 1847648, cpbitmap 1847676.
- 覆盖: GPU/WiFi/EFS/modem/图标/hotstored + 全部 wallpaper-final v89.
