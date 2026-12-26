/* Replays the kernel capture, copy and flush code with a simulated GPU. */
#include <assert.h>
#include <sys/types.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <errno.h>
#include "sweet_a6xx.h"
#include "SweetDisplayMask.h"
typedef uintptr_t vm_offset_t;
typedef uint32_t ppnum_t;
typedef uint64_t addr64_t;
#define PAGE_SIZE 16384
#define pmap_find_phys(map, va) ((va) / PAGE_SIZE)
#define ptoa_64(n) ((uint64_t)(n) * PAGE_SIZE)
#define KERN_SUCCESS 0
#define kmem_alloc(m, ptr, size, flags, tag) ((*(ptr) = (uintptr_t)calloc(1,size)) ? 0 : -1)
#define flush_dcache64(a,b,c) ((void)(b))
#define os_atomic_load(p,o) (*(p))
#define os_atomic_store(p,v,o) (*(p)=(v))
#define os_atomic_cmpxchg(p,a,b,o) ((*(p)==(a)) ? (*(p)=(b),true) : false)
#define lck_mtx_lock(p) ((void)0)
#define lck_mtx_unlock(p) ((void)0)
#define a6_log(...) ((void)0)
#define absolutetime_to_nanoseconds(t,v) (*(v)=(t))
#define sweet_gpu_stage_enabled() 1
#define sweet_gpu_map_user(va,pages,n,size) (*(va)=0x200000000ULL,0)
static uint64_t ticks, recoveries, pool_kva;
static uint32_t panel_w = 12, panel_h = 8, done;
static bool gpu_ready = true;
static struct { uint32_t npages, page_size; } slot[8];
static struct a6_gpu gpu;
static uint64_t mach_absolute_time(void) { return ++ticks; }
uint32_t a6_fence_read(const struct a6_gpu *g) { (void)g; return done; }
bool a6_fence_done(const struct a6_gpu *g, uint32_t f) {
    return (int32_t)(a6_fence_read(g)-f)>=0;
}
uint32_t a6_blit_ib(const struct a6_gpu *g, const struct a6_blit *b, uint32_t *ib) {
    (void)g; (void)ib;
    assert(!b->filter && b->dst_iova == 0x200000000ULL && b->dst_pitch == 64);
    assert(!b->dx && !b->dy && b->dw == b->sw && b->dh == b->sh);
    return 1;
}
#include "hooks.inc"

#define __unused __attribute__((unused))
#define FWRITE 2
#define PZERO 0
#define PCATCH 1
#define hz 100
#define MAX(a,b) ((a)>(b)?(a):(b))
#define MIN(a,b) ((a)<(b)?(a):(b))
#define tsleep(c,p,s,t) EWOULDBLOCK
#define uio_offset(u) ((u)->off)
#define uio_resid(u) ((u)->resid)
struct proc;
struct uio { off_t off; int resid; uint8_t buf[32]; };
static int uiomove(char *p, int n, struct uio *u) {
    assert(n <= u->resid);
    memcpy(u->buf, p, n);
    u->off += n;
    u->resid -= n;
    return 0;
}
#include "reader.inc"

int main(void) {
    pool_kva = (uintptr_t)calloc(1, A6_POOL_SIZE);
    assert(pool_kva);
    slot[2].npages = 1;
    slot[2].page_size = PAGE_SIZE;
    struct a6_blit f = {
        .src_w=10, .src_h=8, .src_pitch=64, .sx=1, .sy=2, .sw=6, .sh=4,
        .dx=3, .dy=1, .dw=6, .dh=4, .dst_pitch=64, .filter=true
    };
    uint8_t *data = NULL;
    uint32_t size = 0;
    struct uio u = { .resid=32 };
    assert(sd_cap_open(0,FWRITE,0,NULL)==EACCES);
    assert(sd_cap_open(0,0,0,NULL)==0);
    assert(sd_cap_open(0,0,0,NULL)==EBUSY);
    assert(sd_cap_read(0,&u,0)==ETIMEDOUT);
    assert(sd_cap_close(0,0,0,NULL)==0);
    assert(cap_is(CAP_IDLE));
    assert(!sweet_cap_arm());
    assert(cap_begin(&f, 123, 2, 1, 0, 0, 0, NULL));
    cap_h.fence=4;
    cap_h.seq=7;
    stage_pend[1]=(struct sweet_stage_pending){4,3,1,6,4,64,7,true};
    cap_set(CAP_PENDING);
    sweet_stage_cancel_locked();
    assert(sweet_cap_data(&data,&size)==EIO);
    assert(sd_cap_open(0,0,0,NULL)==0);
    assert(cap_begin(&f, 124, 2, 1, 0, 0, 0, NULL));
    cap_h.seq=9;
    cap_h.fence=11;
    cap_h.prior=10;
    cap_h.queued=mach_absolute_time();
    stage_pend[1]=(struct sweet_stage_pending){11,3,1,6,4,64,9,true};
    cap_set(CAP_PENDING);
    assert(sweet_cap_arm()==EBUSY);
    uint8_t dst[8*48];
    memset(dst,0xee,sizeof(dst));
    uint8_t *stage=(uint8_t *)(pool_kva+DISPLAY_STAGE_OFF1);
    memset(stage,0xbb,64*8);
    memset((void *)cap_src,0xaa,64*4);
    for (int y=0;y<4;y++) {
        for (int x=0;x<24;x++) {
            stage[(y+1)*64+12+x]=((uint8_t *)cap_src)[64*y+x]=(uint8_t)(24*y+x);
        }
    }
    done=10;
    sweet_gpu_stage_flush((uintptr_t)dst,48);
    assert(dst[60]==0xee && sweet_cap_data(&data,&size)==EAGAIN);
    done=12;
    sweet_gpu_stage_flush((uintptr_t)dst,48);
    assert(dst[59]==0xee && dst[60]==0 && dst[84]==0xee);
    assert(sweet_cap_data(&data,&size)==0 && size==176+3*96);
    memset(stage,0,64*8);
    memset(dst,0,sizeof(dst));
    for (unsigned i=176;i<size;i++) {
        assert(data[i]==(i-176)%96);
    }
    while (u.off < size) {
        u.resid = 31;
        off_t start = u.off;
        assert(sd_cap_read(0,&u,0)==0 && u.off>start);
        assert(!memcmp(data+start,u.buf,u.off-start));
        assert(fwrite(u.buf,1,u.off-start,stdout)==(size_t)(u.off-start));
    }
    u.resid = 31;
    assert(sd_cap_read(0,&u,0)==0 && u.resid==31);
    u.off = -1;
    assert(sd_cap_read(0,&u,0)==EINVAL);
    assert(sd_cap_close(0,0,0,NULL)==0);
    free((void *)pool_kva);
    free((void *)cap_src);
    free((void *)cap_wire);
    return 0;
}
