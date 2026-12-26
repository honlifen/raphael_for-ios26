/* Read registration and voice status on the primary QMI subscription.
 * Wire reference: libqmi data/qmi-service-imsa.json, Redfin pdcread.c.
 * No radio-mode, call, APN, profile, or data-session changes. */
#include <stdint.h>
#include <stdio.h>
#include <stddef.h>

static int decode(const uint8_t *buf, size_t len, unsigned wanted, int *value)
{
    int found = 0, result = -1, field = -1;
    *value = -1;
    while (len) {
        if (len < 3)
            return -1;
        unsigned tag = buf[0], n = buf[1] | ((unsigned)buf[2] << 8);
        if (n > len - 3)
            return -1;
        const uint8_t *p = buf + 3;
        if (tag == 2) {
            if (n != 4 || result != -1)
                return -1;
            unsigned ok = p[0] | ((unsigned)p[1] << 8);
            unsigned err = p[2] | ((unsigned)p[3] << 8);
            if (ok > 1 || (ok == 0) != (err == 0))
                return -1;
            result = (int)err;
        } else if (wanted && tag == wanted) {
            if (found || n != 4 || p[1] || p[2] || p[3] || p[0] > (wanted == 0x11 ? 2 : 3))
                return -1;
            found = 1;
            field = p[0];
        }
        buf += n + 3;
        len -= n + 3;
    }
    if (!result)
        *value = field;
    return result;
}

#ifdef HOST_TEST
#include <assert.h>
int main(void)
{
    int v;
    uint8_t ok[] = {2,4,0,0,0,0,0,0x12,4,0,2,0,0,0};
    uint8_t fail[] = {2,4,0,1,0,0x46,0};
    assert(!decode(ok,sizeof(ok),0x12,&v) && v == 2);
    assert(!decode(ok,sizeof(ok),0x11,&v) && v == -1);
    assert(decode(fail,sizeof(fail),0x12,&v) == 0x46 && v == -1);
    for (size_t n = 0; n < sizeof(ok); n++)
        if (n != 7)
            assert(decode(ok,n,0x12,&v) == -1);
    ok[7] = 2;
    assert(decode(ok,sizeof(ok),0x12,&v) == -1);
    puts("IMSA TLV tests passed");
}
#else
#include "qmi_cellular.h"
#include <unistd.h>
#include <time.h>
#ifndef MOCK_CLOCK
static int64_t now_ms(void)
{
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts))
        return -1;
    return (int64_t)ts.tv_sec * 1000 + ts.tv_nsec / 1000000;
}
#endif
static int query(struct qmi_ctx *ctx, unsigned msg, int *value)
{
    const uint8_t bind_primary[] = {0x10,4,0,0,0,0,0};
    uint8_t response[4096];
    size_t n = 0;
    *value = -1;
    if (msg != 0x20 && msg != 0x21 && msg != 0x33)
        return -1;
    if (qmi_request(ctx,0x21,msg,bind_primary,msg == 0x33 ? sizeof(bind_primary) : 0,
                    response,sizeof(response),&n,2500) < 0 || n > sizeof(response))
        return -1;
    return decode(response,n,msg == 0x20 ? 0x12 : msg == 0x21 ? 0x11 : 0,value);
}

int main(void)
{
    static struct qmi_ctx ctx;
    int registration = -1, voice = -1, unused;
    ctx.fd = -1;
    int64_t start = now_ms();
    if (start < 0)
        return 1;
    int64_t next = start;
    int bound = 0, samples = 0, failed = 1;
    for (;;) {
        int64_t now = now_ms();
        if (now < start || now - start >= 115000)
            break;
        if (ctx.fd < 0 && qmi_open(&ctx,HOT_QRTR_SOCK) != 0) {
            usleep(500000);
            continue;
        }
        if (qmi_drain_rx(&ctx,500) < 0) {
            qmi_close(&ctx);
            bound = 0;
            usleep(500000);
            continue;
        }
        if (now < next || !qmi_has_service(&ctx,0x21))
            continue;
        int rc = query(&ctx,0x20,&registration);
        if (rc == 0x46 && !bound) {
            rc = query(&ctx,0x33,&unused);
            if (!rc) {
                bound = 1;
                rc = query(&ctx,0x20,&registration);
            }
        }
        voice = -1;
        int svc = !rc ? query(&ctx,0x21,&voice) : -1;
        printf("IMSA t_ms=%lld reg_rc=%d registration=%d voice_rc=%d voice=%d\n",
               (long long)(now-start),rc,registration,svc,voice);
        fflush(stdout);
        failed = rc || svc || registration < 0 || voice < 0;
        if (++samples == 10 || rc || svc)
            break;
        next = now + 10000;
    }
    if (ctx.fd >= 0)
        qmi_close(&ctx);
    if (!samples)
        puts("IMSA unavailable");
    return failed;
}
#endif
