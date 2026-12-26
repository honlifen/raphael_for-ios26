/* rocollect init: minimal read-only userdata collector.
 * - no Android init / fs_mgr / vold / TWRP / automount / fsck / decrypt / swap
 * - finds userdata by /proc/partitions size, opens O_RDONLY|O_DIRECT, BLKROSET
 * - validates HFSX volume header (sig HX, blockSize 4096, totalBlocks 7340032 -> 30,064,771,072)
 * - reads exactly 0..30,064,771,072, computes SHA-256 locally
 * - exposes exactly a 28GiB read-only loop device to the host through a USB configfs
 *   mass_storage gadget (raw block only; logs go to console, not the USB data stream)
 * Freestanding: no libc.  aarch64-linux, -nostdlib -static.
 */
typedef unsigned short u16; typedef long s64;

#define SYS_read 63
#define SYS_write 64
#define SYS_close 57
#define SYS_ioctl 29
#define SYS_mount 40
#define SYS_openat 56
#define SYS_pread64 67
#define SYS_nanosleep 101
#define SYS_mkdirat 34
#define SYS_symlinkat 36
#define SYS_getdents64 61
#define SYS_exit_group 94
#define SYS_mknodat 33
#define AT_FDCWD (-100)
#define O_RDONLY 0
#define O_WRONLY 1
#define O_RDWR 2
#define O_DIRECT 0x4000
#define O_DIRECTORY 0x10000
#define O_CREAT 0x40
#define O_TRUNC 0x200

#define BLKROSET 0x125D
#define BLKROGET 0x125E
#define BLKGETSIZE64 0x80081272
#define LOOP_SET_FD 0x4C00
#define LOOP_SET_STATUS64 0x4C04
#define LOOP_GET_STATUS64 0x4C05
#define LOOP_CTL_GET_FREE 0x4C82

#define PART_BYTES 119344705536ULL      /* fastboot getvar partition-size:userdata = 0x1BC97FB000 */
#define READ_BYTES 30064771072ULL       /* 28 GiB = 7,340,032 * 4096 = HFSX totalBlocks*blockSize */

#include "sha256.h"

static long sc(long n, long a, long b, long c, long d, long e, long f) {
    register long x0 asm("x0") = a; register long x1 asm("x1") = b; register long x2 asm("x2") = c;
    register long x3 asm("x3") = d; register long x4 asm("x4") = e; register long x5 asm("x5") = f;
    register long x8 asm("x8") = n;
    asm volatile("svc #0" : "+r"(x0) : "r"(x1), "r"(x2), "r"(x3), "r"(x4), "r"(x5), "r"(x8) : "memory");
    return x0;
}
static long sc4(long n, long a, long b, long c, long d) { return sc(n,a,b,c,d,0,0); }
static long sc3(long n, long a, long b, long c) { return sc(n,a,b,c,0,0,0); }
static long sc2(long n, long a, long b) { return sc(n,a,b,0,0,0,0); }

void *memcpy(void *d, const void *s, unsigned long n) { u8 *a=d; const u8 *b=s; while(n--) *a++=*b++; return d; }
void *memset(void *d, int c, unsigned long n) { u8 *a=d; while(n--) *a++=(u8)c; return d; }
static unsigned long slen(const char *s) { unsigned long n=0; while(s[n]) n++; return n; }
static int streq(const char *a, const char *b) { while(*a&&*a==*b){a++;b++;} return *a==*b; }
static int contains(const char *hay, const char *needle) { for(int i=0; hay[i]; i++){ int j=0; while(needle[j] && hay[i+j]==needle[j]) j++; if(!needle[j]) return 1; } return 0; }

static int logfd = 1;
static void out(const char *s) { sc3(SYS_write, logfd, (long)s, (long)slen(s)); }
static void outhex(const u8 *p, int n) { static const char H[]="0123456789abcdef"; char b[128]; int i; for(i=0;i<n&&i<60;i++){b[i*2]=H[p[i]>>4];b[i*2+1]=H[p[i]&15];} b[i*2]=0; out(b); }
static void outu64(u64 v) { char b[32]; int i=30; b[31]=0; if(!v){out("0");return;} while(v){b[i--]='0'+(v%10);v/=10;} out(b+i+1); }

static void fail(const char *msg) {
    out("ROCOLLECT: FAIL: "); out(msg); out("\n");
    for (;;) { struct { long s,ns; } ts={10,0}; sc2(SYS_nanosleep,(long)&ts,0); }
}

static int open_rd(const char *p) { return (int)sc4(SYS_openat, AT_FDCWD, (long)p, O_RDONLY, 0); }
static long readfile(const char *p, char *buf, long cap) {
    int fd = open_rd(p); long n=0; if (fd<0) return -1;
    while (n < cap-1) { long r = sc3(SYS_read, fd, (long)(buf+n), cap-1-n); if (r<=0) break; n += r; }
    sc2(SYS_close, fd, 0); buf[n]=0; return n;
}
static int write_attr(const char *path, const char *val) {
    int fd = (int)sc4(SYS_openat, AT_FDCWD, (long)path, O_WRONLY, 0);
    if (fd < 0) return -1;
    long r = sc3(SYS_write, fd, (long)val, (long)slen(val));
    sc2(SYS_close, fd, 0);
    return r == (long)slen(val) ? 0 : -1;
}
static int mkdir_p(const char *path) { return (int)sc3(SYS_mkdirat, AT_FDCWD, (long)path, 0755); }

static int parse_u64(const char **pp, u64 *out) {
    const char *p=*pp; u64 v=0; int any=0;
    while(*p==' ')p++;
    while(*p>='0'&&*p<='9'){ v=v*10+(u64)(*p-'0'); p++; any=1; }
    if(!any) return 0; *pp=p; *out=v; return 1;
}

/* Build the absolute /dev path for a partition name from /proc/partitions. */
static u64 g_maj = 0, g_min = 0;
static int find_userdata(char *name, long cap) {
    static char buff[65536]; long n=readfile("/proc/partitions", buff, sizeof(buff)); if(n<=0) return 0;
    const char *p=buff;
    while(*p) {
        const char *e=p; while(*e && *e!='\n') e++;
        const char *q=p; u64 maj,mn,blk;
        if(parse_u64(&q,&maj) && parse_u64(&q,&mn) && parse_u64(&q,&blk)) {
            while(*q==' ')q++;
            if (blk*1024ULL == PART_BYTES) {
                long i=0; while(q[i] && q[i]!='\n' && q[i]!=' ' && i<cap-1){ name[i]=q[i]; i++; } name[i]=0; g_maj=maj; g_min=mn; return 1;
            }
        }
        p = *e ? e+1 : e;
    }
    return 0;
}

static int read_exact_at(int fd, u8 *buf, u64 off, u64 len) {
    u64 done=0;
    while(done<len) {
        long r = sc(SYS_pread64, fd, (long)(buf), (long)(len-done), (long)(off+done), 0, 0);
        if (r == -4) continue;                    /* EINTR */
        if (r <= 0) return 0;                     /* short read or error: never pad zero */
        if ((u64)r > len-done) return 0;
        done += (u64)r;
    }
    return 1;
}

static u32 rd_be32(const u8 *p){ return (u32)p[0]<<24 | (u32)p[1]<<16 | (u32)p[2]<<8 | p[3]; }

struct loop_info64 {
    u64 lo_device, lo_inode, lo_rdevice, lo_offset, lo_sizelimit;
    u32 lo_number, lo_encrypt_type, lo_encrypt_key_size, lo_flags;
    u8  lo_file_name[64]; u8 lo_crypt_name[64]; u8 lo_encrypt_key[32]; u64 lo_init[2];
};

static int list_udc(char *dst, long cap) {
    int fd = (int)sc4(SYS_openat, AT_FDCWD, (long)"/sys/class/udc", O_RDONLY|O_DIRECTORY, 0);
    if (fd < 0) return 0;
    static char buf[4096]; long n = sc3(SYS_getdents64, fd, (long)buf, sizeof(buf)); sc2(SYS_close, fd, 0);
    if (n <= 0) return 0;
    long off=0;
    while(off<n) {
        u16 reclen = *(u16*)(buf+off+16);
        char *nm = buf+off+19;
        if (!(nm[0]=='.' && (nm[1]==0 || (nm[1]=='.'&&nm[2]==0)))) {
            long i=0; while(nm[i]&&i<cap-1){dst[i]=nm[i];i++;} dst[i]=0; return 1;
        }
        off += reclen;
    }
    return 0;
}

static u8 firstblk[4096] __attribute__((aligned(4096)));
static u8 iobuf[1048576] __attribute__((aligned(4096)));

void _start(void) {
    sc3(SYS_mkdirat, AT_FDCWD, (long)"/proc", 0755); sc3(SYS_mkdirat, AT_FDCWD, (long)"/sys", 0755); sc3(SYS_mkdirat, AT_FDCWD, (long)"/dev", 0755);
    sc4(SYS_mount, (long)"proc", (long)"/proc", (long)"proc", 0);
    sc4(SYS_mount, (long)"sysfs", (long)"/sys", (long)"sysfs", 0);
    sc4(SYS_mknodat, AT_FDCWD, (long)"/dev/console", 0020600, (5u<<8)|1u);
    { int cf = (int)sc4(SYS_openat, AT_FDCWD, (long)"/dev/console", O_WRONLY, 0); if (cf >= 0) logfd = cf; }
    out("ROCOLLECT: start\n");

    char name[64]; if (!find_userdata(name, sizeof(name))) fail("userdata partition (size 0x1BC97FB000) not found in /proc/partitions");
    out("ROCOLLECT: userdata partition = "); out(name); out("\n");
    { char ue[160]; int i=0; const char *a="/sys/class/block/"; while(a[i]){ue[i]=a[i]; i++;} int j=0; while(name[j]) ue[i++]=name[j++]; const char *b="/uevent"; for(int k=0;b[k];k++) ue[i++]=b[k]; ue[i]=0;
      static char ub[4096]; long un=readfile(ue, ub, sizeof(ub));
      if (un<=0 || !contains(ub,"PARTNAME=userdata")) fail("PARTNAME=userdata cross-check failed"); }

    char devpath[128]; { int i=0; const char *a="/dev/"; while(a[i]){devpath[i]=a[i];i++;} int j=0; while(name[j]){devpath[i++]=name[j++];} devpath[i]=0; }
    sc4(SYS_mknodat, AT_FDCWD, (long)devpath, 0060600, (g_maj<<8)|g_min);
    int fd = (int)sc4(SYS_openat, AT_FDCWD, (long)devpath, O_RDONLY|O_DIRECT, 0);
    if (fd < 0) fail("cannot open userdata O_RDONLY|O_DIRECT");

    int ro = 1; long ir = sc3(SYS_ioctl, fd, BLKROSET, (long)&ro);
    if (ir < 0) fail("BLKROSET failed");
    { int gro=0; if (sc3(SYS_ioctl, fd, BLKROGET, (long)&gro) < 0 || gro != 1) fail("BLKROGET after BLKROSET != 1"); }
    u64 sz = 0; long isz = sc3(SYS_ioctl, fd, BLKGETSIZE64, (long)&sz);
    if (isz < 0 || sz != PART_BYTES) fail("BLKGETSIZE64 != 0x1BC97FB000 / ioctl error");

    if (!read_exact_at(fd, firstblk, 0, 4096)) fail("read first 4096");
    if (!(firstblk[1024]=='H' && firstblk[1025]=='X')) fail("HFSX volume header signature != HX");
    u32 bs = rd_be32(firstblk+1024+40), tb = rd_be32(firstblk+1024+44);
    if (bs != 4096) fail("HFSX blockSize != 4096");
    if ((u64)tb*bs != READ_BYTES) fail("HFSX totalBlocks*blockSize != 30064771072");
    out("ROCOLLECT: HFSX ok blockSize=4096 totalBlocks="); outu64(tb); out(" bytes="); outu64((u64)tb*bs); out("\n");

    /* device-side SHA-256 over exactly [0, 30064771072) */
    sha256_ctx c; sha256_init(&c); u64 off=0;
    while (off < READ_BYTES) {
        u64 want = READ_BYTES - off; if (want > sizeof(iobuf)) want = sizeof(iobuf);
        if (!read_exact_at(fd, iobuf, off, want)) fail("short read during device SHA");
        sha256_update(&c, iobuf, want); off += want;
        if ((off & 0x3fffffffULL) == 0) { out("ROCOLLECT: sha_progress "); outu64(off >> 30); out("/28 GiB\n"); }
    }
    u8 dig[32]; sha256_final(&c, dig);
    out("ROCOLLECT: devsha256="); outhex(dig,32); out("\n");
    { static u8 df[4096]; int i3=0; static const char H[]="0123456789abcdef"; memset(df,0,sizeof(df));
      while(i3<32){ df[i3*2]=H[dig[i3]>>4]; df[i3*2+1]=H[dig[i3]&15]; i3++; } df[64]='\n';
      int f= (int)sc4(SYS_openat, AT_FDCWD, (long)"/tmp/devsha.txt", O_WRONLY|O_CREAT|O_TRUNC, 0644);
      if (f>=0) { sc3(SYS_write, f, (long)df, 4096); sc2(SYS_close, f, 0); } }

    /* loop device: exactly 28GiB read-only view of the same fd */
    char looppath[32];
    {
      sc4(SYS_mknodat, AT_FDCWD, (long)"/dev/loop-control", 0020600, (10u<<8)|237u);
      int ctl = (int)sc4(SYS_openat, AT_FDCWD, (long)"/dev/loop-control", O_RDWR, 0);
      long num = -1; if (ctl >= 0) { num = sc3(SYS_ioctl, ctl, LOOP_CTL_GET_FREE, 0); sc2(SYS_close, ctl, 0); }
      if (num < 0) num = 0;
      { int i2=0; const char *a="/dev/loop"; while(a[i2]){looppath[i2]=a[i2];i2++;}
        char tmp[8]; int t=0; if(num==0) tmp[t++]='0'; else { char rev[8]; int r=0; long q=num; while(q){rev[r++]='0'+(q%10);q/=10;} while(r) tmp[t++]=rev[--r]; }
        for(int k=0;k<t;k++) looppath[i2++]=tmp[k]; looppath[i2]=0; }
      int lfd = (int)sc4(SYS_openat, AT_FDCWD, (long)looppath, O_RDWR, 0);
      if (lfd < 0) { sc4(SYS_mknodat, AT_FDCWD, (long)looppath, 0060600, (7<<8)|num); lfd = (int)sc4(SYS_openat, AT_FDCWD, (long)looppath, O_RDWR, 0); }
      if (lfd < 0) fail("cannot open loop device");
      if (sc3(SYS_ioctl, lfd, LOOP_SET_FD, fd) < 0) fail("LOOP_SET_FD failed");
      struct loop_info64 li; memset(&li, 0, sizeof(li));
      li.lo_sizelimit = READ_BYTES; li.lo_flags = 1; /* LO_FLAGS_READ_ONLY */
      { const char *nm="rocollect"; int jj=0; while(nm[jj]){ li.lo_file_name[jj]=nm[jj]; jj++; } }
      if (sc3(SYS_ioctl, lfd, LOOP_SET_STATUS64, (long)&li) < 0) fail("LOOP_SET_STATUS64 failed");
      { struct loop_info64 lj; memset(&lj,0,sizeof(lj)); if (sc3(SYS_ioctl, lfd, LOOP_GET_STATUS64, (long)&lj) < 0 || (lj.lo_flags & 1) == 0 || lj.lo_sizelimit != READ_BYTES) fail("LOOP_GET_STATUS64 readback != RO/sizelimit");
        u64 lsz=0; if (sc3(SYS_ioctl, lfd, BLKGETSIZE64, (long)&lsz) < 0 || lsz != READ_BYTES) fail("loop BLKGETSIZE64 != 30064771072");
        int lro=0; if (sc3(SYS_ioctl, lfd, BLKROGET, (long)&lro) < 0 || lro != 1) fail("loop BLKROGET != 1");
        { char sp[64]; int i2=0; const char *a="/sys/block/"; while(a[i2]){sp[i2]=a[i2];i2++;} int j2=0; while(looppath[5+j2]){sp[i2++]=looppath[5+j2++];} const char *b2="/ro"; for(int k=0;b2[k];k++) sp[i2++]=b2[k]; sp[i2]=0; static char rb[16]; if (readfile(sp, rb, sizeof(rb)) < 1 || rb[0] != '1') fail("sysfs loop ro != 1"); } }
      out("ROCOLLECT: loop device ready "); out(looppath); out("\n");
    }

    /* USB configfs mass_storage gadget: host sees exactly 28GiB read-only block device */
    sc3(SYS_mkdirat, AT_FDCWD, (long)"/config", 0755);
    if (sc4(SYS_mount, (long)"none", (long)"/config", (long)"configfs", 0) < 0) fail("mount configfs");
    mkdir_p("/config/usb_gadget/g1");
    mkdir_p("/config/usb_gadget/g1/strings/0x409");
    mkdir_p("/config/usb_gadget/g1/configs/c.1");
    mkdir_p("/config/usb_gadget/g1/configs/c.1/strings/0x409");
    mkdir_p("/config/usb_gadget/g1/functions/mass_storage.0");
    if (write_attr("/config/usb_gadget/g1/idVendor", "0x18d1")<0) fail("idVendor");
    write_attr("/config/usb_gadget/g1/idProduct", "0xd00d");
    write_attr("/config/usb_gadget/g1/bcdUSB", "0x0200");
    write_attr("/config/usb_gadget/g1/bcdDevice", "0x0100");
    write_attr("/config/usb_gadget/g1/strings/0x409/serialnumber", "ROCOLLECT01");
    write_attr("/config/usb_gadget/g1/strings/0x409/manufacturer", "rocollect");
    write_attr("/config/usb_gadget/g1/strings/0x409/product", "rocollect-ums");
    write_attr("/config/usb_gadget/g1/configs/c.1/strings/0x409/configuration", "rocollect");
    if (write_attr("/config/usb_gadget/g1/functions/mass_storage.0/lun.0/file", looppath)<0) fail("lun file");
    write_attr("/config/usb_gadget/g1/functions/mass_storage.0/lun.0/ro", "1");
    write_attr("/config/usb_gadget/g1/functions/mass_storage.0/lun.0/removable", "1");
    write_attr("/config/usb_gadget/g1/functions/mass_storage.0/lun.0/nofua", "1");
    /* second read-only LUN: device-side sha256 text (4096B file), for double-end check.
       f_mass_storage configfs supports per-LUN subdirectories (lun.N); if it cannot be created
       this is a hard failure: the dual-end check needs it. */
    if (sc3(SYS_mkdirat, AT_FDCWD, (long)"/config/usb_gadget/g1/functions/mass_storage.0/lun.1", 0755) != 0) fail("lun.1 not supported");
    write_attr("/config/usb_gadget/g1/functions/mass_storage.0/lun.1/file", "/tmp/devsha.txt");
    write_attr("/config/usb_gadget/g1/functions/mass_storage.0/lun.1/ro", "1");
    write_attr("/config/usb_gadget/g1/functions/mass_storage.0/lun.1/removable", "0");
    if (sc3(SYS_symlinkat, (long)"functions/mass_storage.0", AT_FDCWD, (long)"/config/usb_gadget/g1/configs/c.1/mass_storage.0") < 0) fail("configfs symlink");
    { char udc[64]; if (!list_udc(udc, sizeof(udc))) fail("no UDC"); out("ROCOLLECT: UDC="); out(udc); out("\n");
      if (write_attr("/config/usb_gadget/g1/UDC", udc) < 0) fail("write UDC"); }
    out("ROCOLLECT: READY\n");
    for (;;) { struct { long s,ns; } ts={5,0}; sc2(SYS_nanosleep,(long)&ts,0); }
}
