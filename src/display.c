// Standalone AArch64 UEFI diagnostic. Reads the active GOP mode, then returns.
typedef unsigned long long U64;
typedef unsigned int U32;
typedef unsigned short U16;
typedef struct { U32 a; U16 b, c; unsigned char d[8]; } Guid;
typedef struct Console Console;
struct Console { void *reset; U64 (*print)(Console *, const U16 *); };
typedef struct {
    unsigned char header[24];
    void *services[37];
    U64 (*locate)(Guid *, void *, void **);
} Boot;
typedef struct {
    unsigned char header[24];
    U16 *vendor;
    U32 revision;
    void *inputHandle, *input, *outputHandle;
    Console *output;
    void *errorHandle, *error, *runtime;
    Boot *boot;
} System;
typedef struct { U32 version, width, height, format, mask[4], stride; } Info;
typedef struct { U32 max, current; Info *info; U64 size, base, bytes; } Mode;
typedef struct { void *query, *set, *blt; Mode *mode; } Graphics;
_Static_assert(__builtin_offsetof(Boot, locate)==320, "LocateProtocol offset");
_Static_assert(__builtin_offsetof(System, boot)==96, "BootServices offset");

static void number(Console *out, U32 n) {
    U16 buf[11] = {0};
    int i = 10;
    do { buf[--i] = '0'+n%10; n/=10; } while (n);
    out->print(out,buf+i);
}
U64 efi_main(void *image, System *st) {
    (void)image;
    Guid guid = {0x9042a9de,0x23dc,0x4a38,{0x96,0xfb,0x7a,0xde,0xd0,0x80,0x51,0x6a}};
    Console *out = st->output;
    if (!out || !out->print || !st->boot) return (1ULL<<63)|3;
    void *ptr = 0;
    U64 status = st->boot->locate(&guid,0,&ptr);
    Graphics *g = ptr;
    if (status || !g || !g->mode || !g->mode->info || g->mode->size < sizeof(Info)) {
        out->print(out,u"Raphael: no active GOP mode\r\n");
        return status ? status : (1ULL<<63)|3;
    }
    Info *info = g->mode->info;
    out->print(out,u"Raphael GOP "); number(out,info->width);
    out->print(out,u"x"); number(out,info->height);
    out->print(out,u" stride="); number(out,info->stride);
    out->print(out,u" format="); number(out,info->format);
    out->print(out,u"\r\n");
    return 0;
}
