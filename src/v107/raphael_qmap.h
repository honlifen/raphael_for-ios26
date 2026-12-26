/* Adapt QMAP v1 to the raw IPv4 packet boundary. Requires negotiated v1. */
#ifndef RAPHAEL_QMAP_H
#define RAPHAEL_QMAP_H
#include "vayu_cell_qmap.h"
#include <string.h>

static inline bool rap_ipv4(const uint8_t *p, size_t n, size_t mtu)
{
    if (!p || n < 20 || n > mtu || n > UINT16_MAX || p[0] >> 4 != 4)
        return false;
    size_t ihl = (p[0] & 15) * 4;
    return ihl >= 20 && ihl <= n && (((size_t)p[2] << 8) | p[3]) == n;
}

/* Separate buffers. Return wire bytes, or zero without writing on error. */
static inline size_t rap_qmap_tx(uint8_t *out, size_t cap, const uint8_t *ip,
                                 size_t n, size_t mtu, uint8_t mux)
{
    if (!out || !mux || !rap_ipv4(ip, n, mtu))
        return 0;
    size_t pad = (4 - (n & 3)) & 3;
    if (n + pad > UINT16_MAX || cap < n + pad + 4)
        return 0;
    struct vayu_qmap_header h = {.pad_len = (uint8_t)pad, .mux_id = mux,
                                 .length = (uint16_t)(n + pad)};
    if (!vayu_qmap_header_encode(out, &h))
        return 0;
    memcpy(out + 4, ip, n);
    memset(out + 4 + n, 0, pad);
    return 4 + n + pad;
}

enum rap_packet { RAP_BAD = -1, RAP_SKIP = 0, RAP_IPV4 = 1 };

/* A bad frame stops the aggregation. Control and foreign muxes are not IP. */
static inline enum rap_packet rap_qmap_rx(const uint8_t **cursor, size_t *left,
                                         uint8_t mux, size_t mtu,
                                         const uint8_t **ip, size_t *n)
{
    if (!cursor || !*cursor || !left || !ip || !n || !mux)
        return RAP_BAD;
    *ip = NULL;
    *n = 0;
    const uint8_t *next = *cursor, *data;
    size_t avail = *left, len;
    struct vayu_qmap_header h;
    if (!vayu_qmap_next(&next, &avail, &h, &data, &len) || h.next_header)
        return RAP_BAD;
    bool ours = !h.command && h.mux_id == mux;
    if (ours && !rap_ipv4(data, len, mtu))
        return RAP_BAD;
    *cursor = next;
    *left = avail;
    if (!ours)
        return RAP_SKIP;
    *ip = data;
    *n = len;
    return RAP_IPV4;
}
#endif
