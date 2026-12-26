# v99-tuagents-sysmem — iconservicesagent 单独 TU_DEBUG=sysmem (A/B)

测试顺序: v98 (基线) → v99 (SYSMEM) → (读 log) → 可 rollback v99→v98.

## 文件
- v99-tuagents-sysmem.simg: 147,508 B, total_blks 0x800024, sha 8c43e6422485bab83e6fb3ae1a9943945c97f7658615161a7d6f3104c7dcc1d2
  contents: libhot_icondiag.dylib v2 (same as v98), NEW libhot_tuagents.dylib (67,200B sha 377d2178…),
    inject.conf 444B = 285 + icondiag SpringBoard/iconservicesagent + /usr/local/lib/libhot_tuagents.dylib iconservicesagent,
    icondiag2.log / tuagents.log / turnip-iconservicesagent.log (0B 0666)
- v99-icondump.simg: 73,780 B, total_blks 0x800012, sha a8425fdbeb0e7faba9051a590ec12a7fc9834cade5663e581d77166334fc96fb
  = walldiag=icondump3, 依次慢速 dump tuagents.log → turnip-iconservicesagent.log → icondiag2.log 到 /dev/console.
- v99-tuagents-rollback.simg: 8,244 B, total_blks 0x800002, sha 8210d7ffeaea915f526eab4714f0aa1ae38b2c7c8a9c2b130d485075adede332
  = inject.conf 去掉 tuagents 行 → 回 v98 状态 (icondiag 仍加载)
- 回 v96: v97-icon-diag-rollback.simg (inject.conf→285)

## libhot_tuagents.dylib (constructor, iconservicesagent only)
- print before/after: `TUAGENT constructor pid=… prog=iconservicesagent TU_DEBUG_before=[…]`
  → setenv TU_DEBUG="sysmem,nocb,startup", MESA_LOG_FILE=/private/var/local/turnip-iconservicesagent.log
  → `TU_DEBUG_after=[sysmem,nocb,startup] …`
- expected Turnip evidence: tu_util.c tu_env_init_once: if TU_DEBUG_STARTUP -> mesa_logi("TU_DEBUG=0x…") to MESA_LOG_FILE.
  Bits: STARTUP=bit0=1, SYSMEM=bit3=8, NO_CONCURRENT_BINNING=bit35=0x800000000
  → expect `TU_DEBUG=0x800000009` in turnip-iconservicesagent.log. (if not, env not read)
- 源码: tu_cmd_buffer.cc:1388 use_sysmem_rendering() 第一分支 `TU_DEBUG(SYSMEM)` → `gmem_disable_reason="TU_DEBUG(SYSMEM)"` ⇒ 选路生效。
- 其它进程不受影响（inject 行只给 iconservicesagent）。
