#include <assert.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <stdio.h>
#include <stdarg.h>
#define LCK_MTX_DECLARE(name, group) int name
static void lck_mtx_lock(int *v) { assert(!*v); *v = 1; }
static void lck_mtx_unlock(int *v) { assert(*v); *v = 0; }
static char message[256];
static void a6_log(const char *fmt, ...) {
    va_list args;
    va_start(args, fmt);
    vsnprintf(message, sizeof message, fmt, args);
    va_end(args);
}
static const char *client = "Preferences";
static void proc_selfname(char *buf,int size) { snprintf(buf,size,"%s",client); }
#include "pool.inc"
#define MB (1024ULL * 1024)
int main(void) {
    uint64_t blocks[63], pa;
    for (int i = 0; i < 63; i++) assert(!sweet_gpu_pool_alloc(16 * MB, &blocks[i]));
    assert(!sweet_gpu_pool_avail());
    assert(sweet_gpu_pool_alloc(24 * MB, &pa) < 0);
    assert(strstr(message, "free_bytes=0 largest=0 holes=0"));
    for (int i = 0; i < 8; i += 2) sweet_gpu_pool_free(blocks[i], 16 * MB);
    assert(sweet_gpu_pool_avail() == 64 * MB);
    assert(sweet_gpu_pool_try_alloc(24 * MB, &pa) < 0 && gpool_failures == 1);
    assert(sweet_gpu_pool_alloc(24 * MB, &pa) < 0 && gpool_failures == 2);
    puts(message);
    assert(strstr(message,"owner=3"));
    client="app-private";
    assert(sweet_gpu_pool_alloc(24 * MB, &pa)<0);
    assert(strstr(message,"owner=0") && !strstr(message,client));
    assert(strstr(message, "free_bytes=67108864 largest=16777216 holes=4"));
    assert(!sweet_gpu_pool_alloc(12 * MB, &pa));
    sweet_gpu_pool_free(pa, 12 * MB);
    sweet_gpu_pool_free(blocks[1], 16 * MB);
    assert(!sweet_gpu_pool_alloc(24 * MB, &pa));
    assert(gpool_failures == 3 && !sweet_gpool_lock);
}
