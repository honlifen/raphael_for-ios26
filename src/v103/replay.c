#include <assert.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
// Match Darwin arm64 fixed-width integer types for kernel printf checks.
#define uint64_t unsigned long long
#define int64_t long long
#define DISPLAY_STAGE_SLOTS 2
#define A6_FB_PA 0x9c000000ULL
#define SSPP_VIG(i) (64*(i))
#define SSPP_YSTRIDE0 36
#define CTL0_FLUSH 128
#define FALSE 0
#define addr64_t uintptr_t
#define pool_kva 1
#define sweet_gpu_stage_enabled() 1
#define a6_fence_done(g,f) ((f)<=completed)
#define a6_log(...) ((void)printf(__VA_ARGS__))
#define flush_dcache64(a,b,c) ((void)(a),(void)(b))
static unsigned cleans;
#define clean_dcache64(a,b,c) ((void)(a),(void)(b),cleans++)
#define lck_mtx_lock(x) assert(++depth==1)
#define lck_mtx_unlock(x) assert(--depth==0)
#define absolutetime_to_nanoseconds(a,b) (*(b)=(a))
static int depth;
static uint32_t regs[0x2100], completed, panel_w=1080, panel_h=2340;
static uint64_t now, low_stage_pa[]={0x9ca00000,0x9d400000};
static bool gpu_ready=true, rap_probe_enabled, low_stage_ok;
#define LOW_STAGE_PA_BASE 0x9ca00000ULL
#define MDP 0
static uintptr_t low_stage_kva[2];
static uint8_t pixels[4320*2340], slots[2][4352*2340];
static uint64_t mach_absolute_time(void){return ++now;}
static uint32_t a6_rd(unsigned reg){return regs[reg];}
static unsigned writes;
static void a6_wr(unsigned reg,uint32_t val){assert(!regs[CTL0_FLUSH]);writes++;regs[reg]=val;}
static unsigned stage_slot_count(void){return 2;}
static uintptr_t stage_slot_kva(unsigned i){return (uintptr_t)slots[i];}
#include "real.inc"
static void tick(int sync){
    sweet_gpu_stage_flush((uintptr_t)pixels,4320,sync);
    assert(!depth);
}
static void reset(void) {
    memset(&rp, 0, sizeof rp);
    memset(regs, 0, sizeof regs);
    memset(stage_pend, 0, sizeof stage_pend);
    low_stage_kva[0]=(uintptr_t)slots[0];
    low_stage_ok=rap_probe_enabled=true;
    regs[RP_ADDR]=A6_FB_PA;
    regs[RP_STRIDE]=4320;
    regs[RP_ROUTE]=1;
    regs[RP_PIPE]=(2340u<<16)|1080;
    regs[RP_PIPE+0x30]=0x237ff;
    rap_ticks=1800;
    rap_copies=30;
    writes=0;
}
static void start(unsigned step) {
    assert(sweet_gpu_probe(step,A6_FB_PA,4320)==0);
    assert(sweet_gpu_probe(step,A6_FB_PA,4320)<0);
    tick(0);
    assert(rp.phase==RP_START);
    tick(1);
    assert(rp.phase==RP_CHECK && regs[CTL0_FLUSH]==RP_FLUSH);
}
static void settle(void) {
    regs[CTL0_FLUSH]=0;
    tick(1);
    assert(rp.phase==RP_SETTLE);
    tick(1);
    assert(rp.phase==RP_SETTLE);
    tick(1);
    assert(!rp.reserved);
}
int main(void) {
    reset();
    for (int i=0;i<120;i++) tick(1);
    assert(!writes && !rp.reserved);
    rap_probe_enabled=false;
    assert(sweet_gpu_probe(1,A6_FB_PA,4320)<0);
    reset();
    assert(sweet_gpu_probe(2,A6_FB_PA,4320)<0);
    assert(sweet_gpu_probe(1,A6_FB_PA+4,4320)<0);
    rap_ticks=1799;
    assert(sweet_gpu_probe(1,A6_FB_PA,4320)<0);
    reset();
    start(1);
    assert(writes==1);
    settle();
    assert(rp.passed==1);
    for (unsigned i=2;i<=3;i++) {
        unsigned pitch=i==2?4320:4352;
        pixels[4320]=i;
        pixels[sizeof pixels-1]=17;
        start(i);
        assert(rp.reserved && regs[RP_ADDR]==LOW_STAGE_PA_BASE && regs[RP_STRIDE]==pitch);
        assert(slots[0][pitch]==i && slots[0][2339*pitch+4319]==17);
        sweet_gpu_stage_cancel((uintptr_t)pixels,4320);
        assert(rp.reserved);
        regs[CTL0_FLUSH]=0;
        tick(1);
        assert(rp.phase==RP_RETURN && regs[RP_ADDR]==A6_FB_PA && regs[RP_STRIDE]==4320);
        settle();
        assert(rp.passed==i);
    }
    reset();
    regs[CTL0_FLUSH]=1;
    assert(!sweet_gpu_probe(1,A6_FB_PA,4320));
    for (int i=0;i<7;i++) tick(1);
    assert(!writes && rp.phase==RP_STOP);
    reset();
    regs[RP_ROUTE]=9;
    assert(!sweet_gpu_probe(1,A6_FB_PA,4320));
    tick(1);
    assert(!writes && rp.phase==RP_STOP);
    reset();
    rp.passed=1;
    stage_pend[0].fence=5;
    assert(!sweet_gpu_probe(2,A6_FB_PA,4320));
    tick(1);
    assert(!writes && !rp.reserved);
    completed=5;
    tick(1);
    assert(rp.reserved);
    for (int i=0;i<8;i++) tick(1);
    assert(rp.failed && rp.reserved && writes==2);
    regs[CTL0_FLUSH]=0;
    tick(1);
    settle();
    assert(rp.phase==RP_STOP);
    reset();
    rp.passed=2;
    start(3);
    regs[RP_STRIDE]=4320;
    regs[CTL0_FLUSH]=0;
    tick(1);
    settle();
    assert(rp.phase==RP_STOP && rp.passed==2);
    reset();
    rp.passed=1;
    start(2);
    regs[CTL0_FLUSH]=0;
    tick(1);
    regs[CTL0_FLUSH]=0;
    regs[RP_ADDR]=LOW_STAGE_PA_BASE;
    tick(1);
    assert(rp.phase==RP_STOP && rp.reserved);
    puts("PASS v103 probes, ordering, fence, busy, mismatch, retention, rollback");
}
