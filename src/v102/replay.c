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
#define SSPP_YSTRIDE0 24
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
static uint32_t regs[129], completed, panel_w=1080, panel_h=2340;
static uint64_t now, low_stage_pa[]={0x9ca00000,0x9d400000};
static bool rap_flip_requested, low_stage_ok;
static uint8_t pixels[4320*2340], slots[2][4352*2340];
static uint64_t mach_absolute_time(void){return ++now;}
static uint32_t a6_rd(unsigned reg){return regs[reg];}
static void a6_wr(unsigned reg,uint32_t val){regs[reg]=val;}
static unsigned stage_slot_count(void){return 2;}
static uint64_t stage_slot_pa(unsigned i){return low_stage_pa[i];}
static uintptr_t stage_slot_kva(unsigned i){return (uintptr_t)slots[i];}
#include "real.inc"
static void tick(int sync){
    sweet_gpu_stage_flush((uintptr_t)pixels,4320,sync);
    assert(!depth);
}
static void queue(unsigned i,unsigned seq){
    stage_pend[i]=(struct sweet_stage_pending){seq,0,0,1080,2340,4352,seq,true};
}
int main(void){
    regs[20]=A6_FB_PA;
    regs[24]=4320;
    sweet_gpu_panel_anchor(A6_FB_PA,4320);
    assert(!panel_flip_ready);
    low_stage_ok=true;
    queue(0,1);
    completed=1;
    slots[0][4352]=11;
    tick(0);
    assert(pixels[4320]==11 && !flip_frames && cleans==1);
    rap_flip_requested=true;
    sweet_gpu_panel_anchor(A6_FB_PA+4,4320);
    assert(panel_flip_failed && !panel_flip_ready);
    panel_flip_failed=false;
    sweet_gpu_panel_anchor(A6_FB_PA,4320);
    assert(panel_flip_ready && !panel_vig1_on);
    assert(!panel_flip_set_locked(0x9cb00000,4352));
    queue(0,2);
    tick(1);
    assert(!flip_frames);
    completed=2;
    tick(0);
    assert(!flip_frames);
    tick(1);
    assert(flip_frames==1 && regs[20]==low_stage_pa[0] && !regs[84]);
    queue(1,3);
    completed=3;
    tick(1);
    assert(flip_frames==1 && stage_pend[1].valid);
    regs[128]=0;
    tick(1);
    assert(flip_frames==2 && rap_latches==1 && panel_scan_slot==1);
    slots[1][4352]=22;
    regs[128]=0;
    queue(0,4);
    completed=4;
    stage_pend[0].dh=1;
    tick(1);
    assert(!panel_scan_stage && regs[20]==A6_FB_PA && pixels[4320]==22);
    regs[128]=0;
    regs[84]=A6_FB_PA+2160;
    regs[88]=4320;
    panel_flip_ready=false;
    sweet_gpu_panel_anchor(A6_FB_PA,4320);
    assert(panel_vig1_on);
    queue(0,5);
    queue(1,6);
    completed=6;
    tick(1);
    assert(regs[84]==low_stage_pa[1]+2160 && !stage_pend[0].valid);
    regs[128]=0;
    sweet_gpu_stage_cancel((uintptr_t)pixels,4320);
    assert(!panel_scan_stage && regs[84]==A6_FB_PA+2160 && !depth);
    regs[128]=0;
    queue(0,7);
    completed=7;
    tick(1);
    for (int i=0;i<4;i++) tick(1);
    assert(panel_flip_failed && !panel_flip_ready && regs[20]==A6_FB_PA);
    regs[128]=0;
    panel_flip_failed=false;
    sweet_gpu_panel_anchor(A6_FB_PA,4320);
    queue(1,8);
    completed=8;
    stage_pend[1].src_stride=4320;
    slots[1][0]=42;
    tick(1);
    assert(panel_flip_failed && pixels[0]==42 && cleans>=5 && !stage_pend[1].valid);
    for (int i=0;i<60;i++) tick(1);
    puts("PASS copy, fence, vsync, busy, split, partial, cancel, timeout");
}
