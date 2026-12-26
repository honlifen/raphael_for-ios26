/* Simulate IMSA responses without connecting to a modem. */
#include <stdint.h>
#define MOCK_CLOCK
static int64_t elapsed;
static int64_t now_ms(void) { return elapsed; }
#define main run_probe
#include "ims_status.c"
#undef main
#include <assert.h>
#include <string.h>

static unsigned mode, count, closed;
int qmi_open(struct qmi_ctx *ctx, const char *path)
{
    assert(!strcmp(path, HOT_QRTR_SOCK));
    ctx->fd = 5;
    return 0;
}
void qmi_close(struct qmi_ctx *ctx)
{
    ctx->fd = -1;
    closed++;
}
int qmi_drain_rx(struct qmi_ctx *ctx, unsigned ms)
{
    assert(ctx->fd == 5 && ms == 500);
    elapsed += ms;
    return 0;
}
bool qmi_has_service(const struct qmi_ctx *ctx, uint32_t svc)
{
    assert(ctx->fd == 5 && svc == 0x21);
    return mode != 3 && (mode != 4 || elapsed >= 15000);
}
int qmi_request(struct qmi_ctx *ctx, uint32_t svc, uint16_t msg,
                const uint8_t *req, size_t len, uint8_t *rsp,
                size_t cap, size_t *n, unsigned ms)
{
    assert(ctx->fd == 5 && svc == 0x21 && cap >= 14 && ms == 2500);
    static const uint16_t binding[] = {0x20,0x33,0x20,0x21};
    static const uint16_t plain[] = {0x20,0x21};
    assert(count < 22);
    assert(msg == (mode == 1 && count < 4 ? binding[count] : plain[count % 2]));
    count++;
    if (msg == 0x33) {
        const uint8_t primary[] = {0x10,4,0,0,0,0,0};
        assert(len == sizeof(primary) && memcmp(req,primary,len) == 0);
    } else {
        assert(!len);
    }
    uint8_t reply[] = {2,4,0,0,0,0,0, msg == 0x20 ? 0x12 : 0x11,4,0,2,0,0,0};
    *n = msg == 0x33 ? 7 : sizeof(reply);
    if (mode == 4 && elapsed < 40000) reply[10] = 0;
    if (count == 1 && (mode == 1 || mode == 2)) {
        *n = 7;
        reply[3] = 1;
        reply[5] = mode == 1 ? 0x46 : 0x03;
    }
    memcpy(rsp,reply,*n);
    return 0;
}
int main(void)
{
    for (mode = 0; mode < 5; mode++) {
        elapsed = count = closed = 0;
        assert(run_probe() == (mode == 2 || mode == 3));
        const unsigned expected[] = {20,22,1,0,20};
        assert(count == expected[mode]);
        assert(elapsed <= 115000);
        if (mode == 4)
            assert(elapsed >= 105000);
        assert(closed == 1);
    }
    puts("IMSA mock transport: plain, primary bind, rejected, absent, delayed OK");
}
