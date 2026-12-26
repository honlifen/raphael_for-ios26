// Compile the real CPU copy functions and trace code with simulated GPU progress.
#include <cassert>
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <vector>
#include "SweetDisplayMask.h"

static uint32_t sweet_backlight_alpha = 23;
static uint32_t submitted = 17, complete = 17;
static uint64_t ticks = 1000000;
static uint64_t mach_absolute_time() { return ticks += 10000; }
static void absolutetime_to_nanoseconds(uint64_t t, uint64_t *n) { *n = t; }
static uint32_t sweet_gpu_last_fence() { return submitted; }
static bool sweet_gpu_fence_done(uint32_t f) { return int32_t(complete - f) >= 0; }
#define IOLog printf

struct AppleCLCD {
    uintptr_t fPixels;
    uint32_t fRowBytes, fCornerExt, fWidth, fHeight;
    uint8_t *fCornerCov;
    void copyRow(uint32_t, uint32_t, const uint32_t *, uint32_t);
    void copyRowScaled(uint32_t, uint32_t, const uint32_t *, uint32_t, uint32_t);
};
#include "real.inc"

int main() {
    constexpr unsigned pitch = 1152, stride = 1088, ext = 169;
    std::vector<uint32_t> src(pitch * 2436), dst(stride * 2340, 0xabababab);
    std::vector<uint8_t> cov(ext * ext);
    uint32_t seg = 0;
    for (unsigned y = 0; y < ext; ++y)
        sweet_display_corner_row(110, ext, y, &seg, cov.data() + y * ext);
    for (unsigned i = 0; i < src.size(); ++i)
        src[i] = 0xff000000 | ((i * 713u) & 0xffffff);
    AppleCLCD fb{uintptr_t(dst.data()), stride * 4, ext, 1080, 2340, cov.data()};
    RapView a{uintptr_t(src.data()), src.size() * 4, pitch * 4, 1125, 2436, 22, 48, 1080, 2340};
    RapView b{fb.fPixels, dst.size() * 4, stride * 4, 1080, 2340, 0, 0, 1080, 2340};
    RapProbe q{};
    auto begin = [&]() { return rap_begin(q, a, b, ext, cov.data(), 0); };
    assert(!begin());
    rap_trace_rate = 1;
    auto bad = a;
    bad.length = 17;
    assert(!rap_valid(bad));
    bad = a; bad.w = INT32_MAX;
    assert(!rap_valid(bad));
    bad = a; bad.x = -1;
    assert(!rap_valid(bad));
    bad = a; bad.stride = 16;
    assert(!rap_valid(bad));
    bad = a; bad.base = UINTPTR_MAX - 3;
    assert(!rap_valid(bad));
    assert(!rap_begin(q, a, b, ext, nullptr, 0));
    for (unsigned k = 0; k < 8; ++k) {
        if (k == 1) {
            a.x = a.y = 0; a.w = 1125; a.h = 2436;
        }
        if (k == 2) {
            b.x = 6; b.y = 17; b.w = 1060; b.h = 2300;
        }
        if (k == 3) complete = 16;
        if (k == 5) sweet_backlight_alpha = 0;
        if (k == 6) sweet_backlight_alpha = 245;
        assert(begin());
        assert(!begin());
        for (int y = 0; y < b.h; ++y) {
            const uint32_t *line = &src[(a.y + y * a.h / b.h) * pitch + a.x];
            if (a.w == b.w && a.h == b.h)
                fb.copyRow(b.x, b.y + y, line, b.w);
            else
                fb.copyRowScaled(b.x, b.y + y, line, b.w, a.w);
        }
        auto x = rap_center(16, rap_nx, b.w), y = rap_center(32, rap_ny, b.h);
        if (k == 3) {
            src[(a.y + y * a.h / b.h) * pitch + a.x + x * a.w / b.w] ^= 0x404040;
            complete = submitted;
        }
        if (k == 4) dst[(b.y + y) * stride + b.x + x] ^= 0x010101;
        if (k == 5) sweet_backlight_alpha = 22;
        if (k == 7) ++submitted;
        rap_finish(q, ext, cov.data(), k == 7, k + 1, 3, k == 1 ? 'V' : 'D');
        assert(!rap_trace_busy && dst[stride - 1] == 0xabababab);
        for (auto value : rap_before) assert(value == 0);
    }
    rap_trace_rate = 3;
    assert(!begin());
}
