int main(int argc, char **argv) {
    assert(argc == 2);
    const char *name = argv[1];
    low_stage_ok = true;
    rap_flip_requested = strcmp(name, "copy") != 0;
    regs[20] = A6_FB_PA;
    regs[24] = 4320;
    if (!strcmp(name, "busy")) regs[CTL0_FLUSH] = 1;
    sweet_gpu_panel_anchor(A6_FB_PA, 4320);
    completed = 1;
    queue(0, 1);
    tick(1);
    if (!strcmp(name, "copy")) {
        assert(!writes && rap_copies == 1);
    } else if (!strcmp(name, "stale")) {
        // Inject lost programming of stride: FLUSH clears, stride stays old.
        regs[24] = 4320;
        regs[CTL0_FLUSH] = 0;
        tick(1);
        assert(rap_latches == 1 && panel_scan_stride != regs[24]);
    } else if (!strcmp(name, "cancel")) {
        sweet_gpu_stage_cancel((uintptr_t)pixels, 4320);
        assert(writes_while_busy && !panel_scan_stage);
    } else if (!strcmp(name, "timeout")) {
        for (unsigned i = 0; i < 4; i++) tick(1);
        assert(writes_while_busy && panel_flip_failed && panel_pending);
    } else if (!strcmp(name, "busy")) {
        assert(writes_while_busy);
    } else {
        assert(!panel_vig1_on && flush_mask == 3 && writes == 3);
    }
    printf("CASE %s writes=%u busy_writes=%u mask=%x stride=%u flush_done=%u pending=%d\n",
           name, writes, writes_while_busy, flush_mask, regs[24], rap_latches, panel_pending);
    return 0;
}
