#include "raphael_qmap.h"
#include <assert.h>
#include <stdio.h>

int main(void)
{
    uint8_t ip[1501] = {0x45}, wire[3020];
    for (size_t len = 20; len <= 1500; len++) {
        ip[2] = len >> 8;
        ip[3] = (uint8_t)len;
        size_t frame = rap_qmap_tx(wire, sizeof(wire), ip, len, 1500, 1);
        assert(frame == 4 + ((len+3) & ~(size_t)3));
        assert(!rap_qmap_tx(wire, frame-1, ip, len, 1500, 1));
        assert(!rap_qmap_tx(wire, frame, ip, len, len-1, 1));
        memcpy(wire+frame,wire,frame);
        wire[1] = 9;
        const uint8_t *p = wire, *payload;
        size_t left = 2*frame, n;
        assert(rap_qmap_rx(&p,&left,1,1500,&payload,&n) == RAP_SKIP);
        assert(!payload && !n && left == frame);
        assert(rap_qmap_rx(&p,&left,1,1500,&payload,&n) == RAP_IPV4);
        assert(!left && len == n && !memcmp(payload,ip,len));
        wire[1] = 1;
        for (size_t cut = 0; cut < frame; cut++) {
            p = wire;
            left = cut;
            assert(rap_qmap_rx(&p,&left,1,1500,&payload,&n) == RAP_BAD);
            assert(p == wire && left == cut);
        }
        p = wire;
        left = frame;
        wire[0] |= 0x40;
        assert(rap_qmap_rx(&p,&left,1,1500,&payload,&n) == RAP_BAD);
        wire[0] = 0;
        wire[4] = 0x44;
        assert(rap_qmap_rx(&p,&left,1,1500,&payload,&n) == RAP_BAD);
        wire[0] = 0x80;
        assert(rap_qmap_rx(&p,&left,1,1500,&payload,&n) == RAP_SKIP);
    }
    puts("QMAP v1: 1481 lengths, truncation, mux, malformed header and control OK");
}
