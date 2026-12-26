#ifndef ROCOLLECT_SHA256_H
#define ROCOLLECT_SHA256_H
typedef unsigned char u8;
typedef unsigned int u32;
typedef unsigned long long u64;
typedef struct {
    u32 h[8];
    u64 bits;
    u8 buf[64];
    u32 used;
} sha256_ctx;
void sha256_init(sha256_ctx *c);
void sha256_update(sha256_ctx *c, const void *data, u64 len);
void sha256_final(sha256_ctx *c, u8 out[32]);
#endif
