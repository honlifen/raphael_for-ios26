int main(void)
{
    assert(!rap_band(pixels, 4320));
    memset(slots[0], 255, sizeof(slots[0]));
    assert(!rap_band(slots[0], 4352));
    memset(slots[0] + 1024 * 4352, 0, 64 * 4352);
    assert(!rap_band(slots[0], 4352));
    memset(slots[0] + 1024 * 4352, 0, 320 * 4352);
    assert(rap_band(slots[0], 4352));
    rap_probe_enabled = true;
    struct sweet_stage_pending sp = {.dw = 1080, .dh = 2340, .seq = 10};
    stage_copy_one(0, &sp, (uintptr_t)pixels, 4320, 4352);
    assert(rap_band(pixels, 4320));
    memset(slots[0], 255, sizeof(slots[0]));
    sp.seq++;
    stage_copy_one(0, &sp, (uintptr_t)pixels, 4320, 4352);
    assert(!rap_band(pixels, 4320));
    assert(!writes);
    puts("band replay passed");
    return 0;
}
