/* Raphael D1: inspect only the apps SMMU global table already used by wland.
 * No IPA register access, no context-bank writes, no firmware calls. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

enum { SLOTS = 94, NSID = 3 };
struct entry { uint32_t smr, s2cr; };

static int matches(uint32_t smr, unsigned sid)
{
    unsigned mask = (smr >> 16) & 0x7fff;
    return (smr >> 31) && !((smr ^ sid) & ~mask & 0x7fff);
}

static int summarize(const struct entry table[SLOTS], unsigned sid,
                     unsigned *slot, unsigned *type, unsigned *bank)
{
    int count = 0;
    for (unsigned i = 0; i < SLOTS; i++) {
        if (matches(table[i].smr, sid)) {
            *slot = i;
            *type = (table[i].s2cr >> 16) & 3;
            *bank = table[i].s2cr & 255;
            count++;
        }
    }
    return count;
}

#ifdef HOST_TEST
#include <assert.h>
int main(void)
{
    struct entry t[SLOTS] = {0};
    unsigned slot, type, bank;
    t[0].smr = 0x520;
    assert(!summarize(t, 0x520, &slot, &type, &bank));
    t[93] = (struct entry){0x80010520, 4};
    assert(summarize(t, 0x521, &slot, &type, &bank) == 1);
    assert(slot == 93 && type == 0 && bank == 4);
    assert(!matches(t[93].smr, 0x522));
    t[2] = (struct entry){0x80000520, 0x10000};
    assert(summarize(t, 0x520, &slot, &type, &bank) == 2);
    t[93].smr = 0;
    assert(summarize(t, 0x520, &slot, &type, &bank) == 1 && type == 1);
    t[2].s2cr = 0x20000;
    assert(summarize(t, 0x520, &slot, &type, &bank) == 1 && type == 2);
    puts("PASS invalid, masked, unmatched, duplicate, bypass, fault");
}
#else
#include <fcntl.h>
#include <ifaddrs.h>
#include <net/if.h>
#include <sys/socket.h>
#include <sys/sysctl.h>
#include <unistd.h>

static int online(void)
{
    struct ifaddrs *list = NULL;
    int up = 0;
    if (getifaddrs(&list))
        return 0;
    for (struct ifaddrs *p = list; p; p = p->ifa_next)
        if (p->ifa_addr && p->ifa_addr->sa_family == AF_INET &&
            (p->ifa_flags & IFF_UP) && p->ifa_name && !strcmp(p->ifa_name, "en0"))
            up = 1;
    freeifaddrs(list);
    return up;
}

static int word(int fd, unsigned off, uint32_t *out)
{
    return pread(fd, out, 4, 0x15000000LL + off) == 4 ? 0 : -1;
}

static int snapshot(int fd, struct entry t[SLOTS])
{
    uint32_t id0, id1, cr;
    if (word(fd, 0x20, &id0) || word(fd, 0x24, &id1) || word(fd, 0, &cr) ||
        id0 != 0x4c017e5e || id1 != 0x60000038 || cr != 0x00230406)
        return -1;
    for (unsigned i = 0; i < SLOTS; i++) {
        if (word(fd, 0x800 + 4*i, &t[i].smr) ||
            word(fd, 0xc00 + 4*i, &t[i].s2cr))
            return -1;
    }
    return 0;
}

int main(void)
{
    struct entry a[SLOTS] = {0}, b[SLOTS] = {0};
    setvbuf(stdout, NULL, _IONBF, 0);
    puts("IPA110 start");
    uint64_t ram = 0;
    size_t size = sizeof(ram);
    if (!sysctlbyname("hw.memsize", &ram, &size, NULL, 0) && size == sizeof(ram))
        printf("IPA110 memory_MiB=%llu\n", (unsigned long long)(ram >> 20));
    for (int i = 0; i < 60 && !online(); i++)
        sleep(3);
    if (!online()) {
        puts("IPA110 skipped en0");
        return 1;
    }
    int fd = open("/dev/pmem", O_RDONLY);
    if (fd < 0) {
        puts("IPA110 unavailable");
        return 1;
    }
    int rc = snapshot(fd, a);
    if (!rc) {
        usleep(200000);
        rc = !online() || snapshot(fd, b);
    }
    close(fd);
    if (rc || memcmp(a, b, sizeof(a))) {
        puts("IPA110 invalid or unstable");
        return 1;
    }
    for (unsigned sid = 0x520; sid < 0x520 + NSID; sid++) {
        unsigned slot = 0, type = 0, bank = 0;
        int hits = summarize(a, sid, &slot, &type, &bank);
        printf("IPA110 sid=%x hits=%d", sid, hits);
        if (hits == 1) {
            printf(" slot=%u type=%u", slot, type);
            if (!type)
                printf(" cb=%u", bank);
        }
        puts("");
    }
    puts("IPA110 complete");
    return 0;
}
#endif
